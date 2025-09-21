"""
Pydantic schemas for product-related data validation and serialization.

These schemas serve multiple purposes:
1. Data validation for API endpoints
2. Serialization for JSON responses
3. Documentation for API contracts
4. Type safety throughout the application
"""

from pydantic import BaseModel, Field, validator, ConfigDict
from typing import Optional, List
from datetime import datetime
from decimal import Decimal


class CategorySchema(BaseModel):
    """
    Schema for product categories.
    
    This schema validates category data and ensures consistent structure
    when sending category information via APIs.
    """
    model_config = ConfigDict(from_attributes=True)  # Allows creation from Django model instances
    
    id: int
    name: str = Field(..., min_length=1, max_length=200, description="Category name")
    slug: str = Field(..., min_length=1, max_length=200, description="URL-friendly slug")
    description: Optional[str] = Field(None, description="Category description")
    created_at: datetime
    updated_at: datetime


class ProductImageSchema(BaseModel):
    """Schema for product images."""
    model_config = ConfigDict(from_attributes=True)
    
    id: int
    image: str = Field(..., description="Image URL")
    alt_text: Optional[str] = Field(None, description="Alternative text for accessibility")


class ProductListSchema(BaseModel):
    """
    Simplified product schema for listing views.
    
    This schema is optimized for performance in list views by including
    only essential information and avoiding heavy relationships.
    """
    model_config = ConfigDict(from_attributes=True)
    
    id: int
    name: str = Field(..., description="Product name")
    slug: str = Field(..., description="URL-friendly slug")
    price: Decimal = Field(..., ge=0, description="Product price")
    image: Optional[str] = Field(None, description="Main product image URL")
    category_name: str = Field(..., description="Category name")
    stock: int = Field(..., ge=0, description="Available stock")
    available: bool = Field(True, description="Product availability status")


class ProductDetailSchema(BaseModel):
    """
    Complete product schema for detail views.
    
    This schema includes all product information including relationships
    like images, reviews, and detailed category information.
    """
    model_config = ConfigDict(from_attributes=True)
    
    id: int
    name: str = Field(..., description="Product name")
    slug: str = Field(..., description="URL-friendly slug")
    description: str = Field(..., description="Product description")
    price: Decimal = Field(..., ge=0, description="Product price")
    stock: int = Field(..., ge=0, description="Available stock")
    available: bool = Field(True, description="Product availability status")
    created_at: datetime
    updated_at: datetime
    
    # Nested relationships
    category: CategorySchema
    images: List[ProductImageSchema] = Field(default_factory=list)
    
    @validator('price')
    def validate_price(cls, v):
        """Ensure price has maximum 2 decimal places."""
        if v.as_tuple().exponent < -2:
            raise ValueError('Price cannot have more than 2 decimal places')
        return v


class ReviewSchema(BaseModel):
    """Schema for product reviews."""
    model_config = ConfigDict(from_attributes=True)
    
    id: int
    user_name: str = Field(..., description="Reviewer name")
    rating: int = Field(..., ge=1, le=5, description="Rating from 1 to 5")
    comment: str = Field(..., description="Review comment")
    created_at: datetime


class ReviewCreateSchema(BaseModel):
    """Schema for creating new reviews."""
    rating: int = Field(..., ge=1, le=5, description="Rating from 1 to 5")
    comment: str = Field(..., min_length=1, max_length=1000, description="Review comment")


# API Response schemas
class ProductListResponse(BaseModel):
    """Response schema for product listing APIs."""
    products: List[ProductListSchema]
    total_count: int
    page: int
    page_size: int
    total_pages: int


class ProductSearchSchema(BaseModel):
    """Schema for product search parameters."""
    query: Optional[str] = Field(None, description="Search query")
    category: Optional[str] = Field(None, description="Category filter")
    min_price: Optional[Decimal] = Field(None, ge=0, description="Minimum price filter")
    max_price: Optional[Decimal] = Field(None, ge=0, description="Maximum price filter")
    sort_by: Optional[str] = Field('name', description="Sort field")
    page: int = Field(1, ge=1, description="Page number")
    page_size: int = Field(12, ge=1, le=100, description="Items per page")
    
    @validator('max_price')
    def validate_price_range(cls, v, values):
        """Ensure max_price is greater than min_price."""
        if v is not None and 'min_price' in values and values['min_price'] is not None:
            if v < values['min_price']:
                raise ValueError('max_price must be greater than min_price')
        return v
