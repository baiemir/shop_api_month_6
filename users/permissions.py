from rest_framework import permissions


class IsModerator(permissions.BasePermission):
    """
    Доступ для модераторов (is_staff=True).

    - Модератором считается только is_staff=True.
    - Может просматривать (GET), изменять (PUT/PATCH) и удалять (DELETE)
      ЧУЖИЕ продукты.
    - НЕ может создавать продукты — POST запрещён, даже при is_staff=True.
    """

    message = "Только модераторы (is_staff) могут выполнять это действие."

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False

        if not request.user.is_staff:
            return False

        if request.method == "POST":
            self.message = "Модератору запрещено создавать продукты."
            return False

        return True

    def has_object_permission(self, request, view, obj):
        if not request.user or not request.user.is_authenticated:
            return False

        return request.user.is_staff and request.method != "POST"
