from django.contrib import admin
from .models import AnalyticsEvent


@admin.register(AnalyticsEvent)
class AnalyticsEventAdmin(admin.ModelAdmin):
    list_display = ("name", "created_at", "source", "label", "value", "meta_status")
    list_filter = ("name", "source")
    search_fields = ("label", "event_id")
