"""
accounts — sign-up, login sessions, and Google sign-in.

Sessions: a short-lived access token and a longer refresh token, both in
HttpOnly cookies that JavaScript can't read (CLAUDE.md, Decision 2).

Email + password: an account stays inactive until its owner opens the link we
email them. n8n sends the email, because Render's free plan blocks SMTP.

Google: the browser gets an ID token from Google and sends it here. Django asks
the n8n workflow "ANSE - Verify Google Sign-ups" whether the token is real. Django
makes that call itself, because a "valid" answer that passed through the browser
could be faked. Students are matched by Google's ID, not by email, so signing in
with Google can never take over an existing account with the same address.

Answers never reveal whether an email is registered, except to someone who
already knows that account's password.
"""

import logging
import os

import requests
from django.conf import settings
from django.contrib.auth import authenticate, get_user_model
from django.contrib.auth.models import update_last_login
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.tokens import PasswordResetTokenGenerator
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.db import IntegrityError, transaction
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode
from rest_framework import status
from rest_framework.decorators import api_view, authentication_classes, permission_classes, throttle_classes
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.exceptions import ValidationError as DrfValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.serializers import TokenRefreshSerializer
from rest_framework_simplejwt.tokens import RefreshToken

from progress.models import Achievement
from progress.stats import study_streak

from .models import UserPreference, UserProfile
from .throttles import (
    EmailLinkIpThrottle,
    GoogleIpThrottle,
    LoginEmailThrottle,
    LoginIpThrottle,
    SignupIpThrottle,
)

logger = logging.getLogger(__name__)
User = get_user_model()

N8N_TIMEOUT_SECONDS = 15
MAX_TOKEN_CHARS = 4096  # Google's ID tokens are far shorter than this
MAX_AVATAR_URL_CHARS = UserProfile._meta.get_field('avatar_url').max_length
MAX_EMAIL_CHARS = User._meta.get_field('username').max_length  # The email is the username
MAX_PASSWORD_CHARS = 128
MAX_NAME_CHARS = 150
EMAILS_PER_HOUR = 3
RECENT_ACTIVITY_ITEMS = 5

UNAVAILABLE = {'error': 'Google sign-in is unavailable right now. Please try again.'}
CHECK_YOUR_EMAIL = {'message': 'If this email can be registered, a verification link is on its way.'}
BAD_LOGIN = {'error': 'Incorrect email or password.'}


class EmailVerificationTokenGenerator(PasswordResetTokenGenerator):
    """Signed link token. Activating the account changes the hash, so it works only once."""

    key_salt = 'accounts.views.EmailVerificationTokenGenerator'

    def _make_hash_value(self, user, timestamp):
        return f'{user.pk}{user.is_active}{user.password}{user.email}{timestamp}'


email_verification_token = EmailVerificationTokenGenerator()


# --------------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------------
def body_of(request):
    return request.data if isinstance(request.data, dict) else {}


def clean_email(value):
    return value.strip().lower() if isinstance(value, str) else ''


def user_json(user):
    return {'email': user.email, 'name': user.get_full_name()}


def split_name(name):
    """Django keeps first and last names apart: the last word is the last name."""
    first_name, _, last_name = name.strip()[:MAX_NAME_CHARS * 2].rpartition(' ')
    if not first_name:  # A single word has no space to split on
        first_name, last_name = last_name, ''
    return first_name[:MAX_NAME_CHARS], last_name[:MAX_NAME_CHARS]


def set_session_cookies(response, access, refresh):
    lifetimes = settings.SIMPLE_JWT
    common = {'httponly': True, 'secure': settings.AUTH_COOKIE_SECURE, 'samesite': 'Lax'}
    response.set_cookie(
        settings.AUTH_ACCESS_COOKIE,
        access,
        max_age=int(lifetimes['ACCESS_TOKEN_LIFETIME'].total_seconds()),
        path='/',
        **common,
    )
    response.set_cookie(
        settings.AUTH_REFRESH_COOKIE,
        refresh,
        max_age=int(lifetimes['REFRESH_TOKEN_LIFETIME'].total_seconds()),
        path=settings.AUTH_REFRESH_COOKIE_PATH,
        **common,
    )


def clear_session_cookies(response):
    response.delete_cookie(settings.AUTH_ACCESS_COOKIE, path='/', samesite='Lax')
    response.delete_cookie(settings.AUTH_REFRESH_COOKIE, path=settings.AUTH_REFRESH_COOKIE_PATH, samesite='Lax')


def start_session(response, user):
    refresh = RefreshToken.for_user(user)
    set_session_cookies(response, str(refresh.access_token), str(refresh))
    update_last_login(None, user)
    return response


def create_extras(user, avatar_url=''):
    UserProfile.objects.create(user=user, avatar_url=avatar_url)
    UserPreference.objects.create(user=user)


def send_verification_email(user):
    """Asks n8n to email the link. Capped per address, so nobody can flood an inbox."""
    cap_key = f'verification_emails:{user.email}'
    sent = cache.get(cap_key, 0)
    if sent >= EMAILS_PER_HOUR:
        logger.warning('Verification email cap reached for user %s', user.pk)
        return
    cache.set(cap_key, sent + 1, 60 * 60)

    url = os.getenv('N8N_SEND_EMAIL_URL')
    secret = os.getenv('N8N_WEBHOOK_SECRET')
    if not url or not secret:
        logger.error('N8N_SEND_EMAIL_URL or N8N_WEBHOOK_SECRET is not set')
        return

    uid = urlsafe_base64_encode(force_bytes(user.pk))
    token = email_verification_token.make_token(user)
    verify_url = f'{settings.FRONTEND_URL}/verify-email?uid={uid}&token={token}'
    try:
        reply = requests.post(
            url,
            json={'to': user.email, 'verify_url': verify_url},
            headers={'X-ANSE-Secret': secret},
            timeout=N8N_TIMEOUT_SECONDS,
        )
    except requests.RequestException as error:
        logger.error('Could not reach n8n to send an email: %s', type(error).__name__)
        return
    if reply.status_code != status.HTTP_200_OK:
        logger.error('n8n answered the email request with status %s', reply.status_code)


# --------------------------------------------------------------------------
# Email + password
# --------------------------------------------------------------------------
@api_view(['POST'])
@authentication_classes([])
@throttle_classes([SignupIpThrottle])
def register(request):
    """
    POST /api/auth/register/

    Body:    { "name", "email", "password" }
    Returns: 202 with the same message whether or not the email is taken.
    Errors:  400 invalid email or weak password
    """
    if not isinstance(request.data, dict):
        return Response({'error': 'Invalid request.'}, status=status.HTTP_400_BAD_REQUEST)
    body = body_of(request)
    name = body.get('name', '')
    password = body.get('password')
    email = clean_email(body.get('email'))

    if not isinstance(name, str) or not isinstance(password, str) or not password:
        return Response({'error': 'Name and password are required.'}, status=status.HTTP_400_BAD_REQUEST)
    if len(password) > MAX_PASSWORD_CHARS:
        return Response({'error': 'That password is too long.'}, status=status.HTTP_400_BAD_REQUEST)
    try:
        validate_email(email)
    except ValidationError:
        return Response({'error': 'Please enter a valid email address.'}, status=status.HTTP_400_BAD_REQUEST)
    if len(email) > MAX_EMAIL_CHARS:
        return Response({'error': 'That email address is too long.'}, status=status.HTTP_400_BAD_REQUEST)

    first_name, last_name = split_name(name)
    candidate = User(username=email, email=email, first_name=first_name, last_name=last_name)
    try:
        validate_password(password, user=candidate)
    except ValidationError as error:
        return Response({'error': ' '.join(error.messages)}, status=status.HTTP_400_BAD_REQUEST)

    if User.objects.filter(username=email).exists():
        return Response(CHECK_YOUR_EMAIL, status=status.HTTP_202_ACCEPTED)

    candidate.is_active = False
    candidate.set_password(password)
    try:
        with transaction.atomic():
            candidate.save()
            create_extras(candidate)
    except IntegrityError:  # Someone registered this email a moment ago
        return Response(CHECK_YOUR_EMAIL, status=status.HTTP_202_ACCEPTED)

    send_verification_email(candidate)
    return Response(CHECK_YOUR_EMAIL, status=status.HTTP_202_ACCEPTED)


@api_view(['POST'])
@authentication_classes([])
@throttle_classes([EmailLinkIpThrottle])
def verify_email(request):
    """POST /api/auth/verify-email/ with { "uid", "token" } from the emailed link."""
    invalid = Response(
        {'error': 'This link is invalid or has expired. Please request a new one.'},
        status=status.HTTP_400_BAD_REQUEST,
    )
    body = body_of(request)
    uid, token = body.get('uid'), body.get('token')
    if not isinstance(uid, str) or not isinstance(token, str):
        return invalid
    try:
        user = User.objects.get(pk=force_str(urlsafe_base64_decode(uid)))
    except (TypeError, ValueError, OverflowError, User.DoesNotExist):
        return invalid
    if not email_verification_token.check_token(user, token):
        return invalid

    user.is_active = True
    user.save(update_fields=['is_active'])
    return Response({'message': 'Your email is verified. You can log in now.'})


@api_view(['POST'])
@authentication_classes([])
@throttle_classes([EmailLinkIpThrottle])
def resend_verification(request):
    """POST /api/auth/resend-verification/ with { "email" }. The answer is always the same."""
    user = User.objects.filter(username=clean_email(body_of(request).get('email')), is_active=False).first()
    if user:
        send_verification_email(user)
    return Response(CHECK_YOUR_EMAIL, status=status.HTTP_202_ACCEPTED)


@api_view(['POST'])
@authentication_classes([])
@throttle_classes([LoginIpThrottle, LoginEmailThrottle])
def login(request):
    """
    POST /api/auth/login/

    Body:    { "email", "password" }
    Returns: { "user": { "email", "name" } } and sets the session cookies
    Errors:  400 missing fields, 401 wrong details,
             403 right password but the email isn't verified yet (code: email_not_verified)
    """
    body = body_of(request)
    email = clean_email(body.get('email'))
    password = body.get('password')
    if not email or not isinstance(password, str) or not password:
        return Response({'error': 'Email and password are required.'}, status=status.HTTP_400_BAD_REQUEST)
    if len(password) > MAX_PASSWORD_CHARS:
        return Response(BAD_LOGIN, status=status.HTTP_401_UNAUTHORIZED)

    user = authenticate(request=request._request, username=email, password=password)
    if user is None:
        waiting = User.objects.filter(username=email, is_active=False).first()
        if waiting and waiting.check_password(password):
            return Response(
                {'error': 'Please verify your email first.', 'code': 'email_not_verified'},
                status=status.HTTP_403_FORBIDDEN,
            )
        return Response(BAD_LOGIN, status=status.HTTP_401_UNAUTHORIZED)

    return start_session(Response({'user': user_json(user)}), user)


# --------------------------------------------------------------------------
# Session
# --------------------------------------------------------------------------
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def me(request):
    """GET /api/auth/me/ returns the logged-in user, or 401."""
    return Response({'user': user_json(request.user)})


@api_view(['POST'])
@authentication_classes([])
def refresh_session(request):
    """POST /api/auth/refresh/ swaps the refresh cookie for new cookies. Old ones stop working."""
    serializer = TokenRefreshSerializer(data={'refresh': request.COOKIES.get(settings.AUTH_REFRESH_COOKIE, '')})
    try:
        serializer.is_valid(raise_exception=True)
    except (TokenError, AuthenticationFailed, DrfValidationError):
        response = Response({'error': 'Please log in again.'}, status=status.HTTP_401_UNAUTHORIZED)
        clear_session_cookies(response)
        return response

    response = Response({'message': 'Session renewed.'})
    set_session_cookies(response, serializer.validated_data['access'], serializer.validated_data['refresh'])
    return response


@api_view(['POST'])
@authentication_classes([])
def logout(request):
    """POST /api/auth/logout/ cancels the refresh token and clears the cookies."""
    raw_refresh = request.COOKIES.get(settings.AUTH_REFRESH_COOKIE)
    if raw_refresh:
        try:
            RefreshToken(raw_refresh).blacklist()
        except TokenError:
            pass  # Already expired or cancelled, which is what logging out wants anyway
    response = Response({'message': 'Logged out.'})
    clear_session_cookies(response)
    return response


# --------------------------------------------------------------------------
# Profile (Account page)
# --------------------------------------------------------------------------
def profile_json(user):
    earned = {link.achievement_id: link.earned_at for link in user.achievements_earned.all()}
    profile = UserProfile.objects.filter(user=user).first()
    return {
        'name': user.get_full_name(),
        'email': user.email,
        'joined': user.date_joined.isoformat(),
        'avatar_url': profile.avatar_url if profile else '',
        'streak_days': study_streak(user),
        'achievements_earned': len(earned),
        'achievements': [
            {
                'code': badge.code,
                'icon': badge.icon,
                'title': badge.title,
                'description': badge.description,
                'earned': badge.pk in earned,
            }
            for badge in Achievement.objects.all()
        ],
        'recent_activity': [
            {
                'activity': session.get_activity_type_display(),
                'subject': session.subject.name if session.subject else '',
                'minutes': session.duration_minutes,
                'started_at': session.started_at.isoformat(),
            }
            for session in user.study_sessions.select_related('subject')[:RECENT_ACTIVITY_ITEMS]
        ],
    }


@api_view(['GET', 'PUT'])
@permission_classes([IsAuthenticated])
def profile(request):
    """
    GET /api/user/profile/ returns everything the Account page shows.
    PUT /api/user/profile/ with { "name" } saves the name.

    The email can't change here: it's how the student logs in, so changing it
    would need its own verification step.
    """
    if request.method == 'PUT':
        name = body_of(request).get('name')
        if not isinstance(name, str) or not name.strip():
            return Response({'error': 'Please enter your name.'}, status=status.HTTP_400_BAD_REQUEST)
        if len(name.strip()) > MAX_NAME_CHARS:
            return Response({'error': 'That name is too long.'}, status=status.HTTP_400_BAD_REQUEST)
        request.user.first_name, request.user.last_name = split_name(name)
        request.user.save(update_fields=['first_name', 'last_name'])
    return Response(profile_json(request.user))


# --------------------------------------------------------------------------
# Google
# --------------------------------------------------------------------------
def ask_n8n(token):
    """Returns n8n's verified Google details, False if the token was rejected, or None on failure."""
    url = os.getenv('N8N_GOOGLE_VERIFY_URL')
    secret = os.getenv('N8N_WEBHOOK_SECRET')
    if not url or not secret:
        logger.error('N8N_GOOGLE_VERIFY_URL or N8N_WEBHOOK_SECRET is not set')
        return None

    try:
        reply = requests.post(
            url,
            json={'credential': token},
            headers={'X-ANSE-Secret': secret},
            timeout=N8N_TIMEOUT_SECONDS,
        )
    except requests.RequestException as error:
        logger.error('Could not reach n8n: %s', type(error).__name__)
        return None

    if reply.status_code == status.HTTP_401_UNAUTHORIZED:
        return False
    if reply.status_code != status.HTTP_200_OK:
        logger.error('n8n answered with status %s', reply.status_code)
        return None

    try:
        details = reply.json()
    except ValueError:
        logger.error('n8n answered with something that is not JSON')
        return None

    # Only an explicit, complete "yes" counts.
    if (
        not isinstance(details, dict)
        or details.get('valid') is not True
        or not details.get('google_id')
        or not details.get('email')
    ):
        logger.error('n8n answered 200 without a complete verified result')
        return None
    return details


def get_or_create_google_user(details):
    picture = details.get('picture') or ''
    if len(picture) > MAX_AVATAR_URL_CHARS:
        picture = ''

    with transaction.atomic():
        user, created = User.objects.get_or_create(
            username=f"google_{details['google_id']}",
            defaults={
                'email': details['email'],
                'first_name': (details.get('given_name') or '')[:MAX_NAME_CHARS],
                'last_name': (details.get('family_name') or '')[:MAX_NAME_CHARS],
            },
        )
        if created:
            user.set_unusable_password()
            user.save(update_fields=['password'])
            create_extras(user, avatar_url=picture)
    return user, created


@api_view(['POST'])
@authentication_classes([])
@throttle_classes([GoogleIpThrottle])
def google_sign_in(request):
    """
    POST /api/auth/google/

    Body:    { "credential": "<ID token from Google>" }
    Returns: { "created": true/false, "user": { "email", "name" } } and sets the session cookies
    Errors:  400 no usable token, 401 token rejected, 403 account disabled, 503 can't verify right now
    """
    token = body_of(request).get('credential')
    if not isinstance(token, str) or not token or len(token) > MAX_TOKEN_CHARS:
        return Response({'error': 'A Google token is required.'}, status=status.HTTP_400_BAD_REQUEST)

    details = ask_n8n(token)
    if details is None:
        return Response(UNAVAILABLE, status=status.HTTP_503_SERVICE_UNAVAILABLE)
    if details is False:
        return Response(
            {'error': 'Google sign-in could not be verified.'},
            status=status.HTTP_401_UNAUTHORIZED,
        )

    user, created = get_or_create_google_user(details)
    if not user.is_active:
        return Response({'error': 'This account has been disabled.'}, status=status.HTTP_403_FORBIDDEN)
    return start_session(Response({'created': created, 'user': user_json(user)}), user)
