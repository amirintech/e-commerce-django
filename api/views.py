"""
API views demonstrating Pydantic integration with Django.

This module shows how to use Pydantic schemas for:
1. Request validation
2. Response serialization  
3. Type safety
4. API documentation
"""

from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_exempt
from django.shortcuts import get_object_or_404
from django.core.paginator import Paginator
from django.contrib.auth.decorators import login_required
from pydantic import ValidationError
import json
from typing import Dict, Any

# Import our Pydantic schemas
from schemas.products import (
    ProductListSchema, ProductDetailSchema, ProductSearchSchema,
    ProductListResponse, ReviewCreateSchema
)
from schemas.cart import CartSchema, AddToCartSchema, CartResponse, CartItemSchema
from schemas.orders import OrderDetailSchema, OrderCreateSchema

# Import Django models
from products.models import Product, Category, Review
from cart.cart import Cart
from orders.models import Order


def pydantic_response(schema_class, data, status=200) -> JsonResponse:
    """
    Helper function to serialize data using Pydantic schemas.
    
    This ensures consistent API responses and automatic validation.
    """
    try:
        validated_data = schema_class.model_validate(data)
        return JsonResponse(validated_data.model_dump(), status=status)
    except ValidationError as e:
        return JsonResponse({"error": "Serialization error", "details": e.errors()}, status=500)


def validate_json_request(schema_class, request_data: str):
    """
    Helper function to validate incoming JSON using Pydantic schemas.
    
    Returns validated data or raises ValidationError.
    """
    try:
        data = json.loads(request_data)
        return schema_class.model_validate(data)
    except json.JSONDecodeError:
        raise ValidationError([{"msg": "Invalid JSON format"}])


@require_http_methods(["GET"])
def product_list_api(request):
    """
    API endpoint for product listing with search and filtering.
    
    DESIGN CHOICE: Using Pydantic for request validation ensures
    that all query parameters are properly typed and validated.
    """
    try:
        # Validate query parameters using Pydantic
        search_params = ProductSearchSchema.model_validate({
            'query': request.GET.get('query'),
            'category': request.GET.get('category'),
            'min_price': request.GET.get('min_price'),
            'max_price': request.GET.get('max_price'),
            'sort_by': request.GET.get('sort_by', 'name'),
            'page': int(request.GET.get('page', 1)),
            'page_size': min(int(request.GET.get('page_size', 12)), 100),  # Limit page size
        })
    except ValidationError as e:
        return JsonResponse({"error": "Invalid parameters", "details": e.errors()}, status=400)
    
    # Build queryset based on validated parameters
    products = Product.objects.filter(available=True).select_related('category')
    
    # Apply filters
    if search_params.query:
        products = products.filter(name__icontains=search_params.query)
    
    if search_params.category:
        products = products.filter(category__slug=search_params.category)
    
    if search_params.min_price:
        products = products.filter(price__gte=search_params.min_price)
    
    if search_params.max_price:
        products = products.filter(price__lte=search_params.max_price)
    
    # Apply sorting
    sort_mapping = {
        'name': 'name',
        'price_low': 'price',
        'price_high': '-price',
        'newest': '-created_at',
    }
    products = products.order_by(sort_mapping.get(search_params.sort_by, 'name'))
    
    # Pagination
    paginator = Paginator(products, search_params.page_size)
    page_obj = paginator.get_page(search_params.page)
    
    # Serialize products using Pydantic
    product_data = []
    for product in page_obj:
        product_data.append({
            'id': product.id,
            'name': product.name,
            'slug': product.slug,
            'price': product.price,
            'image': product.image.url if product.image else None,
            'category_name': product.category.name,
            'stock': product.stock,
            'available': product.available,
        })
    
    # Create response using Pydantic schema
    response_data = {
        'products': product_data,
        'total_count': paginator.count,
        'page': page_obj.number,
        'page_size': search_params.page_size,
        'total_pages': paginator.num_pages,
    }
    
    return pydantic_response(ProductListResponse, response_data)


@require_http_methods(["GET"])
def product_detail_api(request, product_id: int):
    """
    API endpoint for product details.
    
    DESIGN CHOICE: Using get_object_or_404 follows Django best practices
    for handling missing resources.
    """
    product = get_object_or_404(Product, id=product_id, available=True)
    
    # Prepare product data for Pydantic serialization
    product_data = {
        'id': product.id,
        'name': product.name,
        'slug': product.slug,
        'description': product.description,
        'price': product.price,
        'stock': product.stock,
        'available': product.available,
        'created_at': product.created_at,
        'updated_at': product.updated_at,
        'category': {
            'id': product.category.id,
            'name': product.category.name,
            'slug': product.category.slug,
            'description': product.category.description or '',
            'created_at': product.category.created_at,
            'updated_at': product.category.updated_at,
        },
        'images': [
            {
                'id': img.id,
                'image': img.image.url,
                'alt_text': img.alt_text or '',
            }
            for img in product.images.all()
        ]
    }
    
    return pydantic_response(ProductDetailSchema, product_data)


@csrf_exempt  # For API endpoints, typically you'd use proper API authentication
@require_http_methods(["POST"])
@login_required
def add_review_api(request, product_id: int):
    """
    API endpoint for adding product reviews.
    
    DESIGN CHOICE: Using Pydantic for input validation ensures
    rating is within valid range and comment meets requirements.
    """
    product = get_object_or_404(Product, id=product_id)
    
    try:
        # Validate request data using Pydantic
        review_data = validate_json_request(ReviewCreateSchema, request.body)
    except ValidationError as e:
        return JsonResponse({"error": "Invalid data", "details": e.errors()}, status=400)
    
    # Create or update review
    review, created = Review.objects.get_or_create(
        product=product,
        user=request.user,
        defaults={
            'rating': review_data.rating,
            'comment': review_data.comment
        }
    )
    
    if not created:
        review.rating = review_data.rating
        review.comment = review_data.comment
        review.save()
    
    return JsonResponse({
        "success": True,
        "message": "Review added successfully!" if created else "Review updated successfully!",
        "review_id": review.id
    })


@require_http_methods(["GET"])
@login_required
def cart_api(request):
    """
    API endpoint to get current cart contents.
    
    DESIGN CHOICE: Using Pydantic ensures consistent cart data structure
    and validates calculated totals.
    """
    cart = Cart(request)
    
    # Convert cart data to format suitable for Pydantic validation
    cart_items = []
    for item in cart:
        cart_items.append({
            'product_id': item['product'].id,
            'product_name': item['product'].name,
            'product_slug': item['product'].slug,
            'price': item['price'],
            'quantity': item['quantity'],
            'total_price': item['total_price'],
            'product_image': item['product'].image.url if item['product'].image else None,
            'stock': item['product'].stock,
        })
    
    cart_data = {
        'items': cart_items,
        'total_cost': cart.get_total_price(),
        'total_items': len(cart),
        'item_count': cart.get_item_count(),
    }
    
    return pydantic_response(CartSchema, cart_data)


@csrf_exempt
@require_http_methods(["POST"])
def add_to_cart_api(request):
    """
    API endpoint to add items to cart.
    
    DESIGN CHOICE: Pydantic validation ensures quantity is within
    acceptable range and product_id is valid.
    """
    try:
        # Validate request data
        cart_data = validate_json_request(AddToCartSchema, request.body)
    except ValidationError as e:
        return JsonResponse({"error": "Invalid data", "details": e.errors()}, status=400)
    
    # Get product and validate stock
    try:
        product = Product.objects.get(id=cart_data.product_id, available=True)
    except Product.DoesNotExist:
        return JsonResponse({"error": "Product not found or unavailable"}, status=404)
    
    if product.stock < cart_data.quantity:
        return JsonResponse({"error": "Insufficient stock"}, status=400)
    
    # Add to cart
    cart = Cart(request)
    cart.add(
        product=product,
        quantity=cart_data.quantity,
        override_quantity=cart_data.override
    )
    
    # Return updated cart information (simplified for this response)
    response_data = {
        "success": True,
        "message": f"{product.name} added to cart",
        "cart_count": len(cart),
        "cart_total": str(cart.get_total_price()),
    }
    
    # Return simple JSON response for add to cart
    return JsonResponse(response_data)


@require_http_methods(["GET"])
@login_required
def order_detail_api(request, order_id: int):
    """
    API endpoint for order details.
    
    DESIGN CHOICE: Pydantic ensures order data is properly structured
    and all calculations are validated.
    """
    order = get_object_or_404(Order, id=order_id, user=request.user)
    
    # Prepare order data for Pydantic serialization
    order_data = {
        'id': order.id,
        'status': order.status,
        'first_name': order.first_name,
        'last_name': order.last_name,
        'email': order.email,
        'address': order.address,
        'postal_code': order.postal_code,
        'city': order.city,
        'created': order.created,
        'updated': order.updated,
        'paid': order.paid,
        'total_cost': order.get_total_cost(),
        'items': [
            {
                'id': item.id,
                'product_name': item.product.name,
                'product_id': item.product.id,
                'price': item.price,
                'quantity': item.quantity,
                'total_cost': item.get_cost(),
            }
            for item in order.items.all()
        ]
    }
    
    return pydantic_response(OrderDetailSchema, order_data)