from django.db import transaction
from rest_framework import serializers

from .models import BakeryItem, Ingredient, RecipeLine
from .services import validate_recipe


class IngredientSerializer(serializers.ModelSerializer):
    class Meta:
        model = Ingredient
        fields = ["id", "name", "cost_per_kg", "created_at"]
        read_only_fields = ["created_at"]


class RecipeLineInputSerializer(serializers.Serializer):
    ingredient = serializers.PrimaryKeyRelatedField(queryset=Ingredient.objects.all())
    percentage = serializers.DecimalField(max_digits=5, decimal_places=2)


class BakeryItemSerializer(serializers.ModelSerializer):
    """Admin view of an item: recipe in, full cost breakdown out."""

    recipe = RecipeLineInputSerializer(many=True, write_only=True)
    ingredients_breakdown = serializers.SerializerMethodField()
    cost_price = serializers.SerializerMethodField()

    class Meta:
        model = BakeryItem
        fields = [
            "id",
            "name",
            "description",
            "weight_kg",
            "selling_price",
            "cost_price",
            "stock",
            "is_active",
            "recipe",
            "ingredients_breakdown",
        ]
        # stock only changes through the restock endpoint or orders
        read_only_fields = ["stock"]

    def validate_recipe(self, value):
        errors = validate_recipe([(line["ingredient"].id, line["percentage"]) for line in value])
        if errors:
            raise serializers.ValidationError(errors)
        return value

    def get_cost_price(self, obj):
        return str(obj.cost_price())

    def get_ingredients_breakdown(self, obj):
        return [
            {
                "ingredient_id": line.ingredient_id,
                "ingredient": line.ingredient.name,
                "percentage": str(line.percentage),
                "cost": str(obj.line_cost(line)),
            }
            for line in obj.recipe_lines.all()
        ]

    def _save_recipe(self, item, recipe):
        RecipeLine.objects.bulk_create(
            RecipeLine(item=item, ingredient=line["ingredient"], percentage=line["percentage"])
            for line in recipe
        )

    def create(self, validated_data):
        recipe = validated_data.pop("recipe")
        with transaction.atomic():
            item = BakeryItem.objects.create(**validated_data)
            self._save_recipe(item, recipe)
        return item

    def update(self, instance, validated_data):
        recipe = validated_data.pop("recipe", None)
        with transaction.atomic():
            for field, value in validated_data.items():
                setattr(instance, field, value)
            instance.save()
            if recipe is not None:
                # simplest way to "edit" a recipe is to replace it
                instance.recipe_lines.all().delete()
                self._save_recipe(instance, recipe)
        return instance


class RestockSerializer(serializers.Serializer):
    quantity = serializers.IntegerField(min_value=1)


class ProductSerializer(serializers.ModelSerializer):
    """What customers see - no cost price or recipe."""

    price = serializers.DecimalField(source="selling_price", max_digits=10, decimal_places=2)
    available_quantity = serializers.IntegerField(source="stock")

    class Meta:
        model = BakeryItem
        fields = ["id", "name", "description", "price", "available_quantity"]
