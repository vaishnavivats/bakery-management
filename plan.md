# Plan

## Approach

I split the work into three Django apps, one per area of the problem:

1. **accounts**: a custom `User` with a `role` field (admin/customer), JWT login, and one permission class (`IsBakeryAdmin`) that guards every admin endpoint.
2. **catalog**: ingredients, bakery items and recipe lines. Admins can see the percentage breakdown, cost price and selling price. Customers get a separate, slimmer product list.
3. **orders**: placing orders, bills, discount rules and the best-selling report.

The business rules live in plain functions in `services.py`: recipe validation, cost calculation, bill calculation, discount selection, placing an order, and best-selling. Views and serializers just call them. This keeps the rules easy to unit test without going through HTTP.

## Key decisions

| Decision | Why |
|----------|-----|
| Recipe stored as percentages that must add up to 100 | Matches the requirement to show the "percentage of each ingredient" and to validate it. Duplicates and zero values are rejected too. |
| Ingredients priced per kg, items have a weight per piece | Gives a simple formula for cost price: `weight × % × cost_per_kg`. |
| Selling price entered by the admin | A real bakery doesn't price only from cost. |
| Inventory = finished pieces per item | Keeps "order deducts stock" clear and easy to test. Restocking has its own endpoint, so stock can't be edited by accident through a normal item update. |
| Stock checked for all lines before deducting, inside `transaction.atomic` with `select_for_update` | A rejected order leaves inventory untouched, and two orders can't oversell the same item. |
| Out of stock returns `409 Conflict` | The request is valid, but it conflicts with the current state of the stock. |
| Item name and price copied into `OrderItem` | Old bills stay correct after a price change. |
| Both extra features (best-selling and discount rules) | Both are small, and discount rules make the billing logic more interesting to test. |
| Only the best matching discount applies, never stacked | Easier to explain to customers, and avoids surprise totals. |
| Another customer's order returns `404`, not `403` | Doesn't reveal that the order ID exists. |
| `SimpleRouter` instead of `DefaultRouter` | Two apps register routes under `/api/`, and DefaultRouter's root view would clash. |

## Steps I followed

1. Set up the project, DRF and simplejwt.
2. Built the accounts app: user with role, register/login/me, permission class, auth tests.
3. Built the catalog models and recipe validation service. Then the admin APIs, restock, the customer product list, and the Django admin with an inline recipe check.
4. Added catalog tests and a `seed_demo` command for manual testing.
5. Built the orders models, then `place_order` with the stock check, discounts and bill. Then the order history endpoints, discount rule CRUD and the best-selling report.
6. Wrote tests for billing, discount selection, inventory deduction and rollback, and access control.
7. Added Docker (Postgres), the README, the Postman collection and these notes.

## If I had more time

- Track ingredient stock and deduct it when an admin bakes a batch.
- Add pagination and filtering on the order history.
- Make order placement idempotent (an idempotency key) so a retried request can't create a double order.
- Use gunicorn instead of `runserver` in the Docker image.
