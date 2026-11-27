from django.contrib import admin
from .models import Banner, Category, Coupon, Discount, Order, OrderItem, Product, ProductMedia


class MediaInline(admin.TabularInline):
    model = ProductMedia
    extra = 1


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("name", "category", "price", "stock", "is_active")
    search_fields = ("name", "sku")
    inlines = [MediaInline]


class ItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("number", "name", "total", "status", "source", "created_at")
    list_filter = ("status", "source")
    inlines = [ItemInline]


admin.site.register([Category, Banner, Coupon, Discount])
