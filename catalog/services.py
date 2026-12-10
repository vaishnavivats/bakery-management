from decimal import ROUND_HALF_UP, Decimal

HUNDRED = Decimal("100")
MONEY = Decimal("0.01")


def to_money(value):
    return value.quantize(MONEY, rounding=ROUND_HALF_UP)


def validate_recipe(lines):
    """
    lines is a list of (ingredient_id, percentage) pairs.
    Returns a list of error messages - empty list means the recipe is fine.
    """
    if not lines:
        return ["A recipe needs at least one ingredient."]

    errors = []

    ingredient_ids = [ingredient_id for ingredient_id, _ in lines]
    if len(ingredient_ids) != len(set(ingredient_ids)):
        errors.append("Each ingredient can appear only once in a recipe.")

    if any(pct <= 0 or pct > HUNDRED for _, pct in lines):
        errors.append("Each percentage must be more than 0 and at most 100.")

    total = sum((pct for _, pct in lines), Decimal("0"))
    if total != HUNDRED:
        errors.append(f"Ingredient percentages must add up to 100 (got {total}).")

    return errors


def ingredient_cost(weight_kg, percentage, cost_per_kg):
    """Cost of one ingredient inside one piece of a bakery item (not rounded)."""
    return weight_kg * percentage / HUNDRED * cost_per_kg
