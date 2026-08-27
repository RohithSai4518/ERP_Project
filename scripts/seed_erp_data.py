#!/usr/bin/env python
"""
Standalone Runner for Nexus ERP Seed Data Generator
"""

import os
import sys
import django

# Setup Django Environment
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from django.core.management import call_command

if __name__ == '__main__':
    print("Executing Nexus ERP Master Seed Pipeline...")
    call_command('seed_erp')
    print("Nexus ERP database population complete.")
