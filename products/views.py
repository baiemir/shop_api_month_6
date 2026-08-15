from rest_framework import permissions, viewsets

from users.permissions import IsModerator
from .models import Product
from .serializers import ProductSerializer


class IsOwner(permissions.BasePermission):
    """Обычный пользователь может работать только со своими продуктами."""

    def has_object_permission(self, request, view, obj):
        return obj.owner_id == request.user.id


class ProductViewSet(viewsets.ModelViewSet):
    queryset = Product.objects.all()
    serializer_class = ProductSerializer

    def get_permissions(self):
        if self.action == "create":
            # Модератору сюда нельзя — IsModerator сам отсекает POST,
            # поэтому на создание оставляем только обычную аутентификацию
            # + валидатор возраста внутри сериализатора.
            return [permissions.IsAuthenticated()]

        # На просмотр/изменение/удаление — модератор (в т.ч. чужие продукты)
        # либо владелец (свои продукты)
        return [permissions.IsAuthenticated(), (IsModerator | IsOwner)()]

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)
