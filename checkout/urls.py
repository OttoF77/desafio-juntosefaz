from django.urls import path

from . import views

app_name = 'checkout'

urlpatterns = [
    path('', views.storefront, name='storefront'),
    path('checkout/', views.checkout_page, name='checkout-page'),
    path('pedidos/<uuid:order_id>/', views.order_page, name='order-page'),
    path('api/products/', views.products, name='products'),
    path('api/orders/', views.create_order, name='create-order'),
    path('api/orders/<uuid:order_id>/', views.order_detail, name='order-detail'),
    path('api/orders/<uuid:order_id>/payments/', views.create_payment, name='create-payment'),
]
