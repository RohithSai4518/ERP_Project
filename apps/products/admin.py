from django.contrib import admin
from .models import (
    ProductCategory, Brand, UnitOfMeasure, Product, ProductAttribute,
    ProductAttributeValue, ProductVariant, PriceTier, ProductSpecification, ProductImage
)

class ProductVariantInline(admin.TabularInline):
    model = ProductVariant
    extra = 0

class PriceTierInline(admin.TabularInline):
    model = PriceTier
    extra = 0

class ProductSpecificationInline(admin.TabularInline):
    model = ProductSpecification
    extra = 0

class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 0

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('sku', 'name', 'category', 'brand', 'cost_price', 'selling_price', 'uom', 'status')
    list_filter = ('category', 'brand', 'status', 'is_stockable')
    search_fields = ('sku', 'barcode', 'name', 'description')
    inlines = [ProductVariantInline, PriceTierInline, ProductSpecificationInline, ProductImageInline]

@admin.register(ProductCategory)
class ProductCategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'parent', 'is_active')
    search_fields = ('name', 'code')

@admin.register(Brand)
class BrandAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'website', 'is_active')

@admin.register(UnitOfMeasure)
class UnitOfMeasureAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'category', 'is_active')

@admin.register(ProductVariant)
class ProductVariantAdmin(admin.ModelAdmin):
    list_display = ('variant_sku', 'name', 'product', 'cost_price', 'selling_price', 'is_active')
    search_fields = ('variant_sku', 'barcode', 'name')
