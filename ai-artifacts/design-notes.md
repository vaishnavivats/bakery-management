# AI-generated design notes

## Data model

```
User (role: admin | customer)
  └── Order (subtotal, discount_name, discount_amount, total)
        └── OrderItem (item_name, unit_price, quantity, line_total)  ──► BakeryItem

Ingredient (name, cost_per_kg)
  └── RecipeLine (percentage)  ──► BakeryItem (weight_kg, selling_price, stock, is_active)

DiscountRule (percent_off, min_order_amount, min_items, is_active)
```

Constraints:

- One ingredient per item (`unique_ingredient_per_item`).
- Percentages between 0.01 and 100. The total of 100 is checked in the service and serializer, because a DB constraint can't check a sum across rows.
- `PROTECT` on ingredient → recipe line and on item → order item, so history can't be deleted by accident.

## Order flow

```
validate input (items exist + active, quantity >= 1)
merge repeated items
BEGIN
  lock item rows (select_for_update)
  any line short on stock? -> raise OutOfStockError -> ROLLBACK -> 409
  subtotal -> pick best active discount rule -> bill
  create Order + OrderItems
  deduct stock
COMMIT -> 201 with bill
```

## Cost formula

```
line cost  = weight_kg × percentage / 100 × ingredient.cost_per_kg
cost price = Σ line costs, rounded half-up to 0.01
```

## Test plan (mapped to the assignment)

| Requirement | Test |
|-------------|------|
| Recipe percentage validation | `catalog/tests/test_recipe.py::ValidateRecipeTests`, `test_admin_api.py::test_create_item_with_bad_percentages_fails` |
| Bill totals, multiple products/quantities | `orders/tests/test_billing.py::CalculateBillTests` |
| Extra feature logic | `DiscountRuleSelectionTests`, `BestSellingTests` |
| Order deducts stock | `test_orders_api.py::test_order_returns_bill_and_deducts_stock` |
| Rejected order leaves stock unchanged | `test_orders_api.py::test_insufficient_stock_rejects_order_and_leaves_inventory_alone` |
| Customer blocked from admin APIs | `test_permissions.py::test_customer_cannot_read_admin_apis` / `..._write_...` |
| Customer can't see others' orders | `test_permissions.py::test_order_history_only_shows_own_orders`, `test_customer_cannot_open_someone_elses_order` |
