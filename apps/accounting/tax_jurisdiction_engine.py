"""
Nexus ERP - Multi-Entity Tax Jurisdiction Engine
Handles B2B and B2C tax determination for US sales tax (nexus-based),
EU VAT reverse-charge, Australian GST, and Indian GST CGST/SGST/IGST rules.
Zero external dependency — pure Python with data-driven jurisdiction tables.
"""

from decimal import Decimal, ROUND_HALF_UP
from dataclasses import dataclass, field
from typing import Optional, List
from enum import Enum

ZERO = Decimal('0.00')
TWO = Decimal('0.01')


class TaxJurisdictionType(str, Enum):
    US_SALES_TAX = 'US_SALES_TAX'
    EU_VAT = 'EU_VAT'
    AU_GST = 'AU_GST'
    IN_GST = 'IN_GST'
    UK_VAT = 'UK_VAT'
    EXEMPT = 'EXEMPT'


class TaxableEntityType(str, Enum):
    B2C_CONSUMER = 'B2C_CONSUMER'
    B2B_REGISTERED = 'B2B_REGISTERED'
    B2B_UNREGISTERED = 'B2B_UNREGISTERED'
    GOVERNMENT = 'GOVERNMENT'
    NON_PROFIT = 'NON_PROFIT'
    EXPORT = 'EXPORT'


@dataclass
class TaxJurisdiction:
    """Defines a single tax jurisdiction with rates and rules."""
    jurisdiction_code: str
    jurisdiction_name: str
    jurisdiction_type: TaxJurisdictionType
    standard_rate: Decimal
    reduced_rate: Optional[Decimal] = None
    zero_rate: Decimal = ZERO
    registration_threshold_annual: Decimal = ZERO  # Economic nexus threshold
    is_origin_based: bool = False  # True = origin state taxes, False = destination


@dataclass
class TaxLine:
    """A single tax component within a tax calculation."""
    tax_component: str       # e.g. "State Sales Tax", "CGST", "VAT"
    jurisdiction_code: str
    taxable_amount: Decimal
    tax_rate: Decimal
    tax_amount: Decimal
    is_compound: bool = False


@dataclass
class TaxCalculationResult:
    """Full tax computation result for a sales transaction line."""
    sku: str
    line_amount: Decimal
    jurisdiction_type: TaxJurisdictionType
    entity_type: TaxableEntityType
    tax_lines: List[TaxLine] = field(default_factory=list)
    total_tax_amount: Decimal = ZERO
    total_with_tax: Decimal = ZERO
    is_exempt: bool = False
    exemption_reason: str = ''
    tax_invoice_note: str = ''


# ─── US SALES TAX NEXUS TABLE ────────────────────────────────────────────────

US_STATE_TAX_JURISDICTIONS = {
    'CA': TaxJurisdiction('CA', 'California',    TaxJurisdictionType.US_SALES_TAX, Decimal('0.0725'), economic_nexus_threshold=500000),
    'NY': TaxJurisdiction('NY', 'New York',      TaxJurisdictionType.US_SALES_TAX, Decimal('0.0400'), economic_nexus_threshold=500000),
    'TX': TaxJurisdiction('TX', 'Texas',         TaxJurisdictionType.US_SALES_TAX, Decimal('0.0625'), economic_nexus_threshold=500000),
    'WA': TaxJurisdiction('WA', 'Washington',    TaxJurisdictionType.US_SALES_TAX, Decimal('0.0650'), economic_nexus_threshold=100000),
    'FL': TaxJurisdiction('FL', 'Florida',       TaxJurisdictionType.US_SALES_TAX, Decimal('0.0600'), economic_nexus_threshold=100000),
    'IL': TaxJurisdiction('IL', 'Illinois',      TaxJurisdictionType.US_SALES_TAX, Decimal('0.0625'), economic_nexus_threshold=100000),
    'MA': TaxJurisdiction('MA', 'Massachusetts', TaxJurisdictionType.US_SALES_TAX, Decimal('0.0625'), economic_nexus_threshold=100000),
    'WY': TaxJurisdiction('WY', 'Wyoming',       TaxJurisdictionType.US_SALES_TAX, Decimal('0.0400'), economic_nexus_threshold=100000),
    'OR': TaxJurisdiction('OR', 'Oregon',        TaxJurisdictionType.US_SALES_TAX, ZERO,              economic_nexus_threshold=0),  # No sales tax
    'MT': TaxJurisdiction('MT', 'Montana',       TaxJurisdictionType.US_SALES_TAX, ZERO,              economic_nexus_threshold=0),  # No sales tax
}

# Local county/city surcharges added on top of state rates (simplified)
US_LOCAL_SURCHARGES = {
    'CA_LA':  Decimal('0.0250'),  # Los Angeles county
    'CA_SF':  Decimal('0.0125'),  # San Francisco city
    'NY_NYC': Decimal('0.04500'), # New York City
    'TX_HOU': Decimal('0.0200'),  # Houston city
    'WA_SEA': Decimal('0.0375'),  # Seattle city
    'IL_CHI': Decimal('0.0400'),  # Chicago city
}

# EU VAT rates by member state (ISO country code -> standard rate)
EU_VAT_RATES = {
    'DE': Decimal('0.19'),  # Germany
    'FR': Decimal('0.20'),  # France
    'IT': Decimal('0.22'),  # Italy
    'ES': Decimal('0.21'),  # Spain
    'NL': Decimal('0.21'),  # Netherlands
    'BE': Decimal('0.21'),  # Belgium
    'SE': Decimal('0.25'),  # Sweden
    'DK': Decimal('0.25'),  # Denmark
    'PL': Decimal('0.23'),  # Poland
    'PT': Decimal('0.23'),  # Portugal
    'AT': Decimal('0.20'),  # Austria
    'IE': Decimal('0.23'),  # Ireland
    'FI': Decimal('0.24'),  # Finland
    'RO': Decimal('0.19'),  # Romania
    'HU': Decimal('0.27'),  # Hungary — highest in EU
}


def _get_economic_nexus_threshold(jurisdiction: TaxJurisdiction) -> Decimal:
    """Helper to safely retrieve economic nexus threshold."""
    return getattr(jurisdiction, 'economic_nexus_threshold', Decimal('100000'))


class USSalesTaxEngine:
    """
    US Sales Tax computation engine using economic nexus / Wayfair v. South Dakota rules.
    Computes state + local rates for B2C transactions and handles B2B exemption certificates.
    """

    @staticmethod
    def compute_tax(
        sku: str,
        line_amount: Decimal,
        destination_state: str,
        destination_locality: Optional[str] = None,
        entity_type: TaxableEntityType = TaxableEntityType.B2C_CONSUMER,
        resale_certificate_number: Optional[str] = None
    ) -> TaxCalculationResult:
        """
        Compute US sales tax on a line item for a specific destination state.
        B2B with resale certificates and government entities are exempt.
        """
        result = TaxCalculationResult(
            sku=sku,
            line_amount=line_amount,
            jurisdiction_type=TaxJurisdictionType.US_SALES_TAX,
            entity_type=entity_type
        )

        # B2B resale certificate exemption
        if resale_certificate_number or entity_type in (
            TaxableEntityType.GOVERNMENT, TaxableEntityType.NON_PROFIT
        ):
            result.is_exempt = True
            result.exemption_reason = (
                f'Resale Certificate #{resale_certificate_number}' if resale_certificate_number
                else f'{entity_type.value} entity exemption'
            )
            result.tax_invoice_note = 'Tax-exempt sale. Customer-provided exemption certificate on file.'
            result.total_tax_amount = ZERO
            result.total_with_tax = line_amount
            return result

        # Export = zero-rated
        if entity_type == TaxableEntityType.EXPORT:
            result.is_exempt = True
            result.exemption_reason = 'Interstate export — destination outside US'
            result.total_tax_amount = ZERO
            result.total_with_tax = line_amount
            return result

        state_juris = US_STATE_TAX_JURISDICTIONS.get(destination_state.upper())
        if not state_juris or state_juris.standard_rate == ZERO:
            result.is_exempt = True
            result.exemption_reason = f'No sales tax in {destination_state}'
            result.total_tax_amount = ZERO
            result.total_with_tax = line_amount
            return result

        # State tax
        state_tax_amount = (line_amount * state_juris.standard_rate).quantize(TWO, ROUND_HALF_UP)
        result.tax_lines.append(TaxLine(
            tax_component='State Sales Tax',
            jurisdiction_code=destination_state.upper(),
            taxable_amount=line_amount,
            tax_rate=state_juris.standard_rate,
            tax_amount=state_tax_amount
        ))

        # Local surcharge (if applicable)
        locality_key = f'{destination_state.upper()}_{destination_locality.upper()}' if destination_locality else None
        local_rate = US_LOCAL_SURCHARGES.get(locality_key, ZERO)
        if local_rate > ZERO:
            local_tax_amount = (line_amount * local_rate).quantize(TWO, ROUND_HALF_UP)
            result.tax_lines.append(TaxLine(
                tax_component='Local / Municipality Tax',
                jurisdiction_code=locality_key or '',
                taxable_amount=line_amount,
                tax_rate=local_rate,
                tax_amount=local_tax_amount
            ))

        result.total_tax_amount = sum(t.tax_amount for t in result.tax_lines).quantize(TWO, ROUND_HALF_UP)
        result.total_with_tax = (line_amount + result.total_tax_amount).quantize(TWO, ROUND_HALF_UP)
        return result


class EUVATEngine:
    """
    EU VAT computation engine implementing:
    - B2C: Charge VAT at destination member state rate (EU OSS rules).
    - B2B with VAT ID: Reverse Charge Mechanism — zero-rate, buyer self-accounts.
    - Export outside EU: Zero-rated with proof of export required.
    """

    @staticmethod
    def compute_vat(
        sku: str,
        line_amount: Decimal,
        seller_country_code: str,
        buyer_country_code: str,
        entity_type: TaxableEntityType = TaxableEntityType.B2C_CONSUMER,
        buyer_vat_number: Optional[str] = None
    ) -> TaxCalculationResult:
        """
        Determine applicable EU VAT treatment and compute tax on a line item.
        """
        result = TaxCalculationResult(
            sku=sku,
            line_amount=line_amount,
            jurisdiction_type=TaxJurisdictionType.EU_VAT,
            entity_type=entity_type
        )

        # B2B with valid VAT ID = Reverse Charge (RC)
        if buyer_vat_number and entity_type == TaxableEntityType.B2B_REGISTERED:
            result.is_exempt = True
            result.exemption_reason = 'EU B2B Reverse Charge Mechanism'
            result.tax_invoice_note = (
                f'VAT Reverse Charge applies. Buyer VAT: {buyer_vat_number}. '
                f'Buyer self-accounts for VAT under EU Directive 2006/112/EC Article 196.'
            )
            result.total_tax_amount = ZERO
            result.total_with_tax = line_amount
            return result

        # Export outside EU = zero-rated
        if buyer_country_code not in EU_VAT_RATES:
            result.is_exempt = True
            result.exemption_reason = f'Export to non-EU country {buyer_country_code}'
            result.tax_invoice_note = 'Zero-rated export. Proof of export required.'
            result.total_tax_amount = ZERO
            result.total_with_tax = line_amount
            return result

        # B2C: charge destination country VAT rate (EU One-Stop-Shop / OSS)
        vat_rate = EU_VAT_RATES.get(buyer_country_code, EU_VAT_RATES.get(seller_country_code, Decimal('0.20')))
        vat_amount = (line_amount * vat_rate).quantize(TWO, ROUND_HALF_UP)
        result.tax_lines.append(TaxLine(
            tax_component='EU VAT',
            jurisdiction_code=buyer_country_code,
            taxable_amount=line_amount,
            tax_rate=vat_rate,
            tax_amount=vat_amount
        ))

        result.total_tax_amount = vat_amount
        result.total_with_tax = (line_amount + vat_amount).quantize(TWO, ROUND_HALF_UP)
        result.tax_invoice_note = f'EU VAT at {vat_rate * 100:.0f}% ({buyer_country_code}) applied under EU OSS scheme.'
        return result


class IndiaGSTEngine:
    """
    India GST computation engine implementing the dual levy structure:
    - Intra-state sales: CGST (Central GST) + SGST (State GST) — each at half the GST rate.
    - Inter-state sales: IGST (Integrated GST) — at full GST rate.
    - Export: Zero-rated with LUT (Letter of Undertaking) or with IGST refund.

    Standard GST slabs: 0%, 5%, 12%, 18%, 28%.
    """

    GST_RATES = {
        'ESSENTIAL': Decimal('0.00'),     # Essential food items, exports
        'REDUCED_5': Decimal('0.05'),     # Essential goods, packaged food
        'STANDARD_12': Decimal('0.12'),   # Computers, processed food
        'STANDARD_18': Decimal('0.18'),   # IT services, software, electronics
        'LUXURY_28': Decimal('0.28'),     # Luxury goods, automobiles, tobacco
    }

    @staticmethod
    def compute_gst(
        sku: str,
        line_amount: Decimal,
        seller_state_code: str,
        buyer_state_code: str,
        gst_rate_slab: str = 'STANDARD_18',
        entity_type: TaxableEntityType = TaxableEntityType.B2C_CONSUMER,
        buyer_gstin: Optional[str] = None,
        is_export: bool = False
    ) -> TaxCalculationResult:
        """
        Compute India GST (CGST+SGST or IGST) on a single line item.
        """
        result = TaxCalculationResult(
            sku=sku,
            line_amount=line_amount,
            jurisdiction_type=TaxJurisdictionType.IN_GST,
            entity_type=entity_type
        )

        if is_export:
            result.is_exempt = True
            result.exemption_reason = 'Zero-rated export under IGST Act Section 16'
            result.tax_invoice_note = 'GST @ 0% — Export with LUT (Letter of Undertaking). GSTIN: ' + (buyer_gstin or 'N/A')
            result.total_tax_amount = ZERO
            result.total_with_tax = line_amount
            return result

        gst_rate = IndiaGSTEngine.GST_RATES.get(gst_rate_slab, Decimal('0.18'))
        is_intra_state = seller_state_code.upper() == buyer_state_code.upper()

        if is_intra_state:
            # Split equally into CGST + SGST
            half_rate = (gst_rate / Decimal('2')).quantize(Decimal('0.0001'), ROUND_HALF_UP)
            cgst_amount = (line_amount * half_rate).quantize(TWO, ROUND_HALF_UP)
            sgst_amount = (line_amount * half_rate).quantize(TWO, ROUND_HALF_UP)

            result.tax_lines.append(TaxLine('CGST', f'IN-{seller_state_code.upper()}-CG', line_amount, half_rate, cgst_amount))
            result.tax_lines.append(TaxLine('SGST', f'IN-{seller_state_code.upper()}-SG', line_amount, half_rate, sgst_amount))
            result.total_tax_amount = cgst_amount + sgst_amount
            result.tax_invoice_note = f'Intra-state supply. CGST {half_rate*100:.1f}% + SGST {half_rate*100:.1f}%.'
        else:
            # Inter-state = IGST at full rate
            igst_amount = (line_amount * gst_rate).quantize(TWO, ROUND_HALF_UP)
            result.tax_lines.append(TaxLine('IGST', f'IN-IG', line_amount, gst_rate, igst_amount))
            result.total_tax_amount = igst_amount
            result.tax_invoice_note = f'Inter-state supply. IGST {gst_rate*100:.0f}% applies.'

        result.total_with_tax = (line_amount + result.total_tax_amount).quantize(TWO, ROUND_HALF_UP)
        return result


class TaxJurisdictionRouter:
    """
    Master tax jurisdiction router — determines which tax engine to invoke
    based on seller and buyer country codes, then delegates computation.
    """

    @staticmethod
    def determine_tax(
        sku: str,
        line_amount: Decimal,
        seller_country: str,
        buyer_country: str,
        buyer_state_or_region: Optional[str] = None,
        buyer_locality: Optional[str] = None,
        entity_type: TaxableEntityType = TaxableEntityType.B2C_CONSUMER,
        buyer_tax_id: Optional[str] = None,
        is_export: bool = False
    ) -> TaxCalculationResult:
        """
        Route tax computation to the correct jurisdiction engine.
        """
        sc = seller_country.upper()
        bc = buyer_country.upper()

        if bc == 'US' or (sc == 'US' and bc == 'US'):
            return USSalesTaxEngine.compute_tax(
                sku=sku,
                line_amount=line_amount,
                destination_state=buyer_state_or_region or 'CA',
                destination_locality=buyer_locality,
                entity_type=entity_type,
                resale_certificate_number=buyer_tax_id
            )

        elif bc == 'IN' or sc == 'IN':
            return IndiaGSTEngine.compute_gst(
                sku=sku,
                line_amount=line_amount,
                seller_state_code=buyer_state_or_region or 'MH',
                buyer_state_code=buyer_state_or_region or 'DL',
                entity_type=entity_type,
                buyer_gstin=buyer_tax_id,
                is_export=is_export
            )

        elif bc in EU_VAT_RATES or sc in EU_VAT_RATES:
            return EUVATEngine.compute_vat(
                sku=sku,
                line_amount=line_amount,
                seller_country_code=sc,
                buyer_country_code=bc,
                entity_type=entity_type,
                buyer_vat_number=buyer_tax_id
            )

        else:
            # Default: no applicable tax
            result = TaxCalculationResult(
                sku=sku, line_amount=line_amount,
                jurisdiction_type=TaxJurisdictionType.EXEMPT,
                entity_type=entity_type,
                is_exempt=True,
                exemption_reason=f'No recognized tax treaty between {sc} and {bc}',
                total_tax_amount=ZERO,
                total_with_tax=line_amount
            )
            return result
