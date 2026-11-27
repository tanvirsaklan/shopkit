from django.urls import path
from . import views

urlpatterns = [
    path("t/event/", views.client_event, name="track_event"),
    path("meta/webhook/", views.meta_webhook, name="meta_webhook"),
    path("feeds/meta-catalog.csv", views.catalog_feed, name="meta_catalog"),
]
