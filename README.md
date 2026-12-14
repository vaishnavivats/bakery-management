# Bakery Management API

This is a backend-only bakery app built with Django and Django REST Framework. It has two roles:

- **Admin**: manages ingredients, recipes, prices, stock and discount rules.
- **Customer**: signs up, browses products, places orders and views their own order history.

## Features

- JWT authentication (`djangorestframework-simplejwt`) with role-based permissions. Customers get `403` on every admin API.
- Recipes are stored as ingredient percentages, which must add up to exactly 100. The API returns each ingredient's percentage and cost, plus the item's cost price and selling price.
- Inventory is the number of finished pieces of each item. Placing an order checks stock for every line first and then deducts it, all inside one database transaction, so a rejected order changes nothing.
- Bills keep a copy of each item's name and price at the time of the order, so old bills stay correct after a price change.
- Extra features (I implemented both):
  - **Best-selling product**: the item with the most units sold across all orders.
  - **Discount rules**: admins set a minimum order amount and/or a minimum number of pieces. If several rules match, the biggest discount is applied. Discounts don't stack.
- The Django admin is set up for every model. The recipe inline uses the same "adds up to 100" check as the API.

## Running with Docker

```bash
docker compose up --build
# in another terminal, load demo data:
docker compose exec web python manage.py seed_demo
```

If port 8000 is busy, run `WEB_PORT=8002 docker compose up --build`.

The API runs at http://localhost:8000/api/ and the Django admin at http://localhost:8000/admin/.

`seed_demo` creates these users:

| User | Password | Role |
|------|----------|------|
| `admin` | `admin12345` | admin (also has Django admin access) |
| `customer1` | `customer12345` | customer |

Docker uses PostgreSQL. Without the `POSTGRES_*` environment variables, the app falls back to SQLite.

## Running locally (without Docker)

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

## Running the tests

```bash
# locally
python manage.py test

# in Docker (runs against Postgres)
docker compose run --rm web python manage.py test
```

What the tests cover:

- **Recipe validation**: percentages must total 100, an ingredient can't repeat, and no percentage can be 0. Also checks the cost price calculation.
- **Billing**: totals for orders with several products and quantities, discount amounts and rounding, and which discount rule gets picked.
- **Inventory**: a successful order deducts the right quantities. An order rejected for low stock leaves every item's stock unchanged and creates no order.
- **Access control**:
  - Customers get `403` on admin APIs, including restock.
  - Anonymous users get `401`.
  - Customers only see their own orders, and opening someone else's order returns `404`.
- **Best-selling product**: the service and the admin endpoint.
- **Auth flow**: register, then log in, then call the API with the token. Users can't sign up as admin.

## API overview

All endpoints except register and login need the header `Authorization: Bearer <access token>`.

### Auth

| Method | URL | Notes |
|--------|-----|-------|
| POST | `/api/auth/register/` | Creates a **customer** |
| POST | `/api/auth/login/` | Returns `access` and `refresh` tokens |
| POST | `/api/auth/refresh/` | Gets a new access token |
| GET | `/api/auth/me/` | Current user |

### Admin only

| Method | URL | Notes |
|--------|-----|-------|
| GET/POST | `/api/admin/ingredients/` | |
| GET/PUT/PATCH/DELETE | `/api/admin/ingredients/{id}/` | Can't delete an ingredient that is used in a recipe |
| GET/POST | `/api/admin/items/` | Create an item with its recipe |
| GET/PUT/PATCH/DELETE | `/api/admin/items/{id}/` | Sending `recipe` replaces the whole recipe |
| POST | `/api/admin/items/{id}/restock/` | `{"quantity": 20}` adds stock |
| GET/POST | `/api/admin/discount-rules/` | |
| GET/PUT/PATCH/DELETE | `/api/admin/discount-rules/{id}/` | |
| GET | `/api/admin/reports/best-selling/` | |

### Customer

| Method | URL | Notes |
|--------|-----|-------|
| GET | `/api/products/` | Active items that are in stock |
| POST | `/api/orders/` | Places an order and returns the bill |
| GET | `/api/orders/` | My order history |
| GET | `/api/orders/{id}/` | One of my orders |

### Examples

Log in:

```bash
curl -X POST http://localhost:8000/api/auth/login/ \
  -H "Content-Type: application/json" \
  -d '{"username": "admin", "password": "admin12345"}'
```

Create a bakery item (admin):

```bash
curl -X POST http://localhost:8000/api/admin/items/ \
  -H "Authorization: Bearer $ADMIN_TOKEN" -H "Content-Type: application/json" \
  -d '{
        "name": "Plain Muffin",
        "weight_kg": "0.100",
        "selling_price": "50.00",
        "recipe": [
          {"ingredient": 1, "percentage": "50"},
          {"ingredient": 2, "percentage": "20"},
          {"ingredient": 3, "percentage": "20"},
          {"ingredient": 4, "percentage": "10"}
        ]
      }'
```

Response:

```json
{
  "id": 4,
  "name": "Plain Muffin",
  "description": "",
  "weight_kg": "0.100",
  "selling_price": "50.00",
  "cost_price": "14.40",
  "stock": 0,
  "is_active": true,
  "ingredients_breakdown": [
    {"ingredient_id": 1, "ingredient": "Flour",  "percentage": "50.00", "cost": "2.00"},
    {"ingredient_id": 2, "ingredient": "Sugar",  "percentage": "20.00", "cost": "0.90"},
    {"ingredient_id": 3, "ingredient": "Butter", "percentage": "20.00", "cost": "10.00"},
    {"ingredient_id": 4, "ingredient": "Eggs",   "percentage": "10.00", "cost": "1.50"}
  ]
}
```

The ingredient prices come from `seed_demo`. The cost price is the sum of the ingredient costs: 2.00 + 0.90 + 10.00 + 1.50 = 14.40. The formula is under "Assumptions and design notes" below.

Place an order (customer):

```bash
curl -X POST http://localhost:8000/api/orders/ \
  -H "Authorization: Bearer $CUSTOMER_TOKEN" -H "Content-Type: application/json" \
  -d '{"items": [{"item": 1, "quantity": 2}, {"item": 2, "quantity": 3}]}'
```

The response is the bill:

```json
{
  "id": 1,
  "created_at": "2026-12-10T18:30:00+05:30",
  "items": [
    {"item": 1, "item_name": "Chocolate Cake", "unit_price": "650.00", "quantity": 2, "line_total": "1300.00"},
    {"item": 2, "item_name": "Vanilla Cupcake", "unit_price": "60.00", "quantity": 3, "line_total": "180.00"}
  ],
  "subtotal": "1480.00",
  "discount_name": "",
  "discount_amount": "0.00",
  "total": "1480.00"
}
```

If any line is short on stock, the API returns `409 Conflict` and nothing is changed:

```json
{"detail": "Not enough stock for some items.",
 "items": [{"item": 2, "name": "Vanilla Cupcake", "requested": 80, "available": 50}]}
```

### Errors

- `400`: validation errors in DRF's usual `{"field": ["message"]}` format.
- `401`: no token or an invalid token.
- `403`: logged in, but not allowed (for example, a customer calling an admin API).
- `404`: not found, including another customer's order.
- `409`: not enough stock.

## Postman

Import `postman/bakery-api.postman_collection.json`. Then run **Login as admin** and **Login as customer** first: they save the tokens into collection variables. The IDs in the requests match a fresh database seeded with `seed_demo`.

## Assumptions and design notes

- **Cost price**: every ingredient is priced per kg, and every item has a weight per piece.
  - Cost price = Σ (weight × percentage / 100 × ingredient cost per kg).
  - Lines are added up before rounding, so the cost price can differ by a paisa from the sum of the rounded line costs.
- **Selling price**: the admin sets it. It isn't derived from the cost, because bakeries price by market, not only by margin.
- **Inventory**: tracks finished pieces, not raw ingredients. Admins add stock with the restock endpoint (or in the Django admin). Orders reduce it.
- **Concurrency**: during an order the item rows are locked with `select_for_update`, so two customers can't both buy the last cake. (SQLite ignores the lock; Postgres respects it.)
- **Retired items**: an item that has been ordered can't be deleted. Set `is_active=false` to hide it instead.
- **Admins**: signup through the API always creates a customer. Admins are created with `createsuperuser`, `seed_demo` or the Django admin. Any superuser is treated as an admin.

## Project layout

```
accounts/   custom user with role, register/login/me, IsBakeryAdmin permission
catalog/    ingredients, bakery items, recipes, restock, product list, seed_demo
orders/     orders, bills, discount rules, best-selling report
bakery/     project settings and root urls
postman/    Postman collection
plan.md     approach and plan
ai-artifacts/  prompts and AI design notes (see "AI usage")
```

## AI usage

I used an AI assistant (Claude) while building this. My approach and plan are in `plan.md`. The prompts and AI-generated design notes are in `ai-artifacts/`.
