from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .serializers import StaffProfileSerializer


class MeView(APIView):
    """
    GET /api/accounts/me/ -- returns the logged-in staff member's own
    profile (role + site). The frontend uses this right after login to
    decide what UI to show (e.g. hide the cross-site report screen from
    workers).
    """

    permission_classes = [IsAuthenticated]

    def get(self, request):
        profile = getattr(request.user, "profile", None)
        if profile is None:
            return Response({"detail": "No staff profile for this account."}, status=404)
        return Response(StaffProfileSerializer(profile).data)
