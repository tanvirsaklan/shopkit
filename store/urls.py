from django.urls import path
from . import views

app_name = "store"
urlpatterns = [
    path("", views.home, name="home"),
    path("products/", views.product_list, name="products"),
    path("products/<str:slug>/", views.product_detail, name="product"),
    path("search/suggest/", views.search_suggest, name="suggest"),
    path("cart/", views.cart_view, name="cart"),
    path("cart/add/<int:pk>/", views.cart_add, name="cart_add"),
    path("cart/update/<int:pk>/", views.cart_update, name="cart_update"),
    path("cart/remove/<int:pk>/", views.cart_remove, name="cart_remove"),
    path("cart/coupon/", views.coupon_apply, name="coupon"),
    path("checkout/", views.checkout, name="checkout"),
    path("order/<str:number>/", views.order_success, name="order_success"),
]
