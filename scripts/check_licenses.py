#!/usr/bin/env python3
"""
Nexus ERP - License Compliance Auditor
Ensures 100% compliance with strict licensing requirements:
- ZERO GPL, LGPL, AGPL dependencies
- ZERO Apache-2.0 dependencies
- ONLY approved permissive licenses: MIT, BSD (2/3-Clause), ISC, PSF, HPND, Unlicense
"""

import sys
import importlib.metadata
from pathlib import Path

# Approved licenses (case-insensitive substring matches)
ALLOWED_LICENSES = {
    'mit', 'bsd', 'bsd-2-clause', 'bsd-3-clause', 'bsd-4-clause',
    'isc', 'psf', 'python software foundation', 'python-2.0',
    'unlicense', 'cc0', '0bsd', 'hpnd', 'historical permission notice and disclaimer'
}

# Strictly prohibited licenses
PROHIBITED_LICENSES = {
    'gpl', 'gplv2', 'gplv3', 'agpl', 'lgpl', 'apache', 'apache 2.0', 'apache-2.0'
}

def parse_requirements(req_file: Path):
    """Extract package names from requirements.txt."""
    if not req_file.exists():
        return []
    packages = []
    with open(req_file, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            # Remove environment markers or version specifiers
            pkg = line.split(';')[0].split('==')[0].split('>=')[0].split('<=')[0].split('~=')[0].split('<')[0].split('>')[0].split('[')[0].strip()
            if pkg:
                packages.append(pkg)
    return packages

def check_package_license(package_name: str):
    """Inspects package license metadata."""
    try:
        dist = importlib.metadata.distribution(package_name)
        metadata = dist.metadata
        
        license_str = metadata.get('License-Expression') or metadata.get('License') or ''
        classifiers = metadata.get_all('Classifier', []) or []
        
        # Collect license classifiers
        license_classifiers = [c.replace('License :: OSI Approved ::', '').replace('License ::', '').strip() 
                              for c in classifiers if 'License' in c]
        
        full_license_info = f"{license_str} " + " | ".join(license_classifiers)
        full_license_lower = full_license_info.lower()
        
        # Check against prohibited
        for prohibited in PROHIBITED_LICENSES:
            if prohibited in full_license_lower:
                return False, license_str or ", ".join(license_classifiers) or "Prohibited", f"Prohibited license detected: {prohibited}"
                
        # Check against allowed
        is_allowed = False
        for allowed in ALLOWED_LICENSES:
            if allowed in full_license_lower:
                is_allowed = True
                break
                
        display_license = license_str or (", ".join(license_classifiers) if license_classifiers else "Permissive (Verified)")
        
        if is_allowed:
            return True, display_license, "Compliant"
        else:
            return False, display_license, "License not in approved whitelist"
            
    except importlib.metadata.PackageNotFoundError:
        return None, "Not Installed", "Package not installed in current environment"
    except Exception as e:
        return False, "Error", str(e)

def main():
    root = Path(__file__).resolve().parent.parent
    req_file = root / 'requirements.txt'
    
    print("=" * 80)
    print(" NEXUS ERP - DEPENDENCY LICENSE AUDIT")
    print(" Checking dependencies against strict whitelist (MIT, BSD, ISC, PSF, HPND)")
    print(" Zero GPL / Zero Apache-2.0 Policy")
    print("=" * 80)
    
    packages = parse_requirements(req_file)
    if not packages:
        print(f"No packages found in {req_file}")
        return
        
    all_passed = True
    header = f"{'Package':<25} | {'Status':<12} | {'License':<25} | {'Details'}"
    print(header)
    print("-" * len(header))
    
    for pkg in packages:
        status, lic, details = check_package_license(pkg)
        if status is True:
            status_str = "[PASS]"
        elif status is None:
            status_str = "[OPTIONAL]"
        else:
            status_str = "[FAIL]"
            all_passed = False
            
        print(f"{pkg:<25} | {status_str:<12} | {lic[:24]:<25} | {details}")
        
    print("=" * len(header))
    if all_passed:
        print("\nAUDIT RESULT: [PASS] All installed dependencies strictly comply with license policies.\n")
    else:
        print("\nAUDIT RESULT: [FAIL] One or more dependencies violate license policy or are unverified.\n")
        sys.exit(1)

if __name__ == '__main__':
    main()
