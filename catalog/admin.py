from django import forms
from django.contrib import admin
from django.forms.models import BaseInlineFormSet

from .models import BakeryItem, Ingredient, RecipeLine
from .services import validate_recipe


class RecipeLineFormSet(BaseInlineFormSet):
    """Same 'adds up to 100' rule as the API, so admins can't save a broken recipe."""

    def clean(self):
        super().clean()
        lines = []
        for form in self.forms:
            data = getattr(form, "cleaned_data", None)
            if not data or data.get("DELETE"):
                continue
            if data.get("ingredient") and data.get("percentage") is not None:
                lines.append((data["ingredient"].id, data["percentage"]))

        errors = validate_recipe(lines)
        if errors:
            raise forms.ValidationError(errors)


class RecipeLineInline(admin.TabularInline):
    model = RecipeLine
    formset = RecipeLineFormSet
    extra = 1


@admin.register(Ingredient)
class IngredientAdmin(admin.ModelAdmin):
    list_display = ["name", "cost_per_kg", "created_at"]
    search_fields = ["name"]


@admin.register(BakeryItem)
class BakeryItemAdmin(admin.ModelAdmin):
    list_display = ["name", "selling_price", "cost_price", "stock", "is_active"]
    list_editable = ["stock", "is_active"]
    list_filter = ["is_active"]
    search_fields = ["name"]
    inlines = [RecipeLineInline]

    def get_queryset(self, request):
        return super().get_queryset(request).prefetch_related("recipe_lines__ingredient")

    @admin.display(description="Cost price")
    def cost_price(self, obj):
        return obj.cost_price()
