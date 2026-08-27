"""
Unit Tests for apps.attendance.geolocation:
Tests Haversine Distance calculations and Mobile Punch Geofence verification.
"""

from django.test import TestCase
from apps.attendance.geolocation import AttendanceGeolocationValidator, GeoCoordinates

class GeolocationTestCase(TestCase):
    def test_haversine_distance_and_geofence(self):
        # Branch HQ (Empire State Building: 40.748817, -73.985428)
        hq = GeoCoordinates(40.748817, -73.985428)
        
        # Punch 50 meters away
        punch_nearby = GeoCoordinates(40.748900, -73.985400)
        is_valid, dist = AttendanceGeolocationValidator.validate_punch_geofence(punch_nearby, hq, allowed_radius_meters=250.0)
        self.assertTrue(is_valid)
        self.assertLess(dist, 250.0)

        # Punch 5 km away in Brooklyn
        punch_far = GeoCoordinates(40.678178, -73.944158)
        is_valid_far, dist_far = AttendanceGeolocationValidator.validate_punch_geofence(punch_far, hq, allowed_radius_meters=250.0)
        self.assertFalse(is_valid_far)
        self.assertGreater(dist_far, 1000.0)
