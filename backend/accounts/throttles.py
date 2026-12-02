"""
Rate limits for the sign-in endpoints. The numbers are in settings.py (DEFAULT_THROTTLE_RATES).

Limits per IP stay fairly loose, because a whole school can share one address.
The strict limit is per email, so guessing one student's password stays slow
even from many addresses.
"""

from rest_framework.throttling import AnonRateThrottle, SimpleRateThrottle


class LoginIpThrottle(AnonRateThrottle):
    scope = 'login_ip'


class SignupIpThrottle(AnonRateThrottle):
    scope = 'signup_ip'


class GoogleIpThrottle(AnonRateThrottle):
    scope = 'google_ip'


class EmailLinkIpThrottle(AnonRateThrottle):
    scope = 'email_link_ip'


class LoginEmailThrottle(SimpleRateThrottle):
    scope = 'login_email'

    def get_cache_key(self, request, view):
        body = request.data if isinstance(request.data, dict) else {}
        email = body.get('email')
        if not isinstance(email, str) or not email.strip():
            return None
        return self.cache_format % {'scope': self.scope, 'ident': email.strip().lower()}
