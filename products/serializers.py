from rest_framework import serializers

from common.validators import validate_age_from_token
from .models import Product


class ProductSerializer(serializers.ModelSerializer):
    class Meta:
        model = Product
        fields = ("id", "title", "description", "price", "owner")
        read_only_fields = ("owner",)

    def validate(self, attrs):
        # Возраст проверяем только при создании (POST)
        request = self.context.get("request")
        if request and request.method == "POST":
            validate_age_from_token(request)

        return attrs

    def create(self, validated_data):
        validated_data["owner"] = self.context["request"].user
        return super().create(validated_data)
