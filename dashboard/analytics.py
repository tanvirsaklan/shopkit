"""All dashboard numbers are computed here (sales from Orders, traffic from AnalyticsEvents)."""
from datetime import timedelta

from django.conf import settings
from django.db.models import Count, F, Sum
from django.db.models.functions import TruncDate
from django.utils import timezone

from accounts.models import User
from store.models import Order, OrderItem, Product
from tracking.models import AnalyticsEvent


def _days(since):
    today = timezone.localdate()
    start = since.date() if hasattr(since, "date") else since
    return [start + timedelta(days=i) for i in range((today - start).days + 1)]


def _series(rows, days, key="d", val="v"):
    m = {r[key]: float(r[val] or 0) for r in rows}
    return [m.get(d, 0) for d in days]


def sales_data(days=30):
    since = timezone.now() - timedelta(days=days - 1)
    since = since.replace(hour=0, minute=0, second=0, microsecond=0)
    orders = Order.objects.filter(created_at__gte=since).exclude(status="cancelled")
    day_list = _days(timezone.localtime(since))
    labels = [d.strftime("%d %b") for d in day_list]

    daily = orders.annotate(d=TruncDate("created_at")).values("d").annotate(v=Sum("total"), n=Count("id"))
    revenue = sum(o["v"] or 0 for o in daily)
    n_orders = sum(o["n"] for o in daily)
    all_status = Order.objects.filter(created_at__gte=since).values("status").annotate(n=Count("id"))
    top = (OrderItem.objects.filter(order__in=orders).values("name")
           .annotate(qty=Sum("quantity"), rev=Sum(F("unit_price") * F("quantity"))).order_by("-rev")[:8])
    by_source = orders.values("source").annotate(n=Count("id"), rev=Sum("total")).order_by("-rev")
    by_cat = (OrderItem.objects.filter(order__in=orders).values(c=F("product__category__name"))
              .annotate(rev=Sum(F("unit_price") * F("quantity"))).order_by("-rev")[:8])

    return {
        "kpi": {
            "revenue": float(revenue), "orders": n_orders,
            "aov": float(revenue) / n_orders if n_orders else 0,
            "customers": User.objects.filter(date_joined__gte=since, is_staff=False).count(),
            "pending": Order.objects.filter(status="pending").count(),
        },
        "revenue": {"labels": labels, "values": _series(daily, day_list, val="v"), "orders": _series(daily, day_list, val="n")},
        "status": {"labels": [s["status"].title() for s in all_status], "values": [s["n"] for s in all_status]},
        "top_products": {"labels": [t["name"][:28] for t in top], "values": [float(t["rev"]) for t in top], "qty": [t["qty"] for t in top]},
        "sources": {"labels": [(s["source"] or "direct").title() for s in by_source], "values": [float(s["rev"]) for s in by_source],
                    "orders": [s["n"] for s in by_source]},
        "categories": {"labels": [(c["c"] or "Uncategorised") for c in by_cat], "values": [float(c["rev"]) for c in by_cat]},
    }


def traffic_data(days=30):
    since = timezone.now() - timedelta(days=days - 1)
    since = since.replace(hour=0, minute=0, second=0, microsecond=0)
    ev = AnalyticsEvent.objects.filter(created_at__gte=since)
    day_list = _days(timezone.localtime(since))
    labels = [d.strftime("%d %b") for d in day_list]

    pv = ev.filter(name="PageView")
    pv_daily = pv.annotate(d=TruncDate("created_at")).values("d").annotate(v=Count("id"))
    visitors_daily = pv.annotate(d=TruncDate("created_at")).values("d").annotate(v=Count("session_key", distinct=True))
    visitors = pv.values("session_key").distinct().count()
    funnel_names = ["PageView", "ViewContent", "AddToCart", "InitiateCheckout", "Purchase"]
    counts = {r["name"]: r["n"] for r in ev.filter(name__in=funnel_names).values("name").annotate(n=Count("session_key", distinct=True))}
    purchases = ev.filter(name="Purchase").count()
    src = pv.values("source").annotate(n=Count("session_key", distinct=True)).order_by("-n")[:8]
    chat = ev.filter(name="Contact").values("label").annotate(n=Count("id")).order_by("-n")
    inbound = ev.filter(name="MetaWebhook").values("label").annotate(n=Count("id")).order_by("-n")
    viewed = ev.filter(name="ViewContent").values("label").annotate(n=Count("id")).order_by("-n")[:8]
    searches = ev.filter(name="Search").values("label").annotate(n=Count("id")).order_by("-n")[:8]
    meta = ev.values("meta_status").annotate(n=Count("id"))
    meta_ok = sum(m["n"] for m in meta if m["meta_status"] == "sent")
    meta_err = sum(m["n"] for m in meta if m["meta_status"].startswith("error"))
    meta_skip = sum(m["n"] for m in meta if m["meta_status"] in ("skipped", ""))
    return {
        "kpi": {"pageviews": pv.count(), "visitors": visitors, "purchases": purchases,
                "conversion": round(purchases / visitors * 100, 2) if visitors else 0},
        "traffic": {"labels": labels, "pageviews": _series(pv_daily, day_list), "visitors": _series(visitors_daily, day_list)},
        "funnel": {"labels": ["Visited", "Viewed product", "Added to cart", "Started checkout", "Purchased"],
                   "values": [counts.get(n, 0) for n in funnel_names]},
        "sources": {"labels": [(s["source"] or "direct").title() for s in src], "values": [s["n"] for s in src]},
        "chat": {"labels": [(c["label"] or "?").title() for c in chat], "values": [c["n"] for c in chat]},
        "inbound": {"labels": [(c["label"] or "?") for c in inbound], "values": [c["n"] for c in inbound]},
        "viewed": list(viewed), "searches": list(searches),
        "meta": {"enabled": bool(settings.META["pixel_id"]), "capi": bool(settings.META["access_token"]),
                 "test_mode": bool(settings.META["test_event_code"]), "ok": meta_ok, "err": meta_err, "skipped": meta_skip},
    }


def low_stock():
    return Product.objects.filter(is_active=True, stock__lte=settings.SHOP["low_stock"]).order_by("stock")[:8]
