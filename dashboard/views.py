import os
import uuid
from functools import wraps

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.views import redirect_to_login
from django.core.files.storage import default_storage
from django.db import transaction
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST
from PIL import Image

from store.models import Banner, Category, Coupon, Discount, Order, Product
from store.templatetags.store_tags import money

from . import analytics
from .forms import BannerForm, CategoryForm, CouponForm, DiscountForm, MediaFormSet, ProductForm


def staff_required(view):
    @wraps(view)
    def wrapper(request, *a, **k):
        if not (request.user.is_authenticated and request.user.is_staff):
            return redirect_to_login(request.get_full_path(), reverse("accounts:login"))
        return view(request, *a, **k)
    return wrapper


def _range(request):
    try:
        d = int(request.GET.get("days", 30))
    except ValueError:
        d = 30
    return d if d in (7, 30, 90, 365) else 30


# ------------------------------------------------------------------ overview + analytics
@staff_required
def overview(request):
    days = _range(request)
    data = analytics.sales_data(days)
    return render(request, "dashboard/overview.html", {
        "days": days, "data": data, "low_stock": analytics.low_stock(),
        "recent": Order.objects.select_related("user")[:8], "active": "overview"})


@staff_required
def traffic(request):
    days = _range(request)
    return render(request, "dashboard/analytics.html", {"days": days, "data": analytics.traffic_data(days), "active": "analytics"})


# ------------------------------------------------------------------ generic CRUD
def _img(obj, attr="image"):
    f = getattr(obj, attr, None)
    return {"img": f.url} if f else {"text": "-"}


def _yes(v):
    return {"text": "Yes" if v else "No", "badge": "ok" if v else "off"}


def _when(a, b):
    f = lambda d: d.strftime("%d %b %Y") if d else "..."
    return {"text": f"{f(a)} to {f(b)}" if (a or b) else "Always"}


CRUD = {
    "categories": dict(model=Category, form=CategoryForm, title="Category", plural="Categories",
                       cols=["Category", "Parent", "Order", "Active"],
                       row=lambda o: [{"text": o.name}, {"text": o.parent or "-"}, {"text": o.position}, _yes(o.is_active)]),
    "banners": dict(model=Banner, form=BannerForm, title="Banner", plural="Home banners",
                    cols=["Image", "Title", "Order", "Active"],
                    row=lambda o: [_img(o), {"text": o.title}, {"text": o.position}, _yes(o.is_active)]),
    "discounts": dict(model=Discount, form=DiscountForm, title="Discount", plural="Discounts",
                      cols=["Name", "Value", "Applies to", "When", "Live"],
                      row=lambda o: [{"text": o.name},
                                     {"text": f"{o.value}%" if o.kind == "percent" else money(o.value)},
                                     {"text": ("Whole store" if not o.products.exists() and not o.categories.exists()
                                               else f"{o.products.count()} products, {o.categories.count()} categories")},
                                     _when(o.starts_at, o.ends_at), _yes(o.is_live)]),
    "coupons": dict(model=Coupon, form=CouponForm, title="Coupon", plural="Coupons",
                    cols=["Code", "Value", "Min order", "Used", "Valid", "Active"],
                    row=lambda o: [{"text": o.code}, {"text": f"{o.value}%" if o.kind == "percent" else money(o.value)},
                                   {"text": money(o.min_order)}, {"text": f"{o.used_count}/{o.max_uses or '∞'}"},
                                   _when(o.valid_from, o.valid_to), _yes(o.is_active)]),
    "products": dict(model=Product, form=ProductForm, title="Product", plural="Products",
                     cols=["", "Product", "Category", "Price", "Stock", "Active"],
                     row=lambda o: [{"img": o.cover_url()}, {"text": o.name}, {"text": o.category or "-"},
                                    {"text": money(o.pricing["final"]) + (f"  (was {money(o.price)})" if o.pricing["has_discount"] else "")},
                                    {"text": o.stock, "badge": "warn" if o.stock <= settings.SHOP["low_stock"] else ""}, _yes(o.is_active)]),
}


def _cfg(key):
    if key not in CRUD:
        from django.http import Http404
        raise Http404
    return CRUD[key]


def _urls(key, obj=None):
    if key == "products":
        new, edit = reverse("dash:product_new"), (reverse("dash:product_edit", args=[obj.pk]) if obj else "")
    else:
        new, edit = reverse("dash:crud_new", args=[key]), (reverse("dash:crud_edit", args=[key, obj.pk]) if obj else "")
    return new, edit


@staff_required
def crud_list(request, key):
    cfg = _cfg(key)
    qs = cfg["model"].objects.all()
    if key == "products":
        qs = qs.select_related("category").prefetch_related("media")
        q = request.GET.get("q", "").strip()
        if q:
            qs = qs.filter(name__icontains=q)
    rows = [{"cells": cfg["row"](o), "edit": _urls(key, o)[1], "delete": reverse("dash:crud_delete", args=[key, o.pk])} for o in qs[:300]]
    return render(request, "dashboard/crud_list.html", {"cfg": cfg, "key": key, "rows": rows, "new_url": _urls(key)[0], "active": key})


@staff_required
def crud_edit(request, key, pk=None):
    cfg = _cfg(key)
    obj = get_object_or_404(cfg["model"], pk=pk) if pk else None
    form = cfg["form"](request.POST or None, request.FILES or None, instance=obj)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, f"{cfg['title']} saved.")
        return redirect("dash:crud_list", key=key)
    return render(request, "dashboard/crud_form.html", {"cfg": cfg, "form": form, "obj": obj, "key": key, "active": key})


@staff_required
@require_POST
def crud_delete(request, key, pk):
    cfg = _cfg(key)
    obj = get_object_or_404(cfg["model"], pk=pk)
    name = str(obj)
    obj.delete()
    messages.success(request, f"Deleted “{name}”.")
    return redirect("dash:crud_list", key=key)


# ------------------------------------------------------------------ product editor (rich text + media formset)
@staff_required
def product_edit(request, pk=None):
    product = get_object_or_404(Product, pk=pk) if pk else None
    form = ProductForm(request.POST or None, instance=product)
    formset = MediaFormSet(request.POST or None, request.FILES or None, instance=product, prefix="media")
    if request.method == "POST" and form.is_valid() and formset.is_valid():
        with transaction.atomic():
            obj = form.save()
            formset.instance = obj
            formset.save()
        messages.success(request, "Product saved.")
        return redirect("dash:crud_list", key="products")
    return render(request, "dashboard/product_form.html", {"form": form, "formset": formset, "obj": product, "active": "products"})


@staff_required
@require_POST
def upload_image(request):
    """Image upload used by the rich-text editor."""
    f = request.FILES.get("image")
    if not f or f.size > 5 * 1024 * 1024:
        return JsonResponse({"error": "Choose an image under 5 MB."}, status=400)
    ext = os.path.splitext(f.name)[1].lower()
    if ext not in (".jpg", ".jpeg", ".png", ".gif", ".webp"):
        return JsonResponse({"error": "Unsupported image type."}, status=400)
    try:
        Image.open(f).verify()
        f.seek(0)
    except Exception:
        return JsonResponse({"error": "That file is not a valid image."}, status=400)
    path = default_storage.save(f"editor/{uuid.uuid4().hex}{ext}", f)
    return JsonResponse({"url": default_storage.url(path)})


# ------------------------------------------------------------------ orders
@staff_required
def orders(request):
    qs = Order.objects.all()
    status = request.GET.get("status", "")
    if status:
        qs = qs.filter(status=status)
    q = request.GET.get("q", "").strip()
    if q:
        qs = qs.filter(number__icontains=q) | qs.filter(name__icontains=q) | qs.filter(phone__icontains=q)
    return render(request, "dashboard/orders.html", {"orders": qs[:200], "statuses": Order.STATUSES, "status": status, "active": "orders"})


@staff_required
def order_detail(request, pk):
    order = get_object_or_404(Order.objects.prefetch_related("items"), pk=pk)
    if request.method == "POST":
        new = request.POST.get("status")
        if new in dict(Order.STATUSES):
            if new == "cancelled" and order.status != "cancelled":      # return stock
                for it in order.items.select_related("product"):
                    if it.product:
                        Product.objects.filter(pk=it.product_id).update(stock=it.product.stock + it.quantity)
            order.status = new
            order.save(update_fields=["status"])
            messages.success(request, "Order updated.")
        return redirect("dash:order_detail", pk=pk)
    return render(request, "dashboard/order_detail.html", {"order": order, "statuses": Order.STATUSES, "active": "orders"})
