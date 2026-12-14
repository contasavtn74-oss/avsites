"""Formulários do painel administrativo."""
from django import forms
from django.contrib.auth.forms import AuthenticationForm

from catalog.models import Brand, Category, Perfume
from core.models import Banner, SiteConfig

ALLOWED_IMAGE_TYPES = {"image/jpeg", "image/png", "image/webp"}
MAX_IMAGE_MB = 12


class StyledMixin:
    """Aplica as classes CSS do painel em todos os campos."""

    def _style(self):
        for field in self.fields.values():
            widget = field.widget
            if isinstance(widget, forms.CheckboxInput):
                widget.attrs.setdefault("class", "switch-input")
            elif isinstance(widget, forms.CheckboxSelectMultiple):
                widget.attrs.setdefault("class", "chips")
            else:
                widget.attrs.setdefault("class", "input")


class LoginForm(StyledMixin, AuthenticationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._style()
        self.fields["username"].widget.attrs.update({"placeholder": "Usuário", "autocomplete": "username"})
        self.fields["password"].widget.attrs.update({"placeholder": "Senha", "autocomplete": "current-password"})


class MultipleFileInput(forms.ClearableFileInput):
    allow_multiple_selected = True


class MultipleImageField(forms.FileField):
    """Campo que aceita várias fotos de uma vez."""

    def __init__(self, *args, **kwargs):
        kwargs.setdefault("widget", MultipleFileInput(attrs={"accept": "image/*", "multiple": True}))
        kwargs.setdefault("required", False)
        super().__init__(*args, **kwargs)

    def clean(self, data, initial=None):
        files = data if isinstance(data, (list, tuple)) else ([data] if data else [])
        cleaned = []
        for f in files:
            f = super().clean(f, initial)
            if f.size > MAX_IMAGE_MB * 1024 * 1024:
                raise forms.ValidationError(f"A foto “{f.name}” passa de {MAX_IMAGE_MB} MB.")
            content_type = getattr(f, "content_type", "")
            if content_type and content_type not in ALLOWED_IMAGE_TYPES:
                raise forms.ValidationError(f"“{f.name}” não é uma imagem válida (use JPG, PNG ou WebP).")
            forms.ImageField().clean(f)  # valida de verdade com o Pillow
            cleaned.append(f)
        return cleaned


class PerfumeForm(StyledMixin, forms.ModelForm):
    new_images = MultipleImageField(label="Adicionar fotos",
                                    help_text="Você pode escolher várias fotos de uma vez.")

    class Meta:
        model = Perfume
        fields = [
            "name", "brand", "categories", "volume_ml", "price", "promo_price",
            "description", "notes_top", "notes_heart", "notes_base",
            "in_stock", "is_new", "is_bestseller", "is_active",
        ]
        widgets = {
            "categories": forms.CheckboxSelectMultiple,
            "description": forms.Textarea(attrs={"rows": 5}),
            "price": forms.NumberInput(attrs={"step": "0.01", "inputmode": "decimal", "min": "0"}),
            "promo_price": forms.NumberInput(attrs={"step": "0.01", "inputmode": "decimal", "min": "0"}),
            "volume_ml": forms.NumberInput(attrs={"inputmode": "numeric", "min": "1"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._style()
        self.fields["brand"].empty_label = "Selecione a marca"
        self.fields["name"].widget.attrs["placeholder"] = "Ex.: Sauvage"
        self.fields["notes_top"].widget.attrs["placeholder"] = "Ex.: Bergamota, Pimenta"
        self.fields["notes_heart"].widget.attrs["placeholder"] = "Ex.: Lavanda, Gerânio"
        self.fields["notes_base"].widget.attrs["placeholder"] = "Ex.: Âmbar, Baunilha"

    def clean(self):
        data = super().clean()
        price, promo = data.get("price"), data.get("promo_price")
        if price is not None and promo is not None and promo >= price:
            self.add_error("promo_price", "O preço promocional deve ser menor que o preço normal.")
        return data


class CategoryForm(StyledMixin, forms.ModelForm):
    class Meta:
        model = Category
        fields = ["name", "order"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._style()


class BrandForm(StyledMixin, forms.ModelForm):
    class Meta:
        model = Brand
        fields = ["name"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._style()


class BannerForm(StyledMixin, forms.ModelForm):
    class Meta:
        model = Banner
        fields = ["image", "image_mobile", "title", "subtitle", "button_text", "button_link", "order", "is_active"]
        widgets = {
            "image": forms.ClearableFileInput(attrs={"accept": "image/*"}),
            "image_mobile": forms.ClearableFileInput(attrs={"accept": "image/*"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._style()


class SiteConfigForm(StyledMixin, forms.ModelForm):
    class Meta:
        model = SiteConfig
        fields = ["whatsapp", "whatsapp_display", "instagram", "address", "opening_hours",
                  "about_text", "facade_image"]
        widgets = {
            "opening_hours": forms.Textarea(attrs={"rows": 4}),
            "about_text": forms.Textarea(attrs={"rows": 8}),
            "facade_image": forms.ClearableFileInput(attrs={"accept": "image/*"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._style()

    def clean_whatsapp(self):
        digits = "".join(ch for ch in self.cleaned_data["whatsapp"] if ch.isdigit())
        if len(digits) < 12:
            raise forms.ValidationError("Use o formato com DDI e DDD. Ex.: 5582993636474")
        return digits
