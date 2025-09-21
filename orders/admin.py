from django.contrib import admin
from .models import Order, OrderItem, ShippingAddress


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    raw_id_fields = ['product']
    extra = 0


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ['id', 'user', 'first_name', 'last_name',
                    'email', 'city', 'status', 'paid', 'created', 'updated']
    list_filter = ['paid', 'status', 'created', 'updated']
    list_editable = ['status', 'paid']
    search_fields = ['first_name', 'last_name', 'email']
    inlines = [OrderItemInline]
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('user')


@admin.register(OrderItem)
class OrderItemAdmin(admin.ModelAdmin):
    list_display = ['order', 'product', 'price', 'quantity']
    list_filter = ['order__created']
    search_fields = ['order__id', 'product__name']


@admin.register(ShippingAddress)
class ShippingAddressAdmin(admin.ModelAdmin):
    list_display = ['user', 'first_name', 'last_name', 'city', 'state', 'is_default']
    list_filter = ['is_default', 'country', 'state']
    search_fields = ['user__username', 'first_name', 'last_name', 'city']