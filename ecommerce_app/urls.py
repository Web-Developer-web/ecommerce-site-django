from django.contrib.auth import views as auth_views
from django.urls import path
from . import views

app_name = "ecommerce_app"

urlpatterns = [
    path("", views.product_list, name="product_list"),
    path("category/<slug:category_slug>/", views.product_list, name="product_by_category"),
    path("product/<slug:slug>/", views.product_detail, name="product_detail"),
    # CRUD for Products & Categories
    path("manage/", views.manage_products, name="manage_products"),
    path("manage/products/add/", views.product_create, name="product_create"),
    path("manage/products/<int:pk>/edit/", views.product_update, name="product_update"),
    path("manage/products/<int:pk>/delete/", views.product_delete, name="product_delete"),
    path("manage/categories/add/", views.category_create, name="category_create"),
    # Cart & Checkout
    path("cart/", views.cart_detail, name="cart_detail"),
    path("cart/add/<int:product_id>/", views.cart_add, name="cart_add"),
    path("cart/update/<int:item_id>/", views.cart_update, name="cart_update"),
    path("cart/remove/<int:item_id>/", views.cart_remove, name="cart_remove"),
    path("checkout/", views.checkout, name="checkout"),
    path("order/<int:order_id>/confirmation/", views.order_confirmation, name="order_confirmation"),
    # Auth (Sign Up, Sign In, Sign Out)
    path("signup/", views.signup_view, name="signup"),
    path(
        "login/",
        auth_views.LoginView.as_view(template_name="ecommerce_app/login.html"),
        name="login",
    ),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
]