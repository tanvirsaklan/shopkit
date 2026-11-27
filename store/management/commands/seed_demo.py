from django.core.management.base import BaseCommand
from store.models import Category, Discount, Product, Coupon


class Command(BaseCommand):
    help = "Create a few demo categories/products (no images) so you can see the layout. Delete them later."

    def handle(self, *a, **o):
        cats = [Category.objects.get_or_create(name=n)[0] for n in ("Home", "Fashion", "Gadgets")]
        for i in range(1, 13):
            Product.objects.get_or_create(
                name=f"Demo product {i}",
                defaults=dict(category=cats[i % 3], price=500 + i * 120, stock=i * 3, is_featured=i % 3 == 0,
                              short_description="A well made demo product to preview the layout.",
                              description="<h3>About this item</h3><p>Replace this with a <strong>rich description</strong>.</p><ul><li>Feature one</li><li>Feature two</li></ul>"))
        Discount.objects.get_or_create(name="Demo sale", defaults=dict(value=15))
        Coupon.objects.get_or_create(code="WELCOME10", defaults=dict(value=10))
        self.stdout.write("Demo data created. Coupon: WELCOME10")
