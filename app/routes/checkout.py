"""Checkout route — the single business endpoint."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.checkout import calculate_checkout
from app.database import get_db
from app.models import Checkout, User
from app.schemas import CheckoutRequest, CheckoutResponse

router = APIRouter(tags=["checkout"])


@router.post("/checkout", response_model=CheckoutResponse)
def checkout(
    payload: CheckoutRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> CheckoutResponse:
    """Compute and persist a checkout for the authenticated user."""
    result = calculate_checkout(payload.items)

    db.add(
        Checkout(
            user_id=current_user.id,
            subtotal=result.subtotal,
            taxes=result.taxes,
            discount=result.discount,
            total=result.total,
        )
    )
    db.commit()

    return CheckoutResponse(**result.__dict__)
