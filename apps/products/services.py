import random
from decimal import Decimal
from django.db import transaction
from apps.core.services import NumberingSequenceService
from apps.organization.services import OrganizationService
from .models import Product, ProductVariant, ProductCategory, UnitOfMeasure, Brand, PriceTier, ProductAttributeValue

class ProductService:
    """
    Business logic for product catalog, variant matrix generation, barcode assignments, and pricing calculations.
    """

    @classmethod
    def generate_random_barcode(cls, prefix: str = '890') -> str:
        """Generates a valid 12-digit UPC/EAN formatted barcode string with check digit."""
        digits = [int(d) for d in prefix] + [random.randint(0, 9) for _ in range(8)]
        # Calculate standard Luhn check digit
        odd_sum = sum(digits[i] for i in range(0, len(digits), 2))
        even_sum = sum(digits[i] for i in range(1, len(digits), 2))
        total = (odd_sum * 3) + even_sum
        check_digit = (10 - (total % 10)) % 10
        digits.append(check_digit)
        return "".join(str(d) for d in digits)

    @classmethod
    @transaction.atomic
    def create_product(cls, data: dict) -> Product:
        """
        Creates a new product, automatically assigning unique SKU and Barcode if omitted.
        """
        if not data.get('sku'):
            data['sku'] = NumberingSequenceService.generate_next_code('product', custom_prefix='PRD-')

        if not data.get('barcode'):
            data['barcode'] = cls.generate_random_barcode()

        if not data.get('company'):
            data['company'] = OrganizationService.get_default_company()

        product = Product.objects.create(**data)
        return product

    @classmethod
    def get_applicable_unit_price(cls, product: Product, quantity: int = 1, customer_category=None) -> Decimal:
        """
        Computes the effective unit price considering quantity tier discounts and customer category percentage discounts.
        """
        base_price = product.selling_price

        # Check for matching quantity tier
        tier = PriceTier.objects.filter(
            product=product,
            min_quantity__lte=quantity
        ).order_by('-min_quantity').first()

        if tier:
            base_price = tier.unit_price

        # Apply customer category discount if applicable
        if customer_category and customer_category.default_discount_percent > Decimal('0.00'):
            discount = base_price * (customer_category.default_discount_percent / Decimal('100.0'))
            effective_price = base_price - discount
            # Ensure price does not fall below floor
            effective_price = max(effective_price, product.min_selling_price or product.cost_price)
            return effective_price.quantize(Decimal('0.01'))

        return base_price.quantize(Decimal('0.01'))

    @classmethod
    @transaction.atomic
    def create_variant(cls, product: Product, name: str, attribute_values: list[ProductAttributeValue], cost_price: Decimal = None, selling_price: Decimal = None) -> ProductVariant:
        """
        Creates a single variant SKU and attaches attribute values.
        """
        attr_slugs = "-".join(v.value.replace(' ', '').upper() for v in attribute_values)
        variant_sku = f"{product.sku}-{attr_slugs}"

        variant = ProductVariant.objects.create(
            product=product,
            variant_sku=variant_sku,
            barcode=cls.generate_random_barcode(),
            name=name,
            cost_price=cost_price or product.cost_price,
            selling_price=selling_price or product.selling_price
        )
        variant.attribute_values.set(attribute_values)
        return variant
