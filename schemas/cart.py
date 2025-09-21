"""
Pydantic schemas for shopping cart data validation and serialization.

These schemas handle cart operations and ensure data consistency
when working with shopping cart functionality.
"""

from pydantic import BaseModel, Field, validator, ConfigDict
from typing import List
from decimal import Decimal


class CartItemSchema(BaseModel):
    """
    Schema for individual cart items.
    
    Represents a single product in the shopping cart with quantity
    and calculated totals.
    """
    model_config = ConfigDict(from_attributes=True)
    
    product_id: int = Field(..., description="Product ID")
    product_name: str = Field(..., description="Product name")
    product_slug: str = Field(..., description="Product URL slug")
    price: Decimal = Field(..., ge=0, description="Unit price")
    quantity: int = Field(..., ge=1, description="Quantity in cart")
    total_price: Decimal = Field(..., ge=0, description="Total price for this item")
    product_image: str | None = Field(None, description="Product image URL")
    stock: int = Field(..., ge=0, description="Available stock")
    
    @validator('total_price')
    def validate_total_price(cls, v, values):
        """Ensure total_price matches price * quantity."""
        if 'price' in values and 'quantity' in values:
            expected_total = values['price'] * values['quantity']
            if abs(v - expected_total) > Decimal('0.01'):  # Allow for small rounding differences
                raise ValueError('total_price must equal price * quantity')
        return v


class CartSchema(BaseModel):
    """
    Complete shopping cart schema.
    
    Contains all items in the cart with summary information
    like total cost and item count.
    """
    items: List[CartItemSchema] = Field(default_factory=list, description="Items in cart")
    total_cost: Decimal = Field(..., ge=0, description="Total cart cost")
    total_items: int = Field(..., ge=0, description="Total number of items")
    item_count: int = Field(..., ge=0, description="Number of unique products")
    
    @validator('total_cost')
    def validate_total_cost(cls, v, values):
        """Ensure total_cost matches sum of all item totals."""
        if 'items' in values:
            calculated_total = sum(item.total_price for item in values['items'])
            if abs(v - calculated_total) > Decimal('0.01'):
                raise ValueError('total_cost must equal sum of all item totals')
        return v
    
    @validator('total_items')
    def validate_total_items(cls, v, values):
        """Ensure total_items matches sum of all quantities."""
        if 'items' in values:
            calculated_total = sum(item.quantity for item in values['items'])
            if v != calculated_total:
                raise ValueError('total_items must equal sum of all quantities')
        return v


class AddToCartSchema(BaseModel):
    """Schema for adding items to cart."""
    product_id: int = Field(..., gt=0, description="Product ID to add")
    quantity: int = Field(1, ge=1, le=99, description="Quantity to add")
    override: bool = Field(False, description="Whether to override existing quantity")


class UpdateCartItemSchema(BaseModel):
    """Schema for updating cart item quantities."""
    quantity: int = Field(..., ge=0, le=99, description="New quantity (0 to remove)")


class CartResponse(BaseModel):
    """Standard API response for cart operations."""
    success: bool = Field(..., description="Operation success status")
    message: str = Field(..., description="Response message")
    cart: CartSchema
    
    # Additional response data
    cart_count: int = Field(..., description="Total items in cart")
    cart_total: str = Field(..., description="Formatted total price")
