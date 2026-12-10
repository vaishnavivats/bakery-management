from rest_framework.permissions import BasePermission


class IsBakeryAdmin(BasePermission):
    message = "Only bakery admins can access this endpoint."

    def has_permission(self, request, view):
        user = request.user
        return bool(user and user.is_authenticated and user.is_bakery_admin)
