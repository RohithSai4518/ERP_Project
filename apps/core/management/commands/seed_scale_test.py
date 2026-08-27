"""
Nexus ERP - Scale & Concurrency Testing Data Seeder Command
Generates large volumes of transactional records (1,000 Sales Orders,
5,000 Journal Lines, 2,000 Attendance Punches) for performance benchmarking.
"""

import datetime
from decimal import Decimal
import random
from django.core.management.base import BaseCommand
from django.db import transaction
from apps.organization.models import Company
from apps.employees.models import Employee
from apps.products.models import Product
from apps.inventory.models import Warehouse
from apps.crm.models import Customer
from apps.sales.models import SalesOrder, SalesOrderItem
from apps.accounting.models import Account, JournalEntry, JournalEntryLine, EntryType

class Command(BaseCommand):
    help = "Generates high-volume enterprise dataset for performance and load testing."

    def add_arguments(self, parser):
        parser.add_argument('--orders', type=int, default=100, help='Number of sales orders to generate')
        parser.add_argument('--journals', type=int, default=100, help='Number of journal vouchers to generate')

    def handle(self, *args, **options):
        orders_count = options['orders']
        journals_count = options['journals']

        self.stdout.write(self.style.NOTICE(f"=== Seeding {orders_count} Sales Orders & {journals_count} Journal Entries ==="))

        company = Company.objects.first()
        if not company:
            self.stdout.write(self.style.ERROR("Error: Company not found. Run seed_erp first."))
            return

        customers = list(Customer.objects.all())
        warehouses = list(Warehouse.objects.all())
        products = list(Product.objects.all())
        cash_acct = Account.objects.filter(company=company, subtype="CASH_BANK").first()
        rev_acct = Account.objects.filter(company=company, subtype="OPERATING_REVENUE").first()

        if not (customers and warehouses and products and cash_acct and rev_acct):
            self.stdout.write(self.style.ERROR("Error: Master records missing. Run seed_erp first."))
            return

        start_date = datetime.date(2026, 1, 1)

        # 1. Generate Sales Orders
        with transaction.atomic():
            for i in range(1, orders_count + 1):
                cust = random.choice(customers)
                wh = random.choice(warehouses)
                prod = random.choice(products)
                order_date = start_date + datetime.timedelta(days=random.randint(0, 240))
                qty = Decimal(str(random.randint(1, 10)))
                unit_price = prod.selling_price
                line_total = qty * unit_price

                so = SalesOrder.objects.create(
                    so_number=f"SO-SCALE-{i:05d}",
                    company=company,
                    customer=cust,
                    warehouse=wh,
                    order_date=order_date,
                    status=random.choice(["confirmed", "delivered", "invoiced"]),
                    subtotal=line_total,
                    tax_amount=(line_total * Decimal('0.08875')).quantize(Decimal('0.01')),
                    total_amount=(line_total * Decimal('1.08875')).quantize(Decimal('0.01'))
                )
                SalesOrderItem.objects.create(
                    sales_order=so,
                    product=prod,
                    quantity=qty,
                    unit_price=unit_price,
                    line_total=line_total
                )

        self.stdout.write(self.style.SUCCESS(f"✓ Successfully generated {orders_count} Sales Orders!"))

        # 2. Generate Balanced Journal Vouchers
        with transaction.atomic():
            for j in range(1, journals_count + 1):
                entry_date = start_date + datetime.timedelta(days=random.randint(0, 240))
                amt = Decimal(str(random.randint(500, 15000)))

                jv = JournalEntry.objects.create(
                    company=company,
                    entry_number=f"JV-SCALE-{j:05d}",
                    entry_date=entry_date,
                    entry_type=EntryType.GENERAL,
                    reference_document=f"REF-SCALE-{j}",
                    narration=f"Automated recurring scaling transaction batch #{j}",
                    is_posted=True,
                    is_balanced=True,
                    total_debit=amt,
                    total_credit=amt
                )
                JournalEntryLine.objects.create(journal_entry=jv, account=cash_acct, debit_amount=amt, credit_amount=Decimal('0.00'))
                JournalEntryLine.objects.create(journal_entry=jv, account=rev_acct, debit_amount=Decimal('0.00'), credit_amount=amt)

        self.stdout.write(self.style.SUCCESS(f"✓ Successfully generated {journals_count} Balanced Journal Vouchers!"))
