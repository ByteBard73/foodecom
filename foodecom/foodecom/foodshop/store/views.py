# store/views.py
from django.shortcuts import render, get_object_or_404, redirect
from .models import Banner, Product, CartItem, Order
from django.db.models import Q
from django.contrib import messages

def home(request):
    query = request.GET.get('q')  # Get search term from URL
    products = Product.objects.all()

    if query:
        products = products.filter(
            Q(name__icontains=query) | Q(description__icontains=query)
        )

    banners = Banner.objects.all()

    return render(request, 'store/home.html', {
        'products': products,
        'banners': banners,
        'query': query,
    })

# Product detail page
def product_detail(request, pk):
    product = get_object_or_404(Product, pk=pk)
    return render(request, 'store/product_detail.html', {'product': product})


def add_to_cart(request, pk):
    product = get_object_or_404(Product, pk=pk)
    cart = request.session.get('cart', {})

    try:
        quantity = int(request.POST.get('quantity', 1))
    except (TypeError, ValueError):
        quantity = 1

    product_key = str(pk)
    if product_key in cart:
        cart[product_key] += quantity
    else:
        cart[product_key] = quantity

    request.session['cart'] = cart
    messages.success(request, f"{product.name} added to cart!")
    return redirect('cart')


def cart(request):
    cart = request.session.get('cart', {})  # get the cart dict from session, keys are product IDs, values are qty
    products = Product.objects.filter(id__in=cart.keys())  # get product objects for the IDs in cart

    # build a list of items with product and quantity
    cart_items = []
    total = 0
    for product in products:
        quantity = cart.get(str(product.id), 0)
        total_price = product.price * quantity
        total += total_price
        cart_items.append({
            'product': product,
            'quantity': quantity,
            'total_price': total_price,
        })

    return render(request, 'store/cart.html', {'cart_items': cart_items, 'total': total})

 # Checkout (cash on delivery)
def checkout(request):
    if request.method == 'POST':
        name = request.POST.get('name')
        address = request.POST.get('address')
        phone = request.POST.get('phone')

        session_cart = request.session.get('cart', {})
        if not session_cart:
            messages.warning(request, "Your cart is empty.")
            return redirect('cart')

        products = Product.objects.filter(id__in=session_cart.keys())
        items_lines = []
        total = 0
        for product in products:
            qty = session_cart.get(str(product.id), 0)
            line_total = product.price * qty
            total += line_total
            items_lines.append(f"{product.name} x {qty}")

        order = Order.objects.create(
            name=name,
            phone=phone,
            address=address,
            items='; '.join(items_lines),
            total_price=total,
            payment_method="Cash on Delivery",
        )

        # Clear the session cart
        request.session['cart'] = {}
        request.session.modified = True

        messages.success(request, f"Order #{order.id} placed successfully! Cash on delivery.")
        return redirect('home')

    # For GET, redirect to cart where the form lives
    return redirect('cart')
