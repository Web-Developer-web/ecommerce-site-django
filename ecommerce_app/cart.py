from decimal import Decimal
from .models import Cart, CartItem


def get_or_create_cart(request):
    """Return the active Cart for a logged-in user or current session."""
    if not request.session.session_key:
        request.session.create()
    session_key = request.session.session_key

    if request.user.is_authenticated:
        cart = (
            Cart.objects.filter(user=request.user)
            .order_by("-updated_at")
            .first()
        )
        session_cart = (
            Cart.objects.filter(session_key=session_key)
            .exclude(user=request.user)
            .first()
        )

        if not cart and session_cart:
            session_cart.user = request.user
            session_cart.save(update_fields=["user", "updated_at"])
            return session_cart

        if not cart:
            cart = Cart.objects.create(user=request.user, session_key=session_key)

        if session_cart and session_cart.pk != cart.pk:
            for item in session_cart.items.select_related("product"):
                existing = CartItem.objects.filter(cart=cart, product=item.product).first()
                if existing:
                    existing.quantity += item.quantity
                    existing.save(update_fields=["quantity", "updated_at"])
                else:
                    item.cart = cart
                    item.save(update_fields=["cart"])
            session_cart.delete()

        return cart

    cart = Cart.objects.filter(session_key=session_key, user__isnull=True).first()
    if not cart:
        cart = Cart.objects.create(session_key=session_key)
    return cart


def calculate_cart_total(cart):
    items = cart.items.select_related("product")
    total = Decimal("0.00")
    total_qty = 0
    for item in items:
        total += item.product.price * item.quantity
        total_qty += item.quantity
    return items, total, total_qty