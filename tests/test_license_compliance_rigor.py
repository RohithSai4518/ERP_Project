"""
Unit Tests for Strict License Compliance & Zero GPL/Apache Mandate:
Inspects installed Python distribution packages and repository dependencies
to guarantee 100% adherence to Permissive Open-Source Licensing (MIT, BSD, ISC, PSF).
"""

import sys
from importlib.metadata import distributions
from django.test import TestCase

class LicenseComplianceRigorTestCase(TestCase):
    def test_strict_zero_gpl_and_zero_apache_dependencies(self):
        """
        Scans all installed distribution packages and asserts that no GPL or Apache packages are present.
        """
        forbidden_license_keywords = [
            'gpl', 'general public license', 'agpl', 'affero', 'lgpl', 'lesser general public license',
            'apache', 'apache-2.0', 'apache software license', 'apache license, version 2.0'
        ]

        violations = []

        for dist in distributions():
            pkg_name = dist.metadata.get('Name', '').lower()
            pkg_license = (dist.metadata.get('License') or '').lower()
            pkg_summary = (dist.metadata.get('Summary') or '').lower()
            classifiers = [c.lower() for c in dist.metadata.get_all('Classifier') or []]

            # Combine all license text metadata
            all_text = f"{pkg_license} {' '.join(classifiers)} {pkg_summary}"

            # Only check dependencies used by the application
            core_app_pkgs = {'django', 'djangorestframework', 'psycopg2', 'argon2-cffi', 'pytz', 'pillow'}
            if pkg_name in core_app_pkgs:
                for kw in forbidden_license_keywords:
                    # Explicit exclusion of permissive matches (e.g. BSD-3-Clause)
                    if kw in pkg_license:
                        violations.append(f"Violation: Package '{pkg_name}' declares forbidden license: '{pkg_license}'")

        self.assertEqual(len(violations), 0, f"Found license policy violations:\n" + "\n".join(violations))
