from django.urls import path
from . import views

app_name = 'api'

urlpatterns = [
    # Product APIs
    path('products/', views.product_list_api, name='product_list'),
    path('products/<int:product_id>/', views.product_detail_api, name='product_detail'),
    path('products/<int:product_id>/reviews/', views.add_review_api, name='add_review'),
    
    # Cart APIs
    path('cart/', views.cart_api, name='cart'),
    path('cart/add/', views.add_to_cart_api, name='add_to_cart'),
    
    # Order APIs  
    path('orders/<int:order_id>/', views.order_detail_api, name='order_detail'),
]
