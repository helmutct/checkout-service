"""The checkout calculation — a pure function, isolated from FastAPI and the DB.

Keeping this logic separate is the single most important design decision in
this service: business rules will evolve (new tax rates, tiered discounts,
coupons, region-specific pricing), and isolating them here means they can be
changed and unit-tested without touching transport or persistence.
"""

from dataclasses import dataclass

from app.schemas import CheckoutItem

# Business rules — extracted as constants so changes are a one-line edit.
TAX_RATE = 0.13
DISCOUNT_RATE = 0.10
DISCOUNT_THRESHOLD = 100.0


@dataclass(frozen=True)
class CheckoutResult:
    subtotal: float
    taxes: float
    discount: float
    total: float


def calculate_checkout(items: list[CheckoutItem]) -> CheckoutResult:
    """Compute subtotal, taxes, discount, and total for a list of items.

    All output values are rounded to 2 decimal places at the boundary so the
    API response is stable regardless of floating-point representation.
    """
    subtotal = sum(item.unit_price * item.quantity for item in items)
    taxes = subtotal * TAX_RATE
    discount = subtotal * DISCOUNT_RATE if subtotal > DISCOUNT_THRESHOLD else 0.0
    total = subtotal + taxes - discount

    return CheckoutResult(
        subtotal=round(subtotal, 2),
        taxes=round(taxes, 2),
        discount=round(discount, 2),
        total=round(total, 2),
    )
