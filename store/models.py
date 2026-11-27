import random
import re
from decimal import ROUND_HALF_UP, Decimal

import bleach
from django.conf import settings
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q
from django.db.models.signals import m2m_changed, post_delete, post_save
from django.dispatch import receiver
from django.templatetags.static import static
from django.urls import reverse
from django.utils import timezone
from django.utils.text import slugify

TWO = Decimal("0.01")


def q2(v):
    return Decimal(v).quantize(TWO, ROUND_HALF_UP)


def unique_slug(model, text, instance=None, fallback="item"):
    base = slugify(text, allow_unicode=True) or fallback
    slug, n = base, 2
    qs = model.objects.all()
    if instance and instance.pk:
        qs = qs.exclude(pk=instance.pk)
    while qs.filter(slug=slug).exists():
        slug, n = f"{base}-{n}", n + 1
    return slug


# ------------------------------------------------------------------ HTML sanitising for rich-text descriptions
ALLOWED_TAGS = ["p", "br", "strong", "b", "em", "i", "u", "s", "h2", "h3", "h4", "ul", "ol", "li", "blockquote",
                "a", "img", "span", "pre", "code", "hr", "table", "thead", "tbody", "tr", "th", "td"]
ALLOWED_ATTRS = {"*": ["class", "style"], "a": ["href", "target", "rel", "title"], "img": ["src", "alt", "width", "height"]}


def clean_html(html):
    try:
        from bleach.css_sanitizer import CSSSanitizer
        css = CSSSanitizer(allowed_css_properties=["color", "background-color", "text-align", "font-size"])
        return bleach.clean(html or "", tags=ALLOWED_TAGS, attributes=ALLOWED_ATTRS, css_sanitizer=css,
                            protocols=["http", "https", "mailto", "tel"], strip=True)
    except ImportError:  # tinycss2 missing: drop inline styles
        attrs = {**ALLOWED_ATTRS, "*": ["class"]}
        return bleach.clean(html or "", tags=ALLOWED_TAGS, attributes=attrs, protocols=["http", "https", "mailto", "tel"], strip=True)


# ------------------------------------------------------------------ catalogue
class Category(models.Model):
    name = models.CharField(max_length=120)
    slug = models.SlugField(max_length=140, unique=True, allow_unicode=True, blank=True)
    parent = models.ForeignKey("self", null=True, blank=True, on_delete=models.SET_NULL, related_name="children")
    image = models.ImageField(upload_to="categories/", blank=True)
    position = models.PositiveIntegerField(default=0, help_text="Lower numbers appear first")
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["position", "name"]
        verbose_name_plural = "categories"

    def save(self, *a, **k):
        if not self.slug:
            self.slug = unique_slug(Category, self.name, self, "category")
        super().save(*a, **k)

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return f"{reverse('store:products')}?category={self.slug}"


class Banner(models.Model):
    """Hero-slider slides on the home page."""
    title = models.CharField(max_length=140)
    subtitle = models.CharField(max_length=240, blank=True)
    image = models.ImageField(upload_to="banners/")
    button_text = models.CharField(max_length=40, blank=True, default="Shop now")
    link = models.CharField(max_length=300, blank=True, help_text="e.g. /products/ or https://...")
    position = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["position", "id"]

    def __str__(self):
        return self.title


class Product(models.Model):
    category = models.ForeignKey(Category, null=True, blank=True, on_delete=models.SET_NULL, related_name="products")
    name = models.CharField(max_length=200)
    slug = models.SlugField(max_length=220, unique=True, allow_unicode=True, blank=True)
    sku = models.CharField(max_length=60, unique=True, null=True, blank=True)
    short_description = models.CharField(max_length=300, blank=True)
    description = models.TextField(blank=True, help_text="Rich text (HTML)")
    price = models.DecimalField(max_digits=10, decimal_places=2)
    stock = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    is_featured = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def save(self, *a, **k):
        if not self.slug:
            self.slug = unique_slug(Product, self.name, self, "product")
        self.sku = (self.sku or "").strip() or None
        self.description = clean_html(self.description)
        super().save(*a, **k)

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse("store:product", args=[self.slug])

    # ---- pricing (discounts are applied automatically, see Discount)
    @property
    def pricing(self):
        if not hasattr(self, "_pricing"):
            best, label = Decimal("0"), ""
            for d in get_active_discounts():
                if d["sitewide"] or self.pk in d["products"] or self.category_id in d["categories"]:
                    amt = self.price * d["value"] / 100 if d["kind"] == "percent" else d["value"]
                    if amt > best:
                        best, label = amt, d["name"]
            final = q2(self.price - min(best, self.price))
            off = int(round((1 - final / self.price) * 100)) if self.price > 0 and final < self.price else 0
            self._pricing = {"final": final, "original": self.price, "has_discount": final < self.price,
                             "percent_off": off, "label": label}
        return self._pricing

    @property
    def final_price(self):
        return self.pricing["final"]

    @property
    def in_stock(self):
        return self.stock > 0

    # ---- media helpers (use prefetch_related("media") on lists)
    @property
    def media_list(self):
        return sorted(self.media.all(), key=lambda m: (m.position, m.pk))

    @property
    def cover(self):
        return next((m for m in self.media_list if m.kind == "image"), None)

    def cover_url(self):
        c = self.cover
        return c.file.url if c and c.file else static("images/placeholder.svg")

    def cover_absolute_url(self):
        u = self.cover_url()
        return u if u.startswith("http") else settings.SITE_URL + u

    @property
    def second_image_url(self):
        imgs = [m for m in self.media_list if m.kind == "image"]
        return imgs[1].file.url if len(imgs) > 1 and imgs[1].file else ""


VIDEO_EXT = (".mp4", ".webm", ".ogg", ".mov")
IMAGE_EXT = (".jpg", ".jpeg", ".png", ".webp", ".gif", ".avif")


class ProductMedia(models.Model):
    IMAGE, VIDEO = "image", "video"
    KINDS = [(IMAGE, "Image"), (VIDEO, "Video")]
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="media")
    kind = models.CharField(max_length=10, choices=KINDS, default=IMAGE)
    file = models.FileField(upload_to="products/", blank=True, help_text="Upload an image, or a video file (mp4/webm)")
    video_url = models.URLField(blank=True, help_text="Or paste a YouTube / Vimeo / direct .mp4 link")
    alt = models.CharField(max_length=160, blank=True)
    position = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["position", "id"]

    def clean(self):
        if not self.file and not self.video_url:
            raise ValidationError("Upload a file or paste a video link.")
        if self.file:
            name = self.file.name.lower()
            allowed = IMAGE_EXT if self.kind == self.IMAGE else VIDEO_EXT
            if not name.endswith(allowed):
                raise ValidationError(f"For a {self.kind}, use one of: {', '.join(allowed)}")
        if self.kind == self.IMAGE and self.video_url and not self.file:
            raise ValidationError("Images must be uploaded as a file.")

    @property
    def embed_url(self):
        u = self.video_url
        m = re.search(r"(?:youtube\.com/(?:watch\?v=|embed/|shorts/)|youtu\.be/)([\w-]{11})", u)
        if m:
            return f"https://www.youtube.com/embed/{m.group(1)}"
        m = re.search(r"vimeo\.com/(\d+)", u)
        return f"https://player.vimeo.com/video/{m.group(1)}" if m else ""

    @property
    def src(self):
        return self.file.url if self.file else self.video_url

    @property
    def thumb(self):
        if self.kind == self.IMAGE and self.file:
            return self.file.url
        m = re.search(r"(?:youtube\.com/(?:watch\?v=|embed/|shorts/)|youtu\.be/)([\w-]{11})", self.video_url)
        return f"https://img.youtube.com/vi/{m.group(1)}/mqdefault.jpg" if m else static("images/video-thumb.svg")

    def __str__(self):
        return f"{self.product_id}:{self.kind}"


# ------------------------------------------------------------------ discounts & coupons
class DiscountKind(models.TextChoices):
    PERCENT = "percent", "Percent (%)"
    FIXED = "fixed", "Fixed amount"


class Discount(models.Model):
    """Automatic price reduction. Leave products & categories empty to discount the WHOLE store."""
    name = models.CharField(max_length=120, help_text="Shown as the badge label, e.g. 'Eid Sale'")
    kind = models.CharField(max_length=10, choices=DiscountKind.choices, default=DiscountKind.PERCENT)
    value = models.DecimalField(max_digits=10, decimal_places=2)
    starts_at = models.DateTimeField(null=True, blank=True)
    ends_at = models.DateTimeField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    products = models.ManyToManyField(Product, blank=True, related_name="discounts")
    categories = models.ManyToManyField(Category, blank=True, related_name="discounts")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.name

    def clean(self):
        if self.kind == DiscountKind.PERCENT and not (0 < (self.value or 0) <= 100):
            raise ValidationError("Percent must be between 0 and 100.")
        if self.starts_at and self.ends_at and self.ends_at <= self.starts_at:
            raise ValidationError("End must be after start.")

    @property
    def is_live(self):
        now = timezone.now()
        return self.is_active and (not self.starts_at or self.starts_at <= now) and (not self.ends_at or self.ends_at >= now)


def get_active_discounts():
    data = cache.get("active_discounts")
    if data is None:
        now = timezone.now()
        qs = (Discount.objects.filter(is_active=True)
              .filter(Q(starts_at__isnull=True) | Q(starts_at__lte=now))
              .filter(Q(ends_at__isnull=True) | Q(ends_at__gte=now))
              .prefetch_related("products", "categories"))
        data = []
        for d in qs:
            prods = {p.pk for p in d.products.all()}
            cats = {c.pk for c in d.categories.all()}
            data.append({"name": d.name, "kind": d.kind, "value": d.value, "products": prods,
                         "categories": cats, "sitewide": not prods and not cats})
        cache.set("active_discounts", data, 60)
    return data


@receiver([post_save, post_delete], sender=Discount)
@receiver(m2m_changed, sender=Discount.products.through)
@receiver(m2m_changed, sender=Discount.categories.through)
def _clear_discount_cache(**kwargs):
    cache.delete("active_discounts")


class Coupon(models.Model):
    code = models.CharField(max_length=40, unique=True)
    kind = models.CharField(max_length=10, choices=DiscountKind.choices, default=DiscountKind.PERCENT)
    value = models.DecimalField(max_digits=10, decimal_places=2)
    min_order = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    max_uses = models.PositiveIntegerField(default=0, help_text="0 = unlimited")
    used_count = models.PositiveIntegerField(default=0, editable=False)
    valid_from = models.DateTimeField(null=True, blank=True)
    valid_to = models.DateTimeField(null=True, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["-id"]

    def save(self, *a, **k):
        self.code = self.code.strip().upper()
        super().save(*a, **k)

    def __str__(self):
        return self.code

    def clean(self):
        if self.kind == DiscountKind.PERCENT and not (0 < (self.value or 0) <= 100):
            raise ValidationError("Percent must be between 0 and 100.")

    def validate_for(self, subtotal):
        now = timezone.now()
        if not self.is_active:
            return False, "This coupon is not active."
        if self.valid_from and now < self.valid_from:
            return False, "This coupon is not valid yet."
        if self.valid_to and now > self.valid_to:
            return False, "This coupon has expired."
        if self.max_uses and self.used_count >= self.max_uses:
            return False, "This coupon has been fully redeemed."
        if subtotal < self.min_order:
            return False, f"Minimum order for this coupon is {q2(self.min_order)}."
        return True, ""

    def amount_for(self, subtotal):
        amt = subtotal * self.value / 100 if self.kind == DiscountKind.PERCENT else self.value
        return q2(min(amt, subtotal))


# ------------------------------------------------------------------ orders
class Order(models.Model):
    STATUSES = [("pending", "Pending"), ("confirmed", "Confirmed"), ("shipped", "Shipped"),
                ("delivered", "Delivered"), ("cancelled", "Cancelled")]
    number = models.CharField(max_length=24, unique=True, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="orders")
    name = models.CharField(max_length=150)
    email = models.EmailField()
    phone = models.CharField(max_length=20)
    address = models.TextField()
    city = models.CharField(max_length=100)
    postal_code = models.CharField(max_length=20, blank=True)
    notes = models.TextField(blank=True)
    payment_method = models.CharField(max_length=30, default="cod")
    status = models.CharField(max_length=12, choices=STATUSES, default="pending", db_index=True)
    subtotal = models.DecimalField(max_digits=12, decimal_places=2)
    discount_total = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    coupon_code = models.CharField(max_length=40, blank=True)
    shipping_total = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    total = models.DecimalField(max_digits=12, decimal_places=2)
    source = models.CharField(max_length=60, blank=True, db_index=True)
    medium = models.CharField(max_length=60, blank=True)
    campaign = models.CharField(max_length=120, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]

    def save(self, *a, **k):
        if not self.number:
            while True:
                n = f"{timezone.now():%y%m%d}-{random.randint(1000, 9999)}"
                if not Order.objects.filter(number=n).exists():
                    self.number = n
                    break
        super().save(*a, **k)

    def __str__(self):
        return f"#{self.number}"


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey(Product, null=True, on_delete=models.SET_NULL, related_name="order_items")
    name = models.CharField(max_length=200)
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)
    quantity = models.PositiveIntegerField()

    @property
    def line_total(self):
        return self.unit_price * self.quantity
