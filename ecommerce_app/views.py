from decimal import Decimal
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .cart import calculate_cart_total, get_or_create_cart
from .forms import CategoryForm, CheckoutForm, ProductForm
from .models import Category, Order, OrderItem, Product


def product_list(request, category_slug=None):
    categories = Category.objects.filter(is_active=True)
    products = Product.objects.filter(is_available=True).select_related("category")

    selected_category = None
    if category_slug:
        selected_category = get_object_or_404(
            Category, slug=category_slug, is_active=True
        )
        products = products.filter(category=selected_category)

    query = request.GET.get("q", "").strip()
    if query:
        products = products.filter(name__icontains=query)

    cart = get_or_create_cart(request)
    _, _, cart_count = calculate_cart_total(cart)

    context = {
        "categories": categories,
        "selected_category": selected_category,
        "products": products,
        "search_query": query,
        "cart_count": cart_count,
    }
    return render(request, "ecommerce_app/product_list.html", context)


def product_detail(request, slug):
    product = get_object_or_404(
        Product.objects.select_related("category"),
        slug=slug,
        is_available=True,
    )
    related_products = Product.objects.filter(
        category=product.category, is_available=True
    ).exclude(pk=product.pk)[:4]

    cart = get_or_create_cart(request)
    _, _, cart_count = calculate_cart_total(cart)

    context = {
        "product": product,
        "related_products": related_products,
        "cart_count": cart_count,
    }
    return render(request, "ecommerce_app/product_detail.html", context)


def cart_detail(request):
    cart = get_or_create_cart(request)
    items, total_price, cart_count = calculate_cart_total(cart)

    context = {
        "cart": cart,
        "items": items,
        "total_price": total_price,
        "cart_count": cart_count,
    }
    return render(request, "ecommerce_app/cart_detail.html", context)


@require_POST
def cart_add(request, product_id):
    product = get_object_or_404(Product, pk=product_id, is_available=True)
    try:
        quantity = int(request.POST.get("quantity", 1))
    except (TypeError, ValueError):
        quantity = 1

    if quantity < 1:
        messages.error(request, "Quantity must be at least 1.")
        return redirect("ecommerce_app:product_detail", slug=product.slug)

    if product.stock < quantity:
        messages.error(
            request, f"Only {product.stock} unit(s) of {product.name} available."
        )
        return redirect("ecommerce_app:product_detail", slug=product.slug)

    cart = get_or_create_cart(request)
    item, created = cart.items.get_or_create(
        product=product, defaults={"quantity": quantity}
    )
    if not created:
        new_qty = item.quantity + quantity
        if new_qty > product.stock:
            messages.error(
                request, f"Cannot add more than {product.stock} unit(s) in stock."
            )
            return redirect("ecommerce_app:cart_detail")
        item.quantity = new_qty
        item.save(update_fields=["quantity", "updated_at"])

    messages.success(request, f"Added {product.name} to your cart.")
    return redirect("ecommerce_app:cart_detail")


@require_POST
def cart_update(request, item_id):
    cart = get_or_create_cart(request)
    item = get_object_or_404(cart.items.select_related("product"), pk=item_id)

    try:
        quantity = int(request.POST.get("quantity", 1))
    except (TypeError, ValueError):
        quantity = 1

    if quantity <= 0:
        item.delete()
        messages.info(request, "Item removed from cart.")
    elif quantity > item.product.stock:
        messages.error(
            request, f"Only {item.product.stock} unit(s) available for {item.product.name}."
        )
    else:
        item.quantity = quantity
        item.save(update_fields=["quantity", "updated_at"])
        messages.success(request, "Cart updated.")

    return redirect("ecommerce_app:cart_detail")


@require_POST
def cart_remove(request, item_id):
    cart = get_or_create_cart(request)
    item = get_object_or_404(cart.items, pk=item_id)
    item.delete()
    messages.info(request, "Item removed from cart.")
    return redirect("ecommerce_app:cart_detail")


def checkout(request):
    cart = get_or_create_cart(request)
    items, total_price, cart_count = calculate_cart_total(cart)

    if not items.exists():
        messages.warning(request, "Your cart is empty.")
        return redirect("ecommerce_app:product_list")

    if request.method == "POST":
        form = CheckoutForm(request.POST)
        if form.is_valid():
            with transaction.atomic():
                locked_items = list(
                    cart.items.select_for_update().select_related("product")
                )
                if not locked_items:
                    messages.warning(request, "Your cart is empty.")
                    return redirect("ecommerce_app:product_list")

                computed_total = Decimal("0.00")
                for item in locked_items:
                    product = item.product
                    if not product.is_available or product.stock < item.quantity:
                        messages.error(
                            request,
                            f"{product.name} does not have enough stock ({product.stock} left).",
                        )
                        return redirect("ecommerce_app:cart_detail")
                    computed_total += product.price * item.quantity

                order = form.save(commit=False)
                if request.user.is_authenticated:
                    order.user = request.user
                order.total_price = computed_total
                order.save()

                for item in locked_items:
                    product = item.product
                    OrderItem.objects.create(
                        order=order,
                        product=product,
                        product_name=product.name,
                        unit_price=product.price,
                        quantity=item.quantity,
                    )
                    product.stock -= item.quantity
                    product.save(update_fields=["stock", "updated_at"])

                cart.items.all().delete()

            messages.success(request, f"Order #{order.pk} placed successfully.")
            return redirect("ecommerce_app:order_confirmation", order_id=order.pk)
    else:
        initial_data = {}
        if request.user.is_authenticated:
            full_name = request.user.get_full_name().strip() or request.user.username
            initial_data = {
                "full_name": full_name,
                "email": request.user.email,
            }
        form = CheckoutForm(initial=initial_data)

    context = {
        "form": form,
        "items": items,
        "total_price": total_price,
        "cart_count": cart_count,
    }
    return render(request, "ecommerce_app/checkout.html", context)


def order_confirmation(request, order_id):
    order = get_object_or_404(Order.objects.prefetch_related("items"), pk=order_id)
    cart = get_or_create_cart(request)
    _, _, cart_count = calculate_cart_total(cart)

    context = {
        "order": order,
        "cart_count": cart_count,
    }
    return render(request, "ecommerce_app/order_confirmation.html", context)


def signup_view(request):
    if request.user.is_authenticated:
        return redirect("ecommerce_app:product_list")
    if request.method == "POST":
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, f"Welcome, {user.username}! Your account is ready.")
            return redirect("ecommerce_app:product_list")
    else:
        form = UserCreationForm()

    cart = get_or_create_cart(request)
    _, _, cart_count = calculate_cart_total(cart)
    return render(
        request,
        "ecommerce_app/signup.html",
        {"form": form, "cart_count": cart_count},
    )


@login_required
def manage_products(request):
    products = Product.objects.select_related("category").all()
    categories = Category.objects.all()
    cart = get_or_create_cart(request)
    _, _, cart_count = calculate_cart_total(cart)
    return render(
        request,
        "ecommerce_app/manage_products.html",
        {"products": products, "categories": categories, "cart_count": cart_count},
    )


@login_required
def product_create(request):
    if request.method == "POST":
        form = ProductForm(request.POST, request.FILES)
        if form.is_valid():
            product = form.save()
            messages.success(request, f"Created product '{product.name}'.")
            return redirect("ecommerce_app:manage_products")
    else:
        form = ProductForm()

    cart = get_or_create_cart(request)
    _, _, cart_count = calculate_cart_total(cart)
    return render(
        request,
        "ecommerce_app/product_form.html",
        {"form": form, "title": "Add Product", "cart_count": cart_count},
    )


@login_required
def product_update(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if request.method == "POST":
        form = ProductForm(request.POST, request.FILES, instance=product)
        if form.is_valid():
            form.save()
            messages.success(request, f"Updated product '{product.name}'.")
            return redirect("ecommerce_app:manage_products")
    else:
        form = ProductForm(instance=product)

    cart = get_or_create_cart(request)
    _, _, cart_count = calculate_cart_total(cart)
    return render(
        request,
        "ecommerce_app/product_form.html",
        {"form": form, "title": f"Edit: {product.name}", "cart_count": cart_count},
    )


@login_required
@require_POST
def product_delete(request, pk):
    product = get_object_or_404(Product, pk=pk)
    name = product.name
    product.delete()
    messages.info(request, f"Deleted product '{name}'.")
    return redirect("ecommerce_app:manage_products")


@login_required
def category_create(request):
    if request.method == "POST":
        form = CategoryForm(request.POST)
        if form.is_valid():
            category = form.save()
            messages.success(request, f"Created category '{category.name}'.")
            return redirect("ecommerce_app:manage_products")
    else:
        form = CategoryForm()

    cart = get_or_create_cart(request)
    _, _, cart_count = calculate_cart_total(cart)
    return render(
        request,
        "ecommerce_app/category_form.html",
        {"form": form, "title": "Add Category", "cart_count": cart_count},
    )