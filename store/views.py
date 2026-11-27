from django.conf import settings
from django.contrib import messages
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from tracking.services import product_data, track

from .cart import Cart
from .forms import CheckoutForm
from .models import Banner, Category, Coupon, Order, OrderItem, Product

SORTS = {
    "newest": ("-created_at", "Newest first"),
    "oldest": ("created_at", "Oldest first"),
    "price_asc": ("price", "Price: low to high"),
    "price_desc": ("-price", "Price: high to low"),
    "name_asc": ("name", "Name: A to Z"),
    "name_desc": ("-name", "Name: Z to A"),
}


def _active():
    return Product.objects.filter(is_active=True).select_related("category").prefetch_related("media")


def home(request):
    ctx = {
        "banners": Banner.objects.filter(is_active=True),
        "categories": Category.objects.filter(is_active=True, parent__isnull=True)[:8],
        "featured": list(_active().filter(is_featured=True)[:12]),
        "new_arrivals": list(_active()[:8]),
    }
    return render(request, "store/home.html", ctx)


def product_list(request):
    qs = _active()
    q = request.GET.get("q", "").strip()
    cat_slug = request.GET.get("category", "")
    sort = request.GET.get("sort", "newest")
    view = request.GET.get("view", "grid")
    category = None
    if q:
        qs = qs.filter(Q(name__icontains=q) | Q(sku__icontains=q) | Q(short_description__icontains=q) | Q(category__name__icontains=q))
    if cat_slug:
        category = Category.objects.filter(slug=cat_slug).first()
        if category:
            qs = qs.filter(Q(category=category) | Q(category__parent=category))
    for key, op in (("min_price", "gte"), ("max_price", "lte")):
        try:
            qs = qs.filter(**{f"price__{op}": float(request.GET[key])})
        except (KeyError, ValueError):
            pass
    if request.GET.get("in_stock"):
        qs = qs.filter(stock__gt=0)
    qs = qs.order_by(SORTS.get(sort, SORTS["newest"])[0], "-pk")
    page = Paginator(qs, settings.SHOP["per_page"]).get_page(request.GET.get("page"))
    if q and page.number == 1:
        track(request, "Search", custom={"search_string": q}, label=q)
    return render(request, "store/product_list.html", {
        "page": page, "q": q, "category": category, "sort": sort, "sorts": [(k, v[1]) for k, v in SORTS.items()],
        "view": "list" if view == "list" else "grid",
        "categories": Category.objects.filter(is_active=True, parent__isnull=True),
        "total": page.paginator.count,
    })


def product_detail(request, slug):
    p = get_object_or_404(_active(), slug=slug)
    track(request, "ViewContent", custom=product_data(p))
    related = list(_active().filter(category=p.category).exclude(pk=p.pk)[:8]) if p.category_id else []
    media = p.media_list
    return render(request, "store/product_detail.html", {
        "p": p, "media": media, "related": related,
        "images": [m for m in media if m.kind == "image"],
        "max_qty": min(p.stock, 10),
    })


def search_suggest(request):
    q = request.GET.get("q", "").strip()
    if len(q) < settings.SHOP["search_min_chars"]:
        return JsonResponse({"results": [], "min": settings.SHOP["search_min_chars"]})
    qs = _active().filter(Q(name__icontains=q) | Q(sku__icontains=q) | Q(category__name__icontains=q))[:8]
    results = []
    for p in qs:
        pr = p.pricing
        results.append({
            "name": p.name, "url": p.get_absolute_url(), "image": p.cover_url(),
            "category": p.category.name if p.category else "",
            "price": float(pr["final"]), "old_price": float(pr["original"]) if pr["has_discount"] else None,
            "in_stock": p.in_stock,
        })
    return JsonResponse({"results": results, "min": settings.SHOP["search_min_chars"]})


# ------------------------------------------------------------------ cart
def cart_view(request):
    return render(request, "store/cart.html", {"cart": Cart(request).summary()})


@require_POST
def cart_add(request, pk):
    p = get_object_or_404(Product, pk=pk, is_active=True)
    try:
        qty = max(1, int(request.POST.get("qty", 1)))
    except ValueError:
        qty = 1
    cart = Cart(request)
    have = cart.data.get(str(pk), 0)
    ajax = request.headers.get("x-requested-with") == "XMLHttpRequest"
    if p.stock <= 0 or have + qty > p.stock:
        msg = "Sorry, not enough stock." if p.stock else "This product is out of stock."
        if ajax:
            return JsonResponse({"ok": False, "message": msg, "count": cart.count()}, status=400)
        messages.error(request, msg)
        return redirect(request.META.get("HTTP_REFERER") or "store:cart")
    cart.add(pk, qty)
    event = track(request, "AddToCart", custom=product_data(p, qty), queue=not ajax)
    if ajax:
        return JsonResponse({"ok": True, "message": f"{p.name} added to cart", "count": cart.count(), "event": event})
    messages.success(request, f"{p.name} added to cart.")
    return redirect("store:cart")


@require_POST
def cart_update(request, pk):
    try:
        qty = int(request.POST.get("qty", 1))
    except ValueError:
        qty = 1
    Cart(request).add(pk, qty, override=True)
    return redirect("store:cart")


@require_POST
def cart_remove(request, pk):
    Cart(request).remove(pk)
    return redirect("store:cart")


@require_POST
def coupon_apply(request):
    cart = Cart(request)
    code = request.POST.get("code", "").strip()
    if request.POST.get("remove"):
        cart.set_coupon(None)
        messages.info(request, "Coupon removed.")
    else:
        c = Coupon.objects.filter(code__iexact=code).first()
        ok, msg = c.validate_for(cart.summary()["subtotal"]) if c else (False, "That coupon code does not exist.")
        if ok:
            cart.set_coupon(c.code)
            messages.success(request, f"Coupon {c.code} applied.")
        else:
            messages.error(request, msg)
    return redirect("store:cart")


def checkout(request):
    cart = Cart(request)
    s = cart.summary()
    if not s["lines"]:
        messages.info(request, "Your cart is empty.")
        return redirect("store:products")
    if settings.SHOP["checkout_requires_login"] and not request.user.is_authenticated:
        messages.info(request, "Please log in or create an account to place your order.")
        return redirect(f"{reverse('accounts:login')}?next=/checkout/")

    initial = {}
    if request.user.is_authenticated:
        initial = {"name": request.user.full_name, "email": request.user.email, "phone": request.user.phone}
    form = CheckoutForm(request.POST or None, initial=initial)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            # lock rows, re-check stock
            locked = {p.pk: p for p in Product.objects.select_for_update().filter(pk__in=[l["product"].pk for l in s["lines"]])}
            for l in s["lines"]:
                if locked[l["product"].pk].stock < l["qty"]:
                    messages.error(request, f"Not enough stock for {l['product'].name}.")
                    return redirect("store:cart")
            attrib = request.session.get("attribution", {})
            order = form.save(commit=False)
            order.user = request.user if request.user.is_authenticated else None
            order.subtotal, order.discount_total, order.shipping_total, order.total = s["subtotal"], s["discount"], s["shipping"], s["total"]
            order.coupon_code = s["coupon"].code if s["coupon"] else ""
            order.source, order.medium, order.campaign = attrib.get("source", "direct"), attrib.get("medium", ""), attrib.get("campaign", "")
            order.save()
            for l in s["lines"]:
                OrderItem.objects.create(order=order, product=l["product"], name=l["product"].name, unit_price=l["unit"], quantity=l["qty"])
                p = locked[l["product"].pk]
                p.stock -= l["qty"]
                p.save(update_fields=["stock", "updated_at"])
            if s["coupon"]:
                Coupon.objects.filter(pk=s["coupon"].pk).update(used_count=s["coupon"].used_count + 1)
        cart.clear()
        track(request, "Purchase", value=order.total, label=order.number,
              custom={"content_type": "product", "content_ids": [str(l["product"].pk) for l in s["lines"]],
                      "contents": [{"id": str(l["product"].pk), "quantity": l["qty"], "item_price": float(l["unit"])} for l in s["lines"]],
                      "num_items": s["count"], "order_id": order.number},
              contact={"email": order.email, "phone": order.phone, "name": order.name})
        request.session["last_order"] = order.number
        _send_confirmation(order)
        return redirect("store:order_success", number=order.number)
    if request.method == "GET":
        track(request, "InitiateCheckout", value=s["total"], custom={"num_items": s["count"], "content_type": "product",
              "content_ids": [str(l["product"].pk) for l in s["lines"]]})
    return render(request, "store/checkout.html", {"form": form, "cart": s})


def _send_confirmation(order):
    from django.core.mail import send_mail
    try:
        lines = "\n".join(f"- {i.name} x{i.quantity}  {i.line_total}" for i in order.items.all())
        send_mail(f"Order {order.number} received - {settings.COMPANY['name']}",
                  f"Hi {order.name},\n\nThanks for your order {order.number}.\n\n{lines}\n\nTotal: {order.total}\n\n{settings.COMPANY['name']}",
                  None, [order.email], fail_silently=True)
    except Exception:
        pass


def order_success(request, number):
    order = get_object_or_404(Order, number=number)
    allowed = request.session.get("last_order") == number or (request.user.is_authenticated and order.user_id == request.user.pk)
    if not allowed:
        return redirect("store:home")
    return render(request, "store/order_success.html", {"order": order})


def not_found(request, exception):
    return render(request, "404.html", status=404)
