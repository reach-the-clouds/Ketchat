from rest_framework import permissions


class IsAdminUser(permissions.BasePermission):
    """
    仅管理员可访问的权限类
    """
    message = '您没有管理员权限'
    
    def has_permission(self, request, view):
        # 用户必须已认证且角色为admin
        return (
            request.user and
            request.user.is_authenticated and
            hasattr(request.user, 'role')
            and
            request.user.role == 'admin'
        )

