from decimal import Decimal
from django.db import transaction
from django.utils import timezone
from apps.core.services import NumberingSequenceService
from apps.organization.services import OrganizationService
from .models import (
    Asset, AssetCategory, AssetStatus, AssetAssignmentHistory,
    AssetMaintenanceLog, DepreciationSchedule, DepreciationMethod
)

class AssetService:
    """
    Business logic for asset management, depreciation schedules, allocations, and maintenance.
    """

    @classmethod
    @transaction.atomic
    def create_asset(cls, data: dict) -> Asset:
        """
        Creates asset and pre-generates complete useful-life depreciation schedules.
        """
        if not data.get('asset_code'):
            data['asset_code'] = NumberingSequenceService.generate_next_code('asset', custom_prefix='AST-')

        if not data.get('company'):
            data['company'] = OrganizationService.get_default_company()

        category = data['category']
        cost = Decimal(str(data['purchase_cost']))

        if not data.get('useful_life_years'):
            data['useful_life_years'] = category.useful_life_years

        if not data.get('salvage_value'):
            salvage_pct = category.salvage_value_percent / Decimal('100.0')
            data['salvage_value'] = (cost * salvage_pct).quantize(Decimal('0.01'))

        data['current_book_value'] = cost
        data['accumulated_depreciation'] = Decimal('0.00')

        asset = Asset.objects.create(**data)
        cls.calculate_depreciation_schedules(asset)
        return asset

    @classmethod
    def generate_depreciation_schedule(cls, asset: Asset):
        cls.calculate_depreciation_schedules(asset)
        res = []
        for s in asset.depreciation_schedules.all().order_by('year'):
            res.append({
                'year': s.year,
                'annual_depreciation': s.depreciation_amount,
                'ending_book_value': s.end_value,
                'accumulated_depreciation': s.accumulated_depreciation,
                'start_value': s.start_value
            })
        return res

    @classmethod
    @transaction.atomic
    def calculate_depreciation_schedules(cls, asset: Asset):
        """
        Calculates and persists depreciation schedules across the asset useful life.
        """
        asset.depreciation_schedules.all().delete()

        cost = asset.purchase_cost
        salvage = asset.salvage_value
        years = asset.useful_life_years
        method = asset.category.depreciation_method
        start_year = asset.purchase_date.year

        current_val = cost
        accumulated = Decimal('0.00')

        if method == DepreciationMethod.STRAIGHT_LINE:
            depreciable_base = cost - salvage
            annual_depr = (depreciable_base / Decimal(str(years))).quantize(Decimal('0.01')) if years > 0 else Decimal('0.00')

            for y in range(1, years + 1):
                cal_year = start_year + y - 1
                depr_this_year = min(annual_depr, current_val - salvage) if y == years else annual_depr
                accumulated += depr_this_year
                end_val = current_val - depr_this_year

                DepreciationSchedule.objects.create(
                    asset=asset,
                    year=cal_year,
                    start_value=current_val,
                    depreciation_amount=depr_this_year,
                    accumulated_depreciation=accumulated,
                    end_value=end_val,
                    is_posted=False
                )
                current_val = end_val
        else:
            # Double Declining Balance (2 / n)
            rate = (Decimal('2.0') / Decimal(str(years))) if years > 0 else Decimal('0.20')
            for y in range(1, years + 1):
                cal_year = start_year + y - 1
                depr_this_year = (current_val * rate).quantize(Decimal('0.01'))
                if (current_val - depr_this_year) < salvage or y == years:
                    depr_this_year = max(Decimal('0.00'), current_val - salvage)

                accumulated += depr_this_year
                end_val = current_val - depr_this_year

                DepreciationSchedule.objects.create(
                    asset=asset,
                    year=cal_year,
                    start_value=current_val,
                    depreciation_amount=depr_this_year,
                    accumulated_depreciation=accumulated,
                    end_value=end_val,
                    is_posted=False
                )
                current_val = end_val

    @classmethod
    @transaction.atomic
    def assign_asset(cls, asset: Asset, employee, condition: str = 'Good', notes: str = '') -> AssetAssignmentHistory:
        """Assigns an asset to an employee and records in history."""
        asset.assigned_to = employee
        asset.assigned_date = timezone.now().date()
        asset.status = AssetStatus.ASSIGNED
        asset.save(update_fields=['assigned_to', 'assigned_date', 'status', 'updated_at'])

        history = AssetAssignmentHistory.objects.create(
            asset=asset,
            employee=employee,
            assigned_date=timezone.now().date(),
            condition_on_assignment=condition,
            notes=notes
        )
        return history

    @classmethod
    @transaction.atomic
    def return_asset(cls, asset: Asset, condition: str = 'Returned Good', notes: str = '') -> Asset:
        """Returns asset to storage from employee."""
        if asset.assigned_to:
            latest = asset.assignment_history.filter(employee=asset.assigned_to, returned_date__isnull=True).first()
            if latest:
                latest.returned_date = timezone.now().date()
                latest.condition_on_return = condition
                latest.save(update_fields=['returned_date', 'condition_on_return', 'updated_at'])

        asset.assigned_to = None
        asset.assigned_date = None
        asset.status = AssetStatus.IN_STORAGE
        asset.save(update_fields=['assigned_to', 'assigned_date', 'status', 'updated_at'])
        return asset
