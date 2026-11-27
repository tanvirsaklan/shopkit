from django import forms
from django.forms import inlineformset_factory

from store.models import Banner, Category, Coupon, Discount, Product, ProductMedia

DT_FORMATS = ["%Y-%m-%dT%H:%M", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M"]


class Styled:
    """Adds CSS classes + datetime-local inputs to every field."""

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        for f in self.fields.values():
            w = f.widget
            if isinstance(w, forms.CheckboxInput):
                w.attrs["class"] = "check"
            elif isinstance(w, (forms.ClearableFileInput, forms.FileInput)):
                w.attrs["class"] = "file"
            elif isinstance(w, forms.SelectMultiple):
                w.attrs.update({"class": "input", "size": 8})
            else:
                w.attrs.setdefault("class", "input")
            if isinstance(f, forms.DateTimeField):
                f.widget = forms.DateTimeInput(attrs={"type": "datetime-local", "class": "input"}, format="%Y-%m-%dT%H:%M")
                f.input_formats = DT_FORMATS


class CategoryForm(Styled, forms.ModelForm):
    class Meta:
        model = Category
        fields = ["name", "parent", "image", "position", "is_active"]


class BannerForm(Styled, forms.ModelForm):
    class Meta:
        model = Banner
        fields = ["title", "subtitle", "image", "button_text", "link", "position", "is_active"]


class DiscountForm(Styled, forms.ModelForm):
    class Meta:
        model = Discount
        fields = ["name", "kind", "value", "starts_at", "ends_at", "is_active", "categories", "products"]
        help_texts = {"categories": "Hold Ctrl/Cmd to pick several. Leave BOTH lists empty to discount the whole store.",
                      "products": ""}


class CouponForm(Styled, forms.ModelForm):
    class Meta:
        model = Coupon
        fields = ["code", "kind", "value", "min_order", "max_uses", "valid_from", "valid_to", "is_active"]


class ProductForm(Styled, forms.ModelForm):
    class Meta:
        model = Product
        fields = ["name", "category", "sku", "price", "stock", "short_description", "description", "is_active", "is_featured"]
        widgets = {"description": forms.Textarea(attrs={"hidden": True, "class": "input"})}

    def clean_price(self):
        p = self.cleaned_data["price"]
        if p < 0:
            raise forms.ValidationError("Price cannot be negative.")
        return p


class MediaForm(Styled, forms.ModelForm):
    class Meta:
        model = ProductMedia
        fields = ["kind", "file", "video_url", "alt", "position"]


MediaFormSet = inlineformset_factory(Product, ProductMedia, form=MediaForm, extra=2, can_delete=True)
