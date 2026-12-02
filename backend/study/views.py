from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from progress.activity import award_achievements

from .subjects import InvalidSubject, remember_subject


@api_view(['PUT'])
@permission_classes([IsAuthenticated])
def save_subject(request, link_id):
    """PUT /api/study/subjects/<link_id>/ with { name, icon?, color? }"""
    data = request.data if isinstance(request.data, dict) else {}
    try:
        subject = remember_subject(
            request.user,
            link_id,
            data.get('name', ''),
            data.get('icon'),
            data.get('color'),
        )
    except InvalidSubject:
        return Response({'error': 'Invalid subject.'}, status=status.HTTP_400_BAD_REQUEST)
    award_achievements(request.user)
    return Response({'id': subject.link_id, 'name': subject.name})
