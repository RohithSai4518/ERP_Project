"""
Nexus ERP - Commercial Sales Territory & Account Routing Engine
Assigns customer accounts and leads to sales representatives based on geographic region,
industry vertical, and enterprise account tiers.
"""

from apps.accounts.models import User
from .models import Customer, Lead

class TerritoryRoutingEngine:
    """
    Automated account assignment and routing rule engine.
    """

    TERRITORY_MAPPING = {
        'EAST_COAST': ['NY', 'NJ', 'MA', 'CT', 'PA', 'MD', 'VA'],
        'WEST_COAST': ['CA', 'WA', 'OR', 'NV', 'AZ'],
        'CENTRAL': ['IL', 'TX', 'OH', 'MI', 'MN', 'CO'],
    }

    @classmethod
    def determine_geographic_region(cls, state_code: str) -> str:
        """
        Maps a 2-letter state code to commercial geographic region.
        """
        state_upper = (state_code or '').strip().upper()
        for region, states in cls.TERRITORY_MAPPING.items():
            if state_upper in states:
                return region
        return 'GENERAL_DOMESTIC'

    @classmethod
    def auto_assign_lead(cls, lead: Lead, sales_team: list[User]) -> User | None:
        """
        Selects appropriate sales rep for a lead using round-robin / regional match.
        """
        if not sales_team:
            return None

        # Simplified round robin by lead ID
        rep_index = (lead.id or 0) % len(sales_team)
        assigned_rep = sales_team[rep_index]
        lead.assigned_to = assigned_rep
        lead.save()
        return assigned_rep
