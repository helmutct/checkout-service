"""Pure-logic tests for the checkout calculation.

These exercise the business rules in isolation — no FastAPI, no database, no
auth. As the rules evolve, this is where the regression net lives.
"""

import pytest

from app.checkout import calculate_checkout
from app.schemas import CheckoutItem


def _items(*pairs: tuple[float, int]) -> list[CheckoutItem]:
    """Build a list of CheckoutItems from ``(unit_price, quantity)`` pairs."""
    return [
        CheckoutItem(name=f"item-{i}", unit_price=price, quantity=qty)
        for i, (price, qty) in enumerate(pairs)
    ]


@pytest.mark.parametrize(
    "items, expected",
    [
        # Single item, subtotal below threshold → no discount.
        (_items((10.0, 2)), {"subtotal": 20.0, "taxes": 2.60, "discount": 0.0, "total": 22.60}),
        # Subtotal exactly equal to the threshold → discount is strictly ``>`` 100.
        (_items((100.0, 1)), {"subtotal": 100.0, "taxes": 13.0, "discount": 0.0, "total": 113.0}),
        # Just above the threshold → discount applies.
        (
            _items((100.01, 1)),
            {"subtotal": 100.01, "taxes": 13.0, "discount": 10.0, "total": 103.01},
        ),
        # Multiple items above threshold.
        (
            _items((50.0, 2), (30.0, 1)),
            {"subtotal": 130.0, "taxes": 16.90, "discount": 13.0, "total": 133.90},
        ),
        # Decimal precision — values must round to 2 decimals at the boundary.
        # 9.99 * 7 = 69.93; taxes = 9.0909 → 9.09; total = 79.02.
        (
            _items((9.99, 7)),
            {"subtotal": 69.93, "taxes": 9.09, "discount": 0.0, "total": 79.02},
        ),
    ],
)
def test_calculate_checkout_rules(items, expected):
    result = calculate_checkout(items)
    assert result.subtotal == expected["subtotal"]
    assert result.taxes == expected["taxes"]
    assert result.discount == expected["discount"]
    assert result.total == expected["total"]
