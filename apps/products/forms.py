from django import forms
from .models import Product, ProductCategory, Brand, UnitOfMeasure, ProductVariant, PriceTier, ProductSpecification

class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = (
            'sku', 'barcode', 'name', 'category', 'brand', 'uom',
            'cost_price', 'selling_price', 'min_selling_price', 'tax',
            'weight_kg', 'dimensions_cm', 'is_stockable', 'status', 'description', 'primary_image'
        )
        widgets = {
            'sku': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Auto-generated if left blank'}),
            'barcode': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Auto-generated if left blank'}),
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'category': forms.Select(attrs={'class': 'form-select'}),
            'brand': forms.Select(attrs={'class': 'form-select'}),
            'uom': forms.Select(attrs={'class': 'form-select'}),
            'cost_price': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'selling_price': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'min_selling_price': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'tax': forms.Select(attrs={'class': 'form-select'}),
            'weight_kg': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.001'}),
            'dimensions_cm': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. 30 x 20 x 10'}),
            'is_stockable': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'status': forms.Select(attrs={'class': 'form-select'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'primary_image': forms.FileInput(attrs={'class': 'form-control'}),
        }

class ProductCategoryForm(forms.ModelForm):
    class Meta:
        model = ProductCategory
        fields = ('code', 'name', 'parent', 'description', 'image', 'is_active')
        widgets = {
            'code': forms.TextInput(attrs={'class': 'form-control'}),
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'parent': forms.Select(attrs={'class': 'form-select'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'image': forms.FileInput(attrs={'class': 'form-control'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }

class BrandForm(forms.ModelForm):
    class Meta:
        model = Brand
        fields = ('code', 'name', 'website', 'description', 'logo', 'is_active')
        widgets = {
            'code': forms.TextInput(attrs={'class': 'form-control'}),
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'website': forms.URLInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'logo': forms.FileInput(attrs={'class': 'form-control'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }

class PriceTierForm(forms.ModelForm):
    class Meta:
        model = PriceTier
        fields = ('tier_name', 'min_quantity', 'unit_price', 'discount_percent')
        widgets = {
            'tier_name': forms.TextInput(attrs={'class': 'form-control'}),
            'min_quantity': forms.NumberInput(attrs={'class': 'form-control'}),
            'unit_price': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'discount_percent': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.1'}),
        }

class ProductSpecificationForm(forms.ModelForm):
    class Meta:
        model = ProductSpecification
        fields = ('spec_group', 'spec_name', 'spec_value')
        widgets = {
            'spec_group': forms.TextInput(attrs={'class': 'form-control'}),
            'spec_name': forms.TextInput(attrs={'class': 'form-control'}),
            'spec_value': forms.TextInput(attrs={'class': 'form-control'}),
        }
