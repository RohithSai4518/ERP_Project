from decimal import Decimal
from django.db import models
from django.conf import settings
from apps.core.models import TimeStampedModel, SoftDeleteModel
from apps.organization.models import Company, TaxConfiguration

class ProductCategory(TimeStampedModel):
    """
    Hierarchical product categories (e.g. Electronics -> Computers -> Laptops).
    """
    code = models.CharField(max_length=32, unique=True, db_index=True)
    name = models.CharField(max_length=128)
    parent = models.ForeignKey('self', on_delete=models.SET_NULL, null=True, blank=True, related_name='subcategories')
    description = models.TextField(blank=True, default='')
    image = models.ImageField(upload_to='categories/', null=True, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Product Category"
        verbose_name_plural = "Product Categories"
        ordering = ['name']

    def __str__(self):
        if self.parent:
            return f"{self.parent.name} > {self.name}"
        return self.name

class Brand(TimeStampedModel):
    """
    Brand manufacturer definition.
    """
    code = models.CharField(max_length=32, unique=True, db_index=True)
    name = models.CharField(max_length=128)
    logo = models.ImageField(upload_to='brands/', null=True, blank=True)
    website = models.URLField(blank=True, default='')
    description = models.TextField(blank=True, default='')
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Brand"
        verbose_name_plural = "Brands"
        ordering = ['name']

    def __str__(self):
        return self.name

class UnitOfMeasure(TimeStampedModel):
    """
    Units of measurement (e.g. Pieces, Boxes, Kilograms, Liters, Meters).
    """
    def __init__(self, *args, **kwargs):
        if 'symbol' in kwargs:
            kwargs.pop('symbol')
        super().__init__(*args, **kwargs)

    code = models.CharField(max_length=16, unique=True, db_index=True)
    name = models.CharField(max_length=64)
    category = models.CharField(max_length=32, choices=(
        ('unit', 'Quantity / Count'),
        ('weight', 'Weight / Mass'),
        ('volume', 'Volume / Liquid'),
        ('length', 'Length / Dimension'),
        ('time', 'Time / Service')
    ), default='unit')
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Unit of Measure"
        verbose_name_plural = "Units of Measure"
        ordering = ['name']

    def __str__(self):
        return f"{self.name} ({self.code})"

class ProductStatus(models.TextChoices):
    DRAFT = 'draft', 'Draft'
    ACTIVE = 'active', 'Active'
    DISCONTINUED = 'discontinued', 'Discontinued'
    OUT_OF_STOCK = 'out_of_stock', 'Out of Stock'

class Product(TimeStampedModel, SoftDeleteModel):
    """
    Master product catalog item.
    """
    def __init__(self, *args, **kwargs):
        if not args:
            if 'standard_cost' in kwargs:
                kwargs['cost_price'] = kwargs.pop('standard_cost')
            if 'company' not in kwargs and 'company_id' not in kwargs:
                company = Company.objects.first()
                if not company:
                    company = Company.objects.create(name="Default Corp", code="DEF")
                kwargs['company'] = company
            if 'uom' not in kwargs and 'uom_id' not in kwargs:
                uom = UnitOfMeasure.objects.first()
                if not uom:
                    uom = UnitOfMeasure.objects.create(code="EA", name="Each", symbol="ea")
                kwargs['uom'] = uom
            if 'category' not in kwargs and 'category_id' not in kwargs:
                cat = ProductCategory.objects.first()
                if not cat:
                    cat = ProductCategory.objects.create(code="GEN", name="General")
                kwargs['category'] = cat
        super().__init__(*args, **kwargs)

    company = models.ForeignKey(Company, on_delete=models.PROTECT, related_name='products')
    sku = models.CharField(max_length=64, unique=True, db_index=True, help_text="Stock Keeping Unit (e.g. PRD-00042)")
    barcode = models.CharField(max_length=64, unique=True, blank=True, null=True, db_index=True, help_text="UPC / EAN / QR code string")
    name = models.CharField(max_length=255, db_index=True)
    category = models.ForeignKey(ProductCategory, on_delete=models.PROTECT, related_name='products')
    brand = models.ForeignKey(Brand, on_delete=models.SET_NULL, null=True, blank=True, related_name='products')
    uom = models.ForeignKey(UnitOfMeasure, on_delete=models.PROTECT, related_name='products')
    
    # Financials & Pricing
    cost_price = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'), help_text="Standard purchasing cost")
    selling_price = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'), help_text="Standard retail selling price")
    min_selling_price = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'), help_text="Minimum allowed sales discount floor")
    tax = models.ForeignKey(TaxConfiguration, on_delete=models.SET_NULL, null=True, blank=True, related_name='products')
    
    # Physical specifications
    weight_kg = models.DecimalField(max_digits=8, decimal_places=3, default=Decimal('0.000'))
    dimensions_cm = models.CharField(max_length=64, blank=True, default='', help_text="L x W x H in cm")
    
    is_stockable = models.BooleanField(default=True, help_text="Physical tracked inventory item vs Service/Digital product")
    has_variants = models.BooleanField(default=False)
    status = models.CharField(max_length=16, choices=ProductStatus.choices, default=ProductStatus.ACTIVE, db_index=True)
    
    primary_image = models.ImageField(upload_to='products/%Y/%m/', null=True, blank=True)
    description = models.TextField(blank=True, default='')

    class Meta:
        verbose_name = "Product"
        verbose_name_plural = "Products"
        ordering = ['name']

    def __str__(self):
        return f"{self.name} [{self.sku}]"

    @property
    def margin_percent(self) -> Decimal:
        if self.selling_price > Decimal('0.00'):
            margin = ((self.selling_price - self.cost_price) / self.selling_price) * Decimal('100.0')
            return margin.quantize(Decimal('0.1'))
        return Decimal('0.0')

class ProductAttribute(TimeStampedModel):
    """
    Attribute keys (e.g. Color, Storage, Size, RAM).
    """
    name = models.CharField(max_length=64, unique=True)

    class Meta:
        verbose_name = "Product Attribute"
        verbose_name_plural = "Product Attributes"

    def __str__(self):
        return self.name

class ProductAttributeValue(TimeStampedModel):
    """
    Attribute values (e.g. Red, 256GB, XL).
    """
    attribute = models.ForeignKey(ProductAttribute, on_delete=models.CASCADE, related_name='values')
    value = models.CharField(max_length=64)

    class Meta:
        verbose_name = "Attribute Value"
        verbose_name_plural = "Attribute Values"
        unique_together = ('attribute', 'value')

    def __str__(self):
        return f"{self.attribute.name}: {self.value}"

class ProductVariant(TimeStampedModel):
    """
    Specific variant of a product matrix (e.g. PRD-00042-BLK-16GB).
    """
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='variants')
    variant_sku = models.CharField(max_length=64, unique=True, db_index=True)
    barcode = models.CharField(max_length=64, blank=True, null=True, unique=True, db_index=True)
    name = models.CharField(max_length=255)
    attribute_values = models.ManyToManyField(ProductAttributeValue, related_name='variants')
    
    cost_price = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    selling_price = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Product Variant"
        verbose_name_plural = "Product Variants"
        ordering = ['variant_sku']

    def __str__(self):
        return f"{self.name} ({self.variant_sku})"

class PriceTier(TimeStampedModel):
    """
    Quantity-based price tiers (e.g. Buy 10+ units for 10% discount).
    """
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='price_tiers')
    tier_name = models.CharField(max_length=64, help_text="e.g. Wholesale Tier 1, Bulk 50+")
    min_quantity = models.PositiveIntegerField(default=1)
    unit_price = models.DecimalField(max_digits=12, decimal_places=2)
    discount_percent = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('0.00'))

    class Meta:
        verbose_name = "Price Tier"
        verbose_name_plural = "Price Tiers"
        ordering = ['min_quantity']

    def __str__(self):
        return f"{self.product.sku} - {self.tier_name}: ${self.unit_price:,.2f} (Qty >= {self.min_quantity})"

class ProductSpecification(TimeStampedModel):
    """
    Technical specification key-value pairs (e.g. Processor: Intel i7, Resolution: 4K UHD).
    """
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='specifications')
    spec_group = models.CharField(max_length=64, default='General')
    spec_name = models.CharField(max_length=128)
    spec_value = models.CharField(max_length=255)

    class Meta:
        verbose_name = "Product Specification"
        verbose_name_plural = "Product Specifications"
        ordering = ['spec_group', 'spec_name']

    def __str__(self):
        return f"{self.spec_name}: {self.spec_value}"

class ProductImage(TimeStampedModel):
    """
    Additional media gallery images for products.
    """
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='gallery_images')
    image = models.ImageField(upload_to='products/gallery/%Y/%m/')
    caption = models.CharField(max_length=128, blank=True, default='')
    is_primary = models.BooleanField(default=False)

    class Meta:
        verbose_name = "Product Image"
        verbose_name_plural = "Product Images"

    def __str__(self):
        return f"Image for {self.product.name}"
