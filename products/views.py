from django.shortcuts import render, get_object_or_404
from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
from django.db.models import Q, Avg
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from .models import Category, Product, Review
from accounts.models import WishlistItem, Wishlist


def product_list(request, category_slug=None):
    category = None
    categories = Category.objects.all()
    products = Product.objects.filter(available=True)
    
    if category_slug:
        category = get_object_or_404(Category, slug=category_slug)
        products = products.filter(category=category)
    
    # Search functionality
    search_query = request.GET.get('search')
    if search_query:
        products = products.filter(
            Q(name__icontains=search_query) |
            Q(description__icontains=search_query) |
            Q(category__name__icontains=search_query)
        )
    
    # Sorting
    sort_by = request.GET.get('sort', 'name')
    if sort_by == 'price_low':
        products = products.order_by('price')
    elif sort_by == 'price_high':
        products = products.order_by('-price')
    elif sort_by == 'newest':
        products = products.order_by('-created_at')
    else:
        products = products.order_by('name')
    
    # Pagination
    paginator = Paginator(products, 12)  # 12 products per page
    page = request.GET.get('page')
    try:
        products = paginator.page(page)
    except PageNotAnInteger:
        products = paginator.page(1)
    except EmptyPage:
        products = paginator.page(paginator.num_pages)
    
    context = {
        'category': category,
        'categories': categories,
        'products': products,
        'search_query': search_query,
        'sort_by': sort_by,
    }
    return render(request, 'products/list.html', context)


def product_detail(request, id, slug):
    product = get_object_or_404(Product, id=id, slug=slug, available=True)
    reviews = Review.objects.filter(product=product).select_related('user')
    average_rating = reviews.aggregate(Avg('rating'))['rating__avg']
    
    # Check if user has already reviewed this product
    user_review = None
    in_wishlist = False
    
    if request.user.is_authenticated:
        user_review = reviews.filter(user=request.user).first()
        try:
            wishlist = request.user.wishlist
            in_wishlist = WishlistItem.objects.filter(wishlist=wishlist, product=product).exists()
        except Wishlist.DoesNotExist:
            in_wishlist = False
    
    # Related products
    related_products = Product.objects.filter(
        category=product.category,
        available=True
    ).exclude(id=product.id)[:4]
    
    context = {
        'product': product,
        'reviews': reviews,
        'average_rating': average_rating,
        'user_review': user_review,
        'related_products': related_products,
        'in_wishlist': in_wishlist,
    }
    return render(request, 'products/detail.html', context)


@login_required
def add_review(request, product_id):
    if request.method == 'POST':
        product = get_object_or_404(Product, id=product_id)
        rating = int(request.POST.get('rating'))
        comment = request.POST.get('comment', '')
        
        # Check if user already reviewed this product
        review, created = Review.objects.get_or_create(
            product=product,
            user=request.user,
            defaults={'rating': rating, 'comment': comment}
        )
        
        if not created:
            # Update existing review
            review.rating = rating
            review.comment = comment
            review.save()
        
        return JsonResponse({
            'success': True,
            'message': 'Review added successfully!' if created else 'Review updated successfully!'
        })
    
    return JsonResponse({'success': False, 'message': 'Invalid request'})


@login_required
def toggle_wishlist(request, product_id):
    if request.method == 'POST':
        product = get_object_or_404(Product, id=product_id)
        wishlist, created = Wishlist.objects.get_or_create(user=request.user)
        
        wishlist_item = WishlistItem.objects.filter(wishlist=wishlist, product=product).first()
        
        if wishlist_item:
            # Remove from wishlist
            wishlist_item.delete()
            in_wishlist = False
            message = 'Removed from wishlist'
        else:
            # Add to wishlist
            WishlistItem.objects.create(wishlist=wishlist, product=product)
            in_wishlist = True
            message = 'Added to wishlist'
        
        return JsonResponse({
            'success': True,
            'in_wishlist': in_wishlist,
            'message': message
        })
    
    return JsonResponse({'success': False, 'message': 'Invalid request'})


def search(request):
    query = request.GET.get('q', '')
    products = []
    
    if query:
        products = Product.objects.filter(
            Q(name__icontains=query) |
            Q(description__icontains=query) |
            Q(category__name__icontains=query),
            available=True
        )
    
    # Pagination for search results
    paginator = Paginator(products, 12)
    page = request.GET.get('page')
    try:
        products = paginator.page(page)
    except PageNotAnInteger:
        products = paginator.page(1)
    except EmptyPage:
        products = paginator.page(paginator.num_pages)
    
    context = {
        'products': products,
        'query': query,
    }
    return render(request, 'products/search.html', context)