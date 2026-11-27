"""
Single entry point for analytics:  track(request, "AddToCart", value=..., custom={...})

 1. saves an AnalyticsEvent row (our own server-side analytics)
 2. sends the same event to Meta Conversions API (if META_PIXEL_ID + META_ACCESS_TOKEN are set)
 3. queues the same event (same event_id) to be fired by the browser Pixel, so Meta de-duplicates
"""
import hashlib
import json
import logging
import re
import threading
import time
import uuid

import requests
from django.conf import settings
from django.db import close_old_connections

from .models import AnalyticsEvent

log = logging.getLogger(__name__)


def _hash(value):
    value = (value or "").strip().lower()
    return hashlib.sha256(value.encode()).hexdigest() if value else None


def _client_ip(request):
    fwd = request.META.get("HTTP_X_FORWARDED_FOR")
    return fwd.split(",")[0].strip() if fwd else request.META.get("REMOTE_ADDR", "")


def meta_enabled():
    return bool(settings.META["pixel_id"] and settings.META["access_token"])


def product_data(product, qty=1):
    """Standard custom_data for a product event."""
    price = float(product.pricing["final"])
    return {
        "content_type": "product",
        "content_ids": [str(product.pk)],
        "content_name": product.name,
        "contents": [{"id": str(product.pk), "quantity": qty, "item_price": price}],
        "value": round(price * qty, 2),
        "currency": settings.SHOP["currency_code"],
    }


def _send_to_meta(payload, event_pk):
    close_old_connections()
    status = "sent"
    try:
        m = settings.META
        url = f"https://graph.facebook.com/{m['api_version']}/{m['pixel_id']}/events"
        body = {"data": [payload]}
        if m["test_event_code"]:
            body["test_event_code"] = m["test_event_code"]
        r = requests.post(url, params={"access_token": m["access_token"]}, json=body, timeout=6)
        if r.status_code != 200:
            status = f"error:{r.status_code} {r.text[:100]}"
    except Exception as exc:  # network issues must never break the shop
        status = f"error:{str(exc)[:100]}"
        log.warning("Meta CAPI failed: %s", exc)
    AnalyticsEvent.objects.filter(pk=event_pk).update(meta_status=status)
    close_old_connections()


def track(request, name, *, value=None, custom=None, label="", contact=None, queue=True, event_id=None):
    custom = dict(custom or {})
    event_id = event_id or uuid.uuid4().hex
    if value is not None:
        custom["value"] = round(float(value), 2)
        custom["currency"] = settings.SHOP["currency_code"]
    attrib = request.session.get("attribution", {}) if hasattr(request, "session") else {}
    user = request.user if getattr(request, "user", None) and request.user.is_authenticated else None

    ev = AnalyticsEvent.objects.create(
        name=name, event_id=event_id,
        session_key=(request.session.session_key or "") if hasattr(request, "session") else "",
        user=user, url=request.build_absolute_uri()[:500],
        source=attrib.get("source", "direct"), medium=attrib.get("medium", ""),
        campaign=attrib.get("campaign", ""), label=(label or custom.get("content_name", ""))[:200],
        value=custom.get("value"), payload=custom,
        meta_status="" if meta_enabled() else "skipped",
    )

    if meta_enabled():
        contact = contact or ({"email": user.email, "phone": user.phone, "name": user.full_name} if user else {})
        ud = {
            "client_ip_address": _client_ip(request),
            "client_user_agent": request.META.get("HTTP_USER_AGENT", ""),
        }
        if request.COOKIES.get("_fbp"):
            ud["fbp"] = request.COOKIES["_fbp"]
        if request.COOKIES.get("_fbc"):
            ud["fbc"] = request.COOKIES["_fbc"]
        if contact.get("email"):
            ud["em"] = [_hash(contact["email"])]
        if contact.get("phone"):
            ud["ph"] = [_hash(re.sub(r"\D", "", contact["phone"]))]
        if contact.get("name"):
            parts = contact["name"].split()
            ud["fn"] = [_hash(parts[0])]
            if len(parts) > 1:
                ud["ln"] = [_hash(parts[-1])]
        if user:
            ud["external_id"] = [_hash(str(user.pk))]
        payload = {
            "event_name": name, "event_time": int(time.time()), "event_id": event_id,
            "event_source_url": ev.url, "action_source": "website",
            "user_data": ud, "custom_data": custom,
        }
        threading.Thread(target=_send_to_meta, args=(payload, ev.pk), daemon=True).start()

    event = {"name": name, "id": event_id, "data": custom}
    if queue:
        pending = request.session.get("pending_events", [])
        pending.append(event)
        request.session["pending_events"] = pending[-10:]
    return event
