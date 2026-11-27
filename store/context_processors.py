import re
from urllib.parse import quote

from django.conf import settings

CHAT_LABELS = {"messenger": "Chat on Messenger", "whatsapp": "Chat on WhatsApp", "instagram": "Message on Instagram"}


def _auto_link(name):
    c = settings.COMPANY
    if name == "messenger" and settings.FACEBOOK_PAGE_USERNAME:
        return f"https://m.me/{settings.FACEBOOK_PAGE_USERNAME}"
    if name == "whatsapp" and c["whatsapp"]:
        return f"https://wa.me/{re.sub(r'\D', '', c['whatsapp'])}?text={quote(settings.CHAT['greeting'])}"
    if name == "instagram" and settings.INSTAGRAM_USERNAME:
        return f"https://ig.me/m/{settings.INSTAGRAM_USERNAME}"
    return ""


def chat_icons():
    cfg = settings.CHAT
    if not cfg["show"]:
        return []
    out = []
    for i, raw in enumerate(cfg["icons"]):
        name = raw.lower()
        if name not in CHAT_LABELS:
            continue
        link = cfg["links"][i] if i < len(cfg["links"]) else ""
        link = link or _auto_link(name)
        if link:
            out.append({"name": name, "label": CHAT_LABELS[name], "url": link})
    return out


def site(request):
    sess = getattr(request, "session", None)
    pending = []
    if sess is not None and "pending_events" in sess:
        pending = sess.pop("pending_events")
    cart_count = sum(sess.get("cart", {}).values()) if sess is not None else 0
    return {
        "company": settings.COMPANY,
        "theme": settings.THEME,
        "shop": settings.SHOP,
        "meta": {"pixel_id": settings.META["pixel_id"], "domain_verification": settings.META["domain_verification"]},
        "chat_icons": chat_icons(),
        "cart_count": cart_count,
        "page_event_id": getattr(request, "page_event_id", ""),
        "pending_events": pending,
        "site_url": settings.SITE_URL,
    }
