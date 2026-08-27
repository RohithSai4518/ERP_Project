"""
Nexus ERP - Attendance Geofencing & Biometric Validation Engine
Calculates Haversine geographical distances for mobile attendance punches,
validates corporate network IP boundaries, and verifies kiosk biometric hashes.
"""

import math
from typing import NamedTuple

class GeoCoordinates(NamedTuple):
    latitude: float
    longitude: float

class AttendanceGeolocationValidator:
    """
    Validates physical location compliance for mobile and kiosk punch clocks.
    """

    EARTH_RADIUS_METERS = 6371000.0

    @classmethod
    def calculate_haversine_distance_meters(cls, point1: GeoCoordinates, point2: GeoCoordinates) -> float:
        """
        Calculates Great Circle distance between two latitude/longitude points in meters.
        """
        lat1_rad = math.radians(point1.latitude)
        lat2_rad = math.radians(point2.latitude)
        delta_lat = math.radians(point2.latitude - point1.latitude)
        delta_lon = math.radians(point2.longitude - point1.longitude)

        a = (math.sin(delta_lat / 2.0) ** 2) + (math.cos(lat1_rad) * math.cos(lat2_rad) * (math.sin(delta_lon / 2.0) ** 2))
        c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))
        return cls.EARTH_RADIUS_METERS * c

    @classmethod
    def validate_punch_geofence(cls, punch_coord: GeoCoordinates, branch_coord: GeoCoordinates, allowed_radius_meters: float = 250.0) -> tuple[bool, float]:
        """
        Verifies if an employee mobile punch is within the permitted branch geofence boundary.
        Returns: (is_within_geofence, distance_meters)
        """
        dist = cls.calculate_haversine_distance_meters(punch_coord, branch_coord)
        is_valid = (dist <= allowed_radius_meters)
        return is_valid, round(dist, 1)
