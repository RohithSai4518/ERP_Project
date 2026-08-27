"""
Nexus ERP - Automated Clearing House (ACH) / NACHA Direct Deposit File Generator
Formats electronic direct deposit payroll batches conforming to US NACHA banking standards.
"""

import datetime
from decimal import Decimal
from apps.organization.models import Company
from .models import PayrollPeriod, Payslip

class NACHAFileGenerator:
    """
    Generates standard 94-character fixed-width NACHA ACH batch files
    for corporate payroll disbursement.
    """

    @classmethod
    def generate_ach_file_content(cls, company: Company, payroll_period: PayrollPeriod, originating_routing: str = "021000021", company_ach_id: str = "1987654321") -> str:
        """
        Produces ASCII formatted 94-character record blocks:
        - File Header Record (Type 1)
        - Company Batch Header (Type 5)
        - Entry Detail Records (Type 6)
        - Company Batch Control (Type 8)
        - File Control Record (Type 9)
        """
        now = datetime.datetime.now()
        effective_date = payroll_period.payment_date.strftime("%y%m%d")
        file_date = now.strftime("%y%m%d")
        file_time = now.strftime("%H%M")

        lines = []

        # 1. File Header Record (Record Type 1)
        # 01-01: '1'
        # 02-03: '01' (Priority)
        # 04-13: ' 021000021' (Immediate Destination)
        # 14-23: ' 198765432' (Immediate Origin)
        # 24-29: YYMMDD
        # 30-33: HHMM
        # 34-34: 'A' (File ID Modifier)
        # 35-37: '094' (Record Size)
        # 38-39: '10' (Blocking Factor)
        # 40-40: '1' (Format Code)
        # 41-63: Destination Name (23 chars)
        # 64-86: Origin Name (23 chars)
        # 87-94: Reference (8 chars)
        f_dest = "JPMORGAN CHASE BANK   "[:23].ljust(23)
        f_orig = company.name[:23].ljust(23)
        header = f"101 {originating_routing.rjust(9)} {company_ach_id.rjust(9)}{file_date}{file_time}A094101{f_dest}{f_orig}00000000"
        lines.append(header[:94])

        # 2. Batch Header Record (Record Type 5)
        b_name = "PAYROLL   "[:10].ljust(10)
        b_desc = "PAYROLL DISB"[:10].ljust(10)
        b_hdr = f"5220{b_name}{' '*20}{company_ach_id[:10].ljust(10)}PPD{b_desc}{file_date}{effective_date}   1{originating_routing[:8]}0000001"
        lines.append(b_hdr[:94].ljust(94))

        # 3. Entry Detail Records (Record Type 6)
        payslips = payroll_period.payslips.select_related('employee').all()
        entry_count = 0
        total_credit_cents = 0
        routing_hash = 0

        for ps in payslips:
            entry_count += 1
            cents = int(ps.net_salary * 100)
            total_credit_cents += cents

            # Destination DFI routing (first 8 digits)
            emp_routing = "02100002"
            chk_digit = "1"
            routing_hash += int(emp_routing)

            acc_num = f"{ps.employee.employee_number}ACCT"[:17].ljust(17)
            amt_str = str(cents).zfill(10)
            emp_id = ps.employee.employee_number[:15].ljust(15)
            emp_name = f"{ps.employee.last_name}, {ps.employee.first_name}"[:22].ljust(22)
            trace = f"{originating_routing[:8]}{str(entry_count).zfill(7)}"

            # 22 = Checking Direct Deposit Credit
            entry = f"622{emp_routing}{chk_digit}{acc_num}{amt_str}{emp_id}{emp_name}  0{trace}"
            lines.append(entry[:94].ljust(94))

        # 4. Batch Control Record (Record Type 8)
        hash_str = str(routing_hash % 10000000000).zfill(10)
        tot_cents_str = str(total_credit_cents).zfill(12)
        b_ctrl = f"8220{str(entry_count).zfill(6)}{hash_str}000000000000{tot_cents_str}{company_ach_id[:10].ljust(10)}{' '*19}000001"
        lines.append(b_ctrl[:94].ljust(94))

        # 5. File Control Record (Record Type 9)
        block_count = (len(lines) + 1 + 9) // 10
        f_ctrl = f"9000001{str(block_count).zfill(6)}{str(entry_count).zfill(8)}{hash_str}000000000000{tot_cents_str}{' '*39}"
        lines.append(f_ctrl[:94].ljust(94))

        return "\n".join(lines)
