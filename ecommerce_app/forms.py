from django import forms
from .models import Category, Order, Product


class CheckoutForm(forms.ModelForm):
    class Meta:
        model = Order
        fields = ["full_name", "email", "phone", "shipping_address"]
        widgets = {
            "full_name": forms.TextInput(attrs={"placeholder": "Full name"}),
            "email": forms.EmailInput(attrs={"placeholder": "you@example.com"}),
            "phone": forms.TextInput(attrs={"placeholder": "+923001234567"}),
            "shipping_address": forms.Textarea(
                attrs={"rows": 3, "placeholder": "Street, city, postal details"}
            ),
        }


class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ["name", "slug", "is_active"]


class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = [
            "category",
            "name",
            "slug",
            "description",
            "price",
            "stock",
            "image",
            "is_available",
        ]
        widgets = {
            "description": forms.Textarea(attrs={"rows": 4}),
        }