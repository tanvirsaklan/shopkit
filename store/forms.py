from django import forms
from django.conf import settings

from accounts.models import normalize_phone, phone_validator

from .models import Order


class CheckoutForm(forms.ModelForm):
    class Meta:
        model = Order
        fields = ["name", "email", "phone", "address", "city", "postal_code", "notes", "payment_method"]
        widgets = {"address": forms.Textarea(attrs={"rows": 3}), "notes": forms.Textarea(attrs={"rows": 2})}

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        labels = {"cod": "Cash on delivery"}
        methods = settings.SHOP["payment_methods"] or ["cod"]
        self.fields["payment_method"] = forms.ChoiceField(choices=[(m, labels.get(m, m.title())) for m in methods], widget=forms.RadioSelect, initial=methods[0])
        for n, f in self.fields.items():
            if n != "payment_method":
                f.widget.attrs["class"] = "input"
        self.fields["notes"].required = False
        self.fields["postal_code"].required = False

    def clean_phone(self):
        p = normalize_phone(self.cleaned_data["phone"])
        phone_validator(p)
        return p
