from django import forms
from django.forms import ModelForm
from django.utils import timezone
from core.super.models import Product
from core.security.validators import validate_image_upload

class ProductForm(ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs) 
        self.fields['production_date'].initial = timezone.now()
        self.fields['expiration_date'].widget.attrs.update({'readonly': True})
        self.fields['state'].widget.attrs.update({'readonly': True})

    def clean_image(self):
        image = self.cleaned_data.get('image')
        if not image:
            raise forms.ValidationError("Debe subir una imagen del producto.")
        validate_image_upload(image)
        return image

    class Meta:
        model = Product
        fields = ['name', 'category', 'brand', 'description', 'price', 'stock', 'image', 'barcode', 'production_date', 'expiration_date', 'state']
        widgets = {
            'brand': forms.Select(attrs={'class': 'form-control'}),
            'category': forms.Select(attrs={'class': 'form-control'}),
            'stock': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Stock'}),
            'price': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Precio'}),
            'production_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}, format='%Y-%m-%d'),
            'expiration_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}, format='%Y-%m-%d'),
            
            # Configuración específica para Barcode EAN-13
            'barcode': forms.TextInput(attrs={
                'class': 'form-control only-numbers',
                'placeholder': 'Código de barras (13 dígitos)',
                'maxlength': '13', 
                'minlength': '13',
                'pattern': '[0-9]{13}',
                'autocomplete': 'off'
            }),
        }
