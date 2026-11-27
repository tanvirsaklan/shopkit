from django.urls import path
from . import views

app_name = "dash"
urlpatterns = [
    path("", views.overview, name="overview"),
    path("analytics/", views.traffic, name="analytics"),
    path("orders/", views.orders, name="orders"),
    path("orders/<int:pk>/", views.order_detail, name="order_detail"),
    path("upload-image/", views.upload_image, name="upload_image"),
    path("products/new/", views.product_edit, name="product_new"),
    path("products/<int:pk>/edit/", views.product_edit, name="product_edit"),
    path("<str:key>/", views.crud_list, name="crud_list"),
    path("<str:key>/new/", views.crud_edit, name="crud_new"),
    path("<str:key>/<int:pk>/edit/", views.crud_edit, name="crud_edit"),
    path("<str:key>/<int:pk>/delete/", views.crud_delete, name="crud_delete"),
]
