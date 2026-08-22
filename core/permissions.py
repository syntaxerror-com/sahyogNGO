from rest_framework.permissions import BasePermission, SAFE_METHODS


def get_profile(request):
    """Returns the requesting user's StaffProfile, or None."""
    return getattr(request.user, "profile", None)


class IsAdmin(BasePermission):
    """Full access, admin only."""

    def has_permission(self, request, view):
        profile = get_profile(request)
        return bool(profile and profile.is_admin)


class IsCoordinatorOrAdmin(BasePermission):
    """Coordinators and admins only -- e.g. for compliance report endpoints."""

    def has_permission(self, request, view):
        profile = get_profile(request)
        return bool(profile and (profile.is_admin or profile.is_coordinator))


class IsSiteScopedStaff(BasePermission):
    """
    Any authenticated staff member (worker, coordinator, or admin) may
    hit the endpoint; row-level site scoping is enforced separately in
    each viewset's get_queryset(), not here. This just gates out anyone
    without a StaffProfile at all (e.g. a bare Django superuser account).
    """

    def has_permission(self, request, view):
        return get_profile(request) is not None
