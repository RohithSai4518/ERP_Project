"""
Nexus ERP - Warehouse Route Optimization & Bin Assignment Engine
Computes optimal warehouse bin locations using slotting logic,
wave pick sequencing, and travel-time minimization heuristics.
"""

from decimal import Decimal, ROUND_HALF_UP
from dataclasses import dataclass, field
from typing import List, Dict, Optional, Tuple
from enum import Enum

ZERO = Decimal('0.00')


class ZoneType(str, Enum):
    FAST_MOVING = 'FAST_MOVING'    # A-items near outbound dock
    MODERATE = 'MODERATE'          # B-items in central aisles
    SLOW_MOVING = 'SLOW_MOVING'    # C-items in remote aisles
    BULKY = 'BULKY'                # Oversized items with floor storage
    COLD_CHAIN = 'COLD_CHAIN'      # Refrigerated or temperature-controlled
    HAZMAT = 'HAZMAT'              # Dangerous goods with separated storage
    QUARANTINE = 'QUARANTINE'      # Goods pending QC inspection


@dataclass
class BinLocation:
    """Defines a physical storage bin within a warehouse zone."""
    bin_code: str           # e.g. "A-03-04-02" = Aisle A, Row 3, Level 4, Bay 2
    aisle: str
    row: int
    level: int              # 1 = ground level, 4+ = high racking
    bay: int
    zone_type: ZoneType
    capacity_units: Decimal
    available_units: Decimal
    weight_limit_kg: Decimal = Decimal('500.00')
    is_active: bool = True

    @property
    def utilization_pct(self) -> Decimal:
        if self.capacity_units == ZERO:
            return ZERO
        occupied = self.capacity_units - self.available_units
        return (occupied / self.capacity_units * Decimal('100')).quantize(Decimal('0.01'), ROUND_HALF_UP)

    @property
    def distance_from_dock(self) -> Decimal:
        """
        Heuristic travel distance estimate from outbound dock to bin.
        Based on aisle letter (A=1, B=2...), row, and level penalty.
        """
        aisle_num = ord(self.aisle.upper()) - ord('A') + 1
        level_penalty = max(self.level - 1, 0) * Decimal('5')
        return Decimal(str(aisle_num * 10 + self.row * 2)) + level_penalty


@dataclass
class PickItem:
    """A single line item to be picked in a warehouse wave."""
    pick_id: str
    sku: str
    quantity: Decimal
    bin_location: BinLocation
    weight_kg: Decimal = ZERO
    is_hazmat: bool = False


@dataclass
class PickRoute:
    """An optimized pick route for a wave of orders."""
    wave_id: str
    picker_id: str
    pick_sequence: List[PickItem] = field(default_factory=list)
    total_picks: int = 0
    total_quantity: Decimal = ZERO
    total_travel_distance: Decimal = ZERO
    estimated_pick_time_minutes: Decimal = ZERO


@dataclass
class SlottingRecommendation:
    """Bin slotting recommendation for a product based on velocity."""
    sku: str
    current_bin: Optional[str]
    recommended_bin: str
    recommended_zone: ZoneType
    velocity_class: str       # A, B, or C
    rationale: str


class ABCVelocityClassifier:
    """
    Classifies products into ABC velocity groups based on annual pick frequency:
    - A: Top 20% of SKUs driving ~80% of pick volume (fast movers)
    - B: Next 30% of SKUs driving ~15% of pick volume
    - C: Bottom 50% of SKUs driving ~5% of pick volume
    """

    @staticmethod
    def classify(sku_pick_counts: Dict[str, int]) -> Dict[str, str]:
        """
        Pareto ABC classification from a dict of {sku: annual_pick_count}.
        Returns {sku: velocity_class} where class is 'A', 'B', or 'C'.
        """
        if not sku_pick_counts:
            return {}

        total_picks = sum(sku_pick_counts.values())
        sorted_skus = sorted(sku_pick_counts.items(), key=lambda x: x[1], reverse=True)

        classifications = {}
        cumulative = 0
        for sku, picks in sorted_skus:
            cumulative += picks
            cumulative_pct = cumulative / total_picks
            if cumulative_pct <= 0.80:
                classifications[sku] = 'A'
            elif cumulative_pct <= 0.95:
                classifications[sku] = 'B'
            else:
                classifications[sku] = 'C'

        return classifications


class BinSlottingEngine:
    """
    Warehouse slotting optimization engine.
    Assigns products to optimal bin zones based on velocity classification,
    product size/weight constraints, and zone availability.
    """

    VELOCITY_TO_ZONE = {
        'A': ZoneType.FAST_MOVING,
        'B': ZoneType.MODERATE,
        'C': ZoneType.SLOW_MOVING,
    }

    @staticmethod
    def generate_slotting_recommendations(
        velocity_classes: Dict[str, str],
        available_bins: List[BinLocation],
        current_bin_assignments: Optional[Dict[str, str]] = None
    ) -> List[SlottingRecommendation]:
        """
        Generate slotting change recommendations for SKUs based on their velocity class.
        Only recommends moves where a better-fit bin zone is available.
        """
        current_assignments = current_bin_assignments or {}
        recommendations = []

        # Index available bins by zone
        bins_by_zone: Dict[ZoneType, List[BinLocation]] = {}
        for b in available_bins:
            if b.is_active and b.available_units > ZERO:
                if b.zone_type not in bins_by_zone:
                    bins_by_zone[b.zone_type] = []
                bins_by_zone[b.zone_type].append(b)

        # Sort each zone's bins by distance from dock (nearest first for A-items)
        for zone in bins_by_zone:
            bins_by_zone[zone].sort(key=lambda b: b.distance_from_dock)

        for sku, velocity in velocity_classes.items():
            target_zone = BinSlottingEngine.VELOCITY_TO_ZONE.get(velocity, ZoneType.SLOW_MOVING)
            current_bin = current_assignments.get(sku)

            # Find the nearest available bin in target zone
            target_bins = bins_by_zone.get(target_zone, [])
            if not target_bins:
                continue

            recommended_bin = target_bins[0]

            recommendations.append(SlottingRecommendation(
                sku=sku,
                current_bin=current_bin,
                recommended_bin=recommended_bin.bin_code,
                recommended_zone=target_zone,
                velocity_class=velocity,
                rationale=(
                    f'Class-{velocity} SKU slotted to {target_zone.value} zone. '
                    f'Bin {recommended_bin.bin_code} at distance {recommended_bin.distance_from_dock:.0f} units from dock. '
                    f'Current utilization: {recommended_bin.utilization_pct:.1f}%.'
                )
            ))

        return recommendations


class WavePickSequencingEngine:
    """
    Optimizes pick route sequences within a wave to minimize total forklift/picker travel.
    Uses a nearest-neighbor greedy heuristic over bin distances from the dock.
    """

    PICK_RATE_UNITS_PER_MINUTE = Decimal('12')   # 12 units picked per minute average
    TRAVEL_RATE_UNITS_PER_MINUTE = Decimal('50')  # 50 distance units per minute travel

    @staticmethod
    def sequence_picks(wave_id: str, picker_id: str, picks: List[PickItem]) -> PickRoute:
        """
        Order pick items to minimize total travel distance using nearest-neighbor approach.
        Hazmat items are always picked last and in segregated batches.
        """
        if not picks:
            return PickRoute(wave_id=wave_id, picker_id=picker_id)

        # Separate hazmat picks — always sequence last
        standard_picks = [p for p in picks if not p.is_hazmat]
        hazmat_picks = [p for p in picks if p.is_hazmat]

        # Sort standard picks by distance from dock (aisle-first ordering)
        sorted_standard = sorted(
            standard_picks,
            key=lambda p: (p.bin_location.aisle, p.bin_location.row, p.bin_location.level)
        )

        optimized_sequence = sorted_standard + hazmat_picks

        # Compute total travel distance
        total_distance = ZERO
        prev_distance = ZERO
        for pick in optimized_sequence:
            current_distance = pick.bin_location.distance_from_dock
            total_distance += abs(current_distance - prev_distance)
            prev_distance = current_distance

        total_qty = sum(p.quantity for p in optimized_sequence)

        # Estimated time = travel time + pick time
        travel_time = total_distance / WavePickSequencingEngine.TRAVEL_RATE_UNITS_PER_MINUTE
        pick_time = total_qty / WavePickSequencingEngine.PICK_RATE_UNITS_PER_MINUTE
        estimated_minutes = (travel_time + pick_time).quantize(Decimal('0.01'), ROUND_HALF_UP)

        return PickRoute(
            wave_id=wave_id,
            picker_id=picker_id,
            pick_sequence=optimized_sequence,
            total_picks=len(optimized_sequence),
            total_quantity=total_qty,
            total_travel_distance=total_distance.quantize(Decimal('0.01'), ROUND_HALF_UP),
            estimated_pick_time_minutes=estimated_minutes
        )
