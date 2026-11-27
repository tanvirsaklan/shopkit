import time
import uuid
from urllib.parse import urlparse

from .services import track

SKIP = ("/dashboard", "/django-admin", "/static", "/media", "/t/", "/search/suggest", "/feeds", "/meta/", "/favicon")
BOTS = ("bot", "crawl", "spider", "slurp", "facebookexternalhit", "headless")


def classify_referrer(host, ref):
    ref = ref.lower()
    if not ref or ref == host.lower():
        return ""
    if "instagram" in ref:
        return "instagram"
    if any(k in ref for k in ("facebook", "fb.com", "fb.me", "messenger")):
        return "facebook"
    if "whatsapp" in ref or "wa.me" in ref:
        return "whatsapp"
    if "google" in ref:
        return "google"
    if "youtube" in ref:
        return "youtube"
    return ref


class TrackingMiddleware:
    """Remembers where a visitor came from (utm_*, fbclid, referrer), sets the _fbc cookie, and
    logs a server-side PageView that shares its event_id with the browser Pixel PageView."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        self._attribution(request)
        request.page_event_id = uuid.uuid4().hex
        response = self.get_response(request)

        fbclid = request.GET.get("fbclid")
        if fbclid and not request.COOKIES.get("_fbc"):
            response.set_cookie("_fbc", f"fb.1.{int(time.time() * 1000)}.{fbclid}", max_age=90 * 86400, samesite="Lax")

        ua = request.META.get("HTTP_USER_AGENT", "").lower()
        if (request.method == "GET" and response.status_code == 200
                and "text/html" in response.get("Content-Type", "")
                and not request.path.startswith(SKIP)
                and not any(b in ua for b in BOTS)
                and not (request.user.is_authenticated and request.user.is_staff)):
            track(request, "PageView", queue=False, event_id=request.page_event_id)
        return response

    @staticmethod
    def _attribution(request):
        if request.path.startswith(("/static", "/media", "/t/")):
            return
        g = request.GET
        source = g.get("utm_source", "").lower()
        if not source and g.get("fbclid"):
            source = "facebook"
        if not source:
            source = classify_referrer(request.get_host(), urlparse(request.META.get("HTTP_REFERER", "")).netloc)
        has_new = bool(g.get("utm_source") or g.get("fbclid"))
        if "attribution" not in request.session or (has_new and source):
            request.session["attribution"] = {
                "source": source or "direct",
                "medium": g.get("utm_medium", ""),
                "campaign": g.get("utm_campaign", ""),
                "landing": request.path[:200],
            }
