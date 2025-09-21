"""
Pydantic schemas for order management and validation.

These schemas handle order creation, validation, and serialization
for both API responses and data validation.
"""

from pydantic import BaseModel, Field, validator, ConfigDict
from typing import List, Optional
from datetime import datetime
from decimal import Decimal
from enum import Enum


class OrderStatus(str, Enum):
    """Enumeration of possible order statuses."""
    PENDING = "pending"
    PROCESSING = "processing"
    SHIPPED = "shipped"
    DELIVERED = "delivered"
    CANCELLED = "cancelled"


class OrderItemSchema(BaseModel):
    """Schema for individual order items."""
    model_config = ConfigDict(from_attributes=True)
    
    id: int
    product_name: str = Field(..., description="Product name at time of order")
    product_id: int = Field(..., description="Product ID")
    price: Decimal = Field(..., ge=0, description="Price at time of order")
    quantity: int = Field(..., ge=1, description="Quantity ordered")
    total_cost: Decimal = Field(..., ge=0, description="Total cost for this item")
    
    @validator('total_cost')
    def validate_total_cost(cls, v, values):
        """Ensure total_cost equals price * quantity."""
        if 'price' in values and 'quantity' in values:
            expected_total = values['price'] * values['quantity']
            if abs(v - expected_total) > Decimal('0.01'):
                raise ValueError('total_cost must equal price * quantity')
        return v


class ShippingAddressSchema(BaseModel):
    """Schema for shipping addresses."""
    model_config = ConfigDict(from_attributes=True)
    
    first_name: str = Field(..., min_length=1, max_length=50)
    last_name: str = Field(..., min_length=1, max_length=50)
    company: Optional[str] = Field(None, max_length=100)
    address_line_1: str = Field(..., min_length=1, max_length=250)
    address_line_2: Optional[str] = Field(None, max_length=250)
    city: str = Field(..., min_length=1, max_length=100)
    state: str = Field(..., min_length=1, max_length=100)
    postal_code: str = Field(..., min_length=1, max_length=20)
    country: str = Field("USA", max_length=100)


class OrderCreateSchema(BaseModel):
    """Schema for creating new orders."""
    first_name: str = Field(..., min_length=1, max_length=50, description="First name")
    last_name: str = Field(..., min_length=1, max_length=50, description="Last name")
    email: str = Field(..., description="Email address")
    address: str = Field(..., min_length=1, max_length=250, description="Shipping address")
    postal_code: str = Field(..., min_length=1, max_length=20, description="Postal code")
    city: str = Field(..., min_length=1, max_length=100, description="City")
    
    @validator('email')
    def validate_email(cls, v):
        """Basic email validation."""
        if '@' not in v or '.' not in v:
            raise ValueError('Invalid email format')
        return v.lower()


class OrderDetailSchema(BaseModel):
    """Complete order schema with all details."""
    model_config = ConfigDict(from_attributes=True)
    
    id: int
    status: OrderStatus = Field(..., description="Order status")
    first_name: str
    last_name: str
    email: str
    address: str
    postal_code: str
    city: str
    created: datetime = Field(..., description="Order creation time")
    updated: datetime = Field(..., description="Last update time")
    paid: bool = Field(False, description="Payment status")
    total_cost: Decimal = Field(..., ge=0, description="Total order cost")
    
    # Nested relationships
    items: List[OrderItemSchema] = Field(default_factory=list, description="Order items")
    
    @validator('total_cost')
    def validate_total_cost(cls, v, values):
        """Ensure total_cost matches sum of all item costs."""
        if 'items' in values and values['items']:
            calculated_total = sum(item.total_cost for item in values['items'])
            if abs(v - calculated_total) > Decimal('0.01'):
                raise ValueError('total_cost must equal sum of all item costs')
        return v


class OrderListSchema(BaseModel):
    """Simplified order schema for listing views."""
    model_config = ConfigDict(from_attributes=True)
    
    id: int
    status: OrderStatus
    created: datetime
    total_cost: Decimal
    item_count: int = Field(..., description="Number of items in order")
    paid: bool


class OrderStatusUpdateSchema(BaseModel):
    """Schema for updating order status."""
    status: OrderStatus = Field(..., description="New order status")
    
    
class OrderListResponse(BaseModel):
    """Response schema for order listing APIs."""
    orders: List[OrderListSchema]
    total_count: int
    page: int
    page_size: int
