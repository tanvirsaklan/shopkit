import csv
import hashlib
import hmac
import json

from django.conf import settings
from django.http import HttpResponse, HttpResponseForbidden, JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from store.models import Product

from .models import AnalyticsEvent
from .services import track

ALLOWED_CLIENT_EVENTS = {"Contact"}


@require_POST
def client_event(request):
    """Browser reports an event the server can't see itself (e.g. a chat-icon click)."""
    try:
        data = json.loads(request.body or b"{}")
    except ValueError:
        return JsonResponse({"ok": False}, status=400)
    name = data.get("name")
    if name not in ALLOWED_CLIENT_EVENTS:
        return JsonResponse({"ok": False}, status=400)
    custom = {"channel": str(data.get("channel", ""))[:30]}
    track(request, name, custom=custom, label=custom["channel"], queue=False, event_id=str(data.get("event_id", ""))[:64] or None)
    return JsonResponse({"ok": True})


@csrf_exempt
def meta_webhook(request):
    """Messenger / Instagram / WhatsApp Cloud API webhook. GET = verification, POST = inbound events.
    Only counts are stored (no message text) so dashboard can show inbound chat volume."""
    token = settings.META["webhook_verify_token"]
    if request.method == "GET":
        if token and request.GET.get("hub.mode") == "subscribe" and request.GET.get("hub.verify_token") == token:
            return HttpResponse(request.GET.get("hub.challenge", ""))
        return HttpResponseForbidden()
    secret = settings.META["app_secret"]
    if secret:
        sig = request.headers.get("X-Hub-Signature-256", "")
        expected = "sha256=" + hmac.new(secret.encode(), request.body, hashlib.sha256).hexdigest()
        if not hmac.compare_digest(sig, expected):
            return HttpResponseForbidden()
    try:
        data = json.loads(request.body or b"{}")
    except ValueError:
        return HttpResponse(status=400)
    AnalyticsEvent.objects.create(
        name="MetaWebhook", event_id=hashlib.md5(request.body).hexdigest(), label=str(data.get("object", ""))[:60],
        source=str(data.get("object", ""))[:60], payload={"entries": len(data.get("entry", []))}, meta_status="n/a")
    return HttpResponse("ok")


def catalog_feed(request):
    """CSV product feed for Meta Commerce Manager (Facebook + Instagram Shops). Schedule it as a data feed URL."""
    resp = HttpResponse(content_type="text/csv; charset=utf-8")
    w = csv.writer(resp)
    w.writerow(["id", "title", "description", "availability", "condition", "price", "sale_price", "link", "image_link", "brand"])
    code = settings.SHOP["currency_code"]
    for p in Product.objects.filter(is_active=True).prefetch_related("media").select_related("category"):
        pr = p.pricing
        w.writerow([
            p.pk, p.name, p.short_description or p.name,
            "in stock" if p.stock > 0 else "out of stock", "new",
            f"{p.price:.2f} {code}", f"{pr['final']:.2f} {code}" if pr["has_discount"] else "",
            settings.SITE_URL + p.get_absolute_url(), p.cover_absolute_url(), settings.COMPANY["name"],
        ])
    return resp
