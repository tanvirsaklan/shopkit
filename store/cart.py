from decimal import Decimal

from django.conf import settings

from .models import Coupon, Product, q2


class Cart:
    KEY, COUPON = "cart", "coupon"

    def __init__(self, request):
        self.session = request.session
        self.data = self.session.get(self.KEY, {})

    def _save(self):
        self.session[self.KEY] = self.data
        self.session.modified = True

    def add(self, product_id, qty=1, override=False):
        pid = str(product_id)
        new = qty if override else self.data.get(pid, 0) + qty
        if new <= 0:
            self.data.pop(pid, None)
        else:
            self.data[pid] = new
        self._save()

    def remove(self, product_id):
        self.data.pop(str(product_id), None)
        self._save()

    def clear(self):
        self.session.pop(self.KEY, None)
        self.session.pop(self.COUPON, None)
        self.session.modified = True

    def count(self):
        return sum(self.data.values())

    def set_coupon(self, code):
        if code:
            self.session[self.COUPON] = code
        else:
            self.session.pop(self.COUPON, None)
        self.session.modified = True

    def summary(self):
        ids = [int(i) for i in self.data]
        products = {p.pk: p for p in Product.objects.filter(pk__in=ids, is_active=True).prefetch_related("media")}
        lines, subtotal, changed = [], Decimal("0"), False
        for pid_s, qty in list(self.data.items()):
            p = products.get(int(pid_s))
            if not p or p.stock == 0:
                self.data.pop(pid_s)
                changed = True
                continue
            if qty > p.stock:
                qty = self.data[pid_s] = p.stock
                changed = True
            unit = p.pricing["final"]
            lines.append({"product": p, "qty": qty, "unit": unit, "total": unit * qty})
            subtotal += unit * qty
        if changed:
            self._save()

        coupon, discount, coupon_msg = None, Decimal("0"), ""
        code = self.session.get(self.COUPON)
        if code and lines:
            c = Coupon.objects.filter(code__iexact=code).first()
            ok, coupon_msg = c.validate_for(subtotal) if c else (False, "Coupon not found.")
            if ok:
                coupon, discount = c, c.amount_for(subtotal)
            else:
                self.set_coupon(None)
        shop = settings.SHOP
        shipping = Decimal("0")
        if lines:
            shipping = Decimal(str(shop["shipping_flat"]))
            if shop["free_shipping_over"] and subtotal - discount >= Decimal(str(shop["free_shipping_over"])):
                shipping = Decimal("0")
        return {"lines": lines, "count": sum(l["qty"] for l in lines), "subtotal": q2(subtotal), "coupon": coupon,
                "coupon_message": coupon_msg, "discount": q2(discount), "shipping": q2(shipping),
                "total": q2(subtotal - discount + shipping)}
