"""Pydantic I/O models for request validation and response shaping."""

from pydantic import BaseModel, EmailStr, Field


# --- Auth -------------------------------------------------------------------


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=8, examples=["a-strong-password"])


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., examples=["a-strong-password"])


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


# --- Checkout ---------------------------------------------------------------


class CheckoutItem(BaseModel):
    name: str = Field(..., min_length=1, examples=["Coffee"])
    unit_price: float = Field(..., ge=0, examples=[4.99])
    quantity: int = Field(..., gt=0, examples=[3])


class CheckoutRequest(BaseModel):
    items: list[CheckoutItem] = Field(..., min_length=1)


class CheckoutResponse(BaseModel):
    subtotal: float
    taxes: float
    discount: float
    total: float
