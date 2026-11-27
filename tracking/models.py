from django.conf import settings
from django.db import models
from django.utils import timezone


class AnalyticsEvent(models.Model):
    """Every storefront event is stored here AND mirrored to Meta (browser Pixel + Conversions API)
    with the same event_id, so numbers match in both places and Meta de-duplicates."""
    name = models.CharField(max_length=64, db_index=True)       # PageView, ViewContent, AddToCart, Purchase ...
    event_id = models.CharField(max_length=64, db_index=True)
    created_at = models.DateTimeField(default=timezone.now, db_index=True)
    session_key = models.CharField(max_length=64, blank=True, db_index=True)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)
    url = models.CharField(max_length=500, blank=True)
    source = models.CharField(max_length=60, blank=True, db_index=True)   # facebook, instagram, whatsapp, google, direct...
    medium = models.CharField(max_length=60, blank=True)
    campaign = models.CharField(max_length=120, blank=True)
    label = models.CharField(max_length=200, blank=True)        # product name / search text / chat channel
    value = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    payload = models.JSONField(default=dict, blank=True)
    meta_status = models.CharField(max_length=160, blank=True)  # sent / error:... / skipped

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["name", "created_at"])]

    def __str__(self):
        return f"{self.name} {self.created_at:%Y-%m-%d %H:%M}"
