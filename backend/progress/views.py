"""The Progress page's numbers, and the study activity the browser reports."""

from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from study.subjects import InvalidSubject, remember_subject

from .activity import record_activity
from .models import StudySession
from .stats import progress_stats

MAX_SESSION_MINUTES = 180  # The Study Timer's longest setting
# AI Chat isn't here: Django records it itself when the model actually replies
BROWSER_ACTIVITIES = {
    StudySession.ActivityType.FLASHCARDS,
    StudySession.ActivityType.PPT_REVIEW,
    StudySession.ActivityType.QA_PRACTICE,
    StudySession.ActivityType.STUDY_TIMER,
}


def bad_request(message):
    return Response({'error': message}, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def record_session(request):
    """POST /api/progress/session/ with { activity_type, minutes, subject?: { id, name } }"""
    data = request.data if isinstance(request.data, dict) else {}

    if data.get('activity_type') not in BROWSER_ACTIVITIES:
        return bad_request('Unknown activity.')

    minutes = data.get('minutes')
    # Checked exactly, because Python counts True as the number 1
    if type(minutes) is not int or not 1 <= minutes <= MAX_SESSION_MINUTES:
        return bad_request('Invalid study time.')

    subject = None
    if 'subject' in data:
        details = data['subject']
        if not isinstance(details, dict):
            return bad_request('Invalid subject.')
        try:
            subject = remember_subject(request.user, details.get('id'), details.get('name', ''))
        except InvalidSubject:
            return bad_request('Invalid subject.')

    record_activity(request.user, data['activity_type'], minutes, subject)
    return Response(status=status.HTTP_201_CREATED)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def stats(request):
    """GET /api/progress/stats/?period=week|month"""
    period = request.query_params.get('period', 'week')
    if period not in ('week', 'month'):
        return bad_request('Unknown period.')
    return Response(progress_stats(request.user, period))
