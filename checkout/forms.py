from django import forms

from .catalog import PRODUCT


class OrderForm(forms.Form):
    product_id = forms.ChoiceField(choices=[(PRODUCT['id'], PRODUCT['name'])])
    buyer_name = forms.CharField(max_length=120)
    buyer_email = forms.EmailField(max_length=254)
