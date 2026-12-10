from decimal import Decimal

from django.db import transaction
from django.db.models import Sum

from catalog.models import BakeryItem
from catalog.services import HUNDRED, to_money

from .models import DiscountRule, Order, OrderItem


class OutOfStockError(Exception):
    def __init__(self, shortages):
        self.shortages = shortages
        super().__init__("Not enough stock")


def calculate_bill(lines, discount_rule=None):
    """
    lines: list of (unit_price, quantity).
    Returns subtotal, discount and total, all rounded to 2 decimals.
    """
    subtotal = to_money(sum((price * qty for price, qty in lines), Decimal("0")))
    discount = Decimal("0.00")
    if discount_rule is not None:
        discount = to_money(subtotal * discount_rule.percent_off / HUNDRED)
    return {"subtotal": subtotal, "discount": discount, "total": subtotal - discount}


def find_best_discount(subtotal, total_quantity):
    return (
        DiscountRule.objects.filter(
            is_active=True,
            min_order_amount__lte=subtotal,
            min_items__lte=total_quantity,
        )
        .order_by("-percent_off", "id")
        .first()
    )


@transaction.atomic
def place_order(customer, quantities):
    """
    quantities: {bakery_item_id: quantity}

    Stock is checked for every item BEFORE anything is changed, and the whole
    thing runs in one transaction, so a rejected order never touches inventory.
    """
    # select_for_update locks these rows until the transaction ends, so two
    # customers can't both buy the last cake
    items = BakeryItem.objects.select_for_update().in_bulk(list(quantities))

    shortages = []
    for item_id, qty in quantities.items():
        item = items[item_id]
        if item.stock < qty:
            shortages.append({"item": item.id, "name": item.name, "requested": qty, "available": item.stock})
    if shortages:
        raise OutOfStockError(shortages)

    lines = [(items[item_id].selling_price, qty) for item_id, qty in quantities.items()]
    subtotal = calculate_bill(lines)["subtotal"]
    rule = find_best_discount(subtotal, sum(quantities.values()))
    bill = calculate_bill(lines, rule)

    order = Order.objects.create(
        customer=customer,
        subtotal=bill["subtotal"],
        discount_rule=rule,
        discount_name=rule.name if rule else "",
        discount_amount=bill["discount"],
        total=bill["total"],
    )

    for item_id, qty in quantities.items():
        item = items[item_id]
        OrderItem.objects.create(
            order=order,
            item=item,
            item_name=item.name,
            unit_price=item.selling_price,
            quantity=qty,
            line_total=to_money(item.selling_price * qty),
        )
        item.stock -= qty
        item.save(update_fields=["stock"])

    return order


def best_selling_product():
    top = (
        OrderItem.objects.values("item")
        .annotate(units_sold=Sum("quantity"))
        .order_by("-units_sold", "item")
        .first()
    )
    if top is None:
        return None
    item = BakeryItem.objects.get(pk=top["item"])
    return {"item_id": item.id, "name": item.name, "units_sold": top["units_sold"]}
