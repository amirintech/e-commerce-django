from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.mail import send_mail
from django.conf import settings
from .models import OrderItem, Order
from .forms import OrderCreateForm
from cart.cart import Cart


@login_required
def order_create(request):
    cart = Cart(request)
    if len(cart) == 0:
        messages.error(request, 'Your cart is empty.')
        return redirect('cart:cart_detail')
    
    if request.method == 'POST':
        form = OrderCreateForm(request.POST)
        if form.is_valid():
            order = form.save(commit=False)
            order.user = request.user
            order.save()
            
            for item in cart:
                OrderItem.objects.create(
                    order=order,
                    product=item['product'],
                    price=item['price'],
                    quantity=item['quantity']
                )
                
                # Update product stock
                product = item['product']
                if product.stock >= item['quantity']:
                    product.stock -= item['quantity']
                    product.save()
            
            # Clear the cart
            cart.clear()
            
            # Send order confirmation email (optional)
            try:
                send_mail(
                    f'Order {order.id} - Confirmation',
                    f'Dear {order.first_name},\n\n'
                    f'You have successfully placed an order.\n'
                    f'Your order ID is {order.id}.',
                    settings.DEFAULT_FROM_EMAIL,
                    [order.email]
                )
            except:
                pass  # Email sending is optional
            
            messages.success(request, f'Order {order.id} placed successfully!')
            return redirect('orders:order_detail', order_id=order.id)
    else:
        # Pre-fill form with user data if available
        initial_data = {
            'first_name': request.user.first_name,
            'last_name': request.user.last_name,
            'email': request.user.email,
        }
        
        if hasattr(request.user, 'profile'):
            profile = request.user.profile
            initial_data.update({
                'address': profile.address,
                'city': profile.city,
                'postal_code': profile.postal_code,
            })
        
        form = OrderCreateForm(initial=initial_data)
    
    return render(request, 'orders/create.html', {'cart': cart, 'form': form})


@login_required
def order_detail(request, order_id):
    order = get_object_or_404(Order, id=order_id, user=request.user)
    return render(request, 'orders/detail.html', {'order': order})


@login_required
def order_list(request):
    orders = Order.objects.filter(user=request.user).order_by('-created')
    return render(request, 'orders/list.html', {'orders': orders})