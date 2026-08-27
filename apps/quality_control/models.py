from decimal import Decimal
from django.db import models
from django.conf import settings
from django.utils import timezone
from apps.core.models import TimeStampedModel, SoftDeleteModel
from apps.organization.models import Company, Branch
from apps.inventory.models import Product, BatchNumber
from apps.employees.models import Employee
from django.core.validators import MinValueValidator, MaxValueValidator


class InspectionType(models.TextChoices):
    INCOMING = 'incoming', 'Incoming Material Inspection'
    IN_PROCESS = 'in_process', 'In-Process Inspection'
    FINAL = 'final', 'Final Product Inspection'
    RANDOM = 'random', 'Random / Surveillance Audit'
    RETURNED = 'returned', 'Returned Goods Inspection'
    CALIBRATION = 'calibration', 'Equipment Calibration Check'


class InspectionMethod(models.TextChoices):
    VISUAL = 'visual', 'Visual Examination'
    MEASUREMENT = 'measurement', 'Dimensional / Precision Measurement'
    FUNCTIONAL = 'functional', 'Functional / Performance Test'
    DESTRUCTIVE = 'destructive', 'Destructive Testing'
    NONDESTRUCTIVE = 'nondestructive', 'Non-Destructive Testing (NDT)'
    LAB = 'lab', 'Laboratory / Chemical Analysis'
    DOCUMENT = 'document', 'Document Review'


class InspectionStatus(models.TextChoices):
    DRAFT = 'draft', 'Draft'
    SCHEDULED = 'scheduled', 'Scheduled'
    IN_PROGRESS = 'in_progress', 'In Progress'
    COMPLETED = 'completed', 'Completed'
    CANCELLED = 'cancelled', 'Cancelled'


class QualityCheckStatus(models.TextChoices):
    PENDING = 'pending', 'Pending Review'
    PASSED = 'passed', 'Passed'
    FAILED = 'failed', 'Failed'
    CONDITIONAL = 'conditional', 'Conditional Pass (with waivers)'


class SeverityLevel(models.TextChoices):
    MINOR = 'minor', 'Minor - Cosmetic / No Impact on Function'
    MAJOR = 'major', 'Major - Function Impaired, Rework Possible'
    CRITICAL = 'critical', 'Critical - Safety Hazard / Total Failure'


class CAPAStatus(models.TextChoices):
    OPEN = 'open', 'Open / Initiated'
    INVESTIGATION = 'investigation', 'Under Investigation'
    ACTION_PLANNED = 'action_planned', 'Action Plan Defined'
    IMPLEMENTED = 'implemented', 'Corrective Action Implemented'
    VERIFIED = 'verified', 'Effectiveness Verified'
    CLOSED = 'closed', 'Closed'
    CANCELLED = 'cancelled', 'Cancelled'


class InspectionPlan(TimeStampedModel, SoftDeleteModel):
    """
    Master plan defining inspection requirements, criteria, and acceptance limits for products or processes.
    """
    company = models.ForeignKey(Company, on_delete=models.PROTECT, related_name='inspection_plans')
    branch = models.ForeignKey(Branch, on_delete=models.PROTECT, related_name='inspection_plans')
    code = models.CharField(max_length=32, unique=True, db_index=True)
    name = models.CharField(max_length=128)
    inspection_type = models.CharField(max_length=32, choices=InspectionType.choices, default=InspectionType.INCOMING)
    inspection_method = models.CharField(max_length=32, choices=InspectionMethod.choices, default=InspectionMethod.VISUAL)
    
    product = models.ForeignKey(Product, on_delete=models.CASCADE, null=True, blank=True, related_name='inspection_plans')
    process_step = models.CharField(max_length=128, blank=True, default='', help_text="e.g. Welding, Painting, Final Assembly")
    
    sample_size = models.PositiveIntegerField(default=1, help_text="Number of units to inspect per batch/lot")
    acceptance_quality_level = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('1.00'), help_text="AQL % (e.g. 1.0 = 1% defect rate acceptable)")
    rejection_quality_level = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('4.0'), help_text="RQL %")
    
    inspection_criteria = models.TextField(help_text="Detailed checklist / criteria for the inspection")
    acceptance_limits = models.TextField(help_text="Exact measurable acceptance criteria with tolerances")
    rejection_criteria = models.TextField(help_text="Definite failure criteria")
    
    frequency = models.CharField(max_length=64, blank=True, default='per_lot', help_text="e.g. per_lot, per_shift, daily")
    is_mandatory = models.BooleanField(default=True)
    requires_lab = models.BooleanField(default=False, help_text="Requires laboratory testing / external lab")
    estimated_duration_minutes = models.PositiveIntegerField(default=15)
    
    required_certifications = models.TextField(blank=True, default='', help_text="Required inspector certifications")
    equipment_needed = models.TextField(blank=True, default='', help_text="Tools / gauges required")
    
    is_active = models.BooleanField(default=True)
    effective_from = models.DateField(default=timezone.now)
    effective_until = models.DateField(null=True, blank=True)
    version = models.CharField(max_length=16, default='1.0')
    
    class Meta:
        verbose_name = "Inspection Plan"
        verbose_name_plural = "Inspection Plans"
        ordering = ['company', 'code']
        unique_together = ('company', 'code')

    def __str__(self):
        return f"{self.code} - {self.name} [{self.get_inspection_type_display()}]"


class QualityCheck(TimeStampedModel, SoftDeleteModel):
    """
    Actual execution record of an inspection plan against a specific lot or item.
    """
    company = models.ForeignKey(Company, on_delete=models.PROTECT, related_name='quality_checks')
    branch = models.ForeignKey(Branch, on_delete=models.PROTECT, related_name='quality_checks')
    inspection_plan = models.ForeignKey(InspectionPlan, on_delete=models.PROTECT, related_name='quality_checks')
    inspection_number = models.CharField(max_length=32, unique=True, db_index=True)
    
    inspection_date = models.DateField(default=timezone.now)
    scheduled_date = models.DateField(null=True, blank=True)
    completed_date = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=32, choices=InspectionStatus.choices, default=InspectionStatus.DRAFT, db_index=True)
    result = models.CharField(max_length=32, choices=QualityCheckStatus.choices, default=QualityCheckStatus.PENDING, db_index=True)
    
    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name='quality_checks')
    batch_number = models.ForeignKey(BatchNumber, on_delete=models.SET_NULL, null=True, blank=True, related_name='quality_checks')
    lot_identifier = models.CharField(max_length=64, blank=True, default='', help_text="Vendor lot / production batch ID")
    quantity_submitted = models.PositiveIntegerField(default=0)
    quantity_inspected = models.PositiveIntegerField(default=0)
    
    inspector = models.ForeignKey(Employee, on_delete=models.SET_NULL, null=True, blank=True, related_name='inspections_conducted')
    reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='inspections_reviewed')
    reviewed_at = models.DateTimeField(null=True, blank=True)
    
    findings_summary = models.TextField(blank=True, default='')
    measured_values = models.JSONField(default=dict, blank=True, help_text="JSON map of criteria: measured values")
    deviation_count = models.PositiveIntegerField(default=0)
    defect_count = models.PositiveIntegerField(default=0)
    
    defect_rate_percent = models.DecimalField(max_digits=6, decimal_places=2, default=Decimal('0.00'))
    overall_score = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('0.00'), help_text="0-100 score")
    
    attachments = models.JSONField(default=list, blank=True, help_text="List of file paths / URLs for images, reports")
    remarks = models.TextField(blank=True, default='')
    corrective_action_required = models.BooleanField(default=False)
    
    class Meta:
        verbose_name = "Quality Check"
        verbose_name_plural = "Quality Checks"
        ordering = ['-inspection_date', '-inspection_number']
        indexes = [
            models.Index(fields=['company', 'status', 'result']),
            models.Index(fields=['inspection_date', 'product']),
        ]

    def __str__(self):
        return f"QC-{self.inspection_number} - {self.product.sku} [{self.get_result_display()}]"


class NonConformance(TimeStampedModel, SoftDeleteModel):
    """
    Formal record of a non-conformance or defect found during inspection, production, or customer return.
    """
    company = models.ForeignKey(Company, on_delete=models.PROTECT, related_name='non_conformances')
    branch = models.ForeignKey(Branch, on_delete=models.PROTECT, related_name='non_conformances')
    nc_number = models.CharField(max_length=32, unique=True, db_index=True)
    quality_check = models.ForeignKey(QualityCheck, on_delete=models.SET_NULL, null=True, blank=True, related_name='non_conformances')
    
    source = models.CharField(max_length=64, help_text="Origin: inspection, production, customer_return, audit")
    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name='non_conformances')
    batch_number = models.ForeignKey(BatchNumber, on_delete=models.SET_NULL, null=True, blank=True, related_name='non_conformances')
    
    severity = models.CharField(max_length=16, choices=SeverityLevel.choices, default=SeverityLevel.MINOR, db_index=True)
    description = models.TextField(help_text="Detailed description of the non-conformance")
    root_cause = models.TextField(blank=True, default='')
    
    quantity_affected = models.PositiveIntegerField(default=0)
    estimated_cost_impact = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    
    reported_by = models.ForeignKey(Employee, on_delete=models.SET_NULL, null=True, blank=True, related_name='reported_ncs')
    assigned_to = models.ForeignKey(Employee, on_delete=models.SET_NULL, null=True, blank=True, related_name='assigned_ncs')
    
    containment_action = models.TextField(blank=True, default='', help_text="Immediate containment (e.g. quarantine, customer notification)")
    containment_completed = models.BooleanField(default=False)
    containment_completed_at = models.DateTimeField(null=True, blank=True)
    
    status = models.CharField(max_length=32, choices=CAPAStatus.choices, default=CAPAStatus.OPEN, db_index=True)
    resolution_notes = models.TextField(blank=True, default='')
    closed_at = models.DateTimeField(null=True, blank=True)
    closed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='closed_ncs')
    
    attachments = models.JSONField(default=list, blank=True)
    
    class Meta:
        verbose_name = "Non-Conformance"
        verbose_name_plural = "Non-Conformances"
        ordering = ['-created_at', '-nc_number']
        indexes = [
            models.Index(fields=['company', 'severity', 'status']),
            models.Index(fields=['source', 'product']),
        ]

    def __str__(self):
        return f"NC-{self.nc_number} - {self.product.sku} [{self.get_severity_display()}]"


class CAPA(TimeStampedModel, SoftDeleteModel):
    """
    Corrective and Preventive Action tracking linked to a Non-Conformance or audit finding.
    """
    company = models.ForeignKey(Company, on_delete=models.PROTECT, related_name='capas')
    branch = models.ForeignKey(Branch, on_delete=models.PROTECT, related_name='capas')
    capa_number = models.CharField(max_length=32, unique=True, db_index=True)
    non_conformance = models.ForeignKey(NonConformance, on_delete=models.CASCADE, related_name='capas', null=True, blank=True)
    
    capa_type = models.CharField(max_length=32, help_text="Corrective or Preventive")
    title = models.CharField(max_length=200)
    description = models.TextField(help_text="Detailed description of the action to be taken")
    target_completion_date = models.DateField(null=True, blank=True)
    
    actual_completion_date = models.DateField(null=True, blank=True)
    
    owner = models.ForeignKey(Employee, on_delete=models.SET_NULL, null=True, blank=True, related_name='owned_capas')
    reviewer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='reviewed_capas')
    
    status = models.CharField(max_length=32, choices=CAPAStatus.choices, default=CAPAStatus.OPEN, db_index=True)
    progress_percent = models.PositiveSmallIntegerField(default=0, validators=[MinValueValidator(0), MaxValueValidator(100)])
    
    planned_actions = models.TextField(blank=True, default='', help_text="Step-by-step action plan")
    actual_actions = models.TextField(blank=True, default='', help_text="What was actually done")
    
    verification_method = models.TextField(blank=True, default='', help_text="How effectiveness will be verified")
    verification_result = models.TextField(blank=True, default='')
    is_effective = models.BooleanField(default=False)
    
    notes = models.TextField(blank=True, default='')
    attachments = models.JSONField(default=list, blank=True)
    
    class Meta:
        verbose_name = "CAPA"
        verbose_name_plural = "CAPAs"
        ordering = ['target_completion_date', 'capa_number']
        indexes = [
            models.Index(fields=['company', 'status', 'capa_type']),
            models.Index(fields=['owner', 'target_completion_date']),
        ]

    def __str__(self):
        return f"CAPA-{self.capa_number} - {self.title}"


class DocumentControl(TimeStampedModel):
    """
    Controlled document / SOP / Work Instruction versioning for quality management.
    """
    DOC_TYPES = (
        ('sop', 'Standard Operating Procedure (SOP)'),
        ('work_instruction', 'Work Instruction'),
        ('form', 'Quality Form / Checklist'),
        ('specification', 'Technical Specification'),
        ('policy', 'Quality Policy'),
        ('procedure', 'Quality Procedure'),
        ('manual', 'Quality Manual'),
    )

    company = models.ForeignKey(Company, on_delete=models.PROTECT, related_name='quality_documents')
    branch = models.ForeignKey(Branch, on_delete=models.PROTECT, related_name='quality_documents')
    document_number = models.CharField(max_length=32, unique=True, db_index=True)
    document_type = models.CharField(max_length=32, choices=DOC_TYPES, default='sop')
    title = models.CharField(max_length=200)
    revision = models.CharField(max_length=16, default='A')
    
    description = models.TextField(blank=True, default='')
    content = models.TextField(help_text="Full text content or structured SOP steps")
    applicable_processes = models.TextField(blank=True, default='', help_text="Comma-separated process identifiers")
    applicable_departments = models.TextField(blank=True, default='')
    
    effective_date = models.DateField(default=timezone.now)
    review_date = models.DateField(null=True, blank=True)
    superseded_date = models.DateField(null=True, blank=True)
    is_superseded = models.BooleanField(default=False)
    
    authored_by = models.ForeignKey(Employee, on_delete=models.SET_NULL, null=True, blank=True, related_name='authored_quality_docs')
    approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='approved_quality_docs')
    approved_at = models.DateTimeField(null=True, blank=True)
    
    file_attachment = models.FileField(upload_to='quality_documents/%Y/%m/', null=True, blank=True)
    is_confidential = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    
    class Meta:
        verbose_name = "Quality Document"
        verbose_name_plural = "Quality Documents"
        ordering = ['-effective_date', 'document_number']
        unique_together = ('company', 'document_number', 'revision')

    def __str__(self):
        return f"QD-{self.document_number} Rev.{self.revision} - {self.title}"


class EquipmentCalibration(TimeStampedModel):
    """
    Tracking record for equipment calibration, verification, and maintenance schedules.
    """
    CALIBRATION_STATUS_CHOICES = (
        ('current', 'Current / Valid'),
        ('due_soon', 'Due Soon'),
        ('overdue', 'Overdue'),
        ('out_of_service', 'Out of Service'),
        ('retired', 'Retired'),
    )

    company = models.ForeignKey(Company, on_delete=models.PROTECT, related_name='equipment_calibrations')
    branch = models.ForeignKey(Branch, on_delete=models.PROTECT, related_name='equipment_calibrations')
    equipment_code = models.CharField(max_length=32, unique=True, db_index=True)
    equipment_name = models.CharField(max_length=128)
    equipment_type = models.CharField(max_length=64, help_text="e.g. Scale, Caliper, Spectrometer, Pressure Gauge")
    manufacturer = models.CharField(max_length=128, blank=True, default='')
    model_number = models.CharField(max_length=64, blank=True, default='')
    serial_number = models.CharField(max_length=64, blank=True, default='', db_index=True)
    
    location = models.CharField(max_length=128, blank=True, default='', help_text="Physical location / assigned lab")
    assigned_department = models.CharField(max_length=64, blank=True, default='')
    
    purchase_date = models.DateField(null=True, blank=True)
    purchase_cost = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    
    calibration_frequency_days = models.PositiveIntegerField(default=365, help_text="Days between mandatory calibrations")
    last_calibration_date = models.DateField(null=True, blank=True)
    next_calibration_date = models.DateField(null=True, blank=True)
    calibration_certificate_number = models.CharField(max_length=64, blank=True, default='')
    calibration_agency = models.CharField(max_length=128, blank=True, default='', help_text="External calibration lab or internal team")
    
    calibration_status = models.CharField(max_length=32, choices=CALIBRATION_STATUS_CHOICES, default='current', db_index=True)
    measurement_uncertainty = models.DecimalField(max_digits=10, decimal_places=4, null=True, blank=True, help_text="e.g. +/- 0.02mm")
    range_min = models.DecimalField(max_digits=12, decimal_places=4, null=True, blank=True)
    range_max = models.DecimalField(max_digits=12, decimal_places=4, null=True, blank=True)
    units = models.CharField(max_length=32, blank=True, default='', help_text="e.g. mm, kg, PSI")
    
    condition_notes = models.TextField(blank=True, default='')
    is_active = models.BooleanField(default=True)
    retired_date = models.DateField(null=True, blank=True)
    retired_reason = models.TextField(blank=True, default='')
    
    class Meta:
        verbose_name = "Equipment Calibration"
        verbose_name_plural = "Equipment Calibrations"
        ordering = ['next_calibration_date', 'equipment_code']
        indexes = [
            models.Index(fields=['calibration_status', 'next_calibration_date']),
            models.Index(fields=['branch', 'is_active']),
        ]

    def __str__(self):
        return f"{self.equipment_code} - {self.equipment_name} [{self.get_calibration_status_display()}]"


class CustomerComplaint(TimeStampedModel, SoftDeleteModel):
    """
    Customer quality complaints and field failure reports linking back to NC and CAPA.
    """
    COMPLAINT_STATUS_CHOICES = (
        ('received', 'Received'),
        ('under_review', 'Under Review'),
        ('investigation', 'Investigation'),
        ('resolved', 'Resolved'),
        ('closed', 'Closed'),
    )

    company = models.ForeignKey(Company, on_delete=models.PROTECT, related_name='customer_complaints')
    complaint_number = models.CharField(max_length=32, unique=True, db_index=True)
    complaint_date = models.DateField(default=timezone.now)
    customer = models.ForeignKey('crm.Customer', on_delete=models.PROTECT, related_name='quality_complaints')
    
    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name='customer_complaints')
    batch_number = models.ForeignKey(BatchNumber, on_delete=models.SET_NULL, null=True, blank=True, related_name='customer_complaints')
    invoice_reference = models.CharField(max_length=64, blank=True, default='')
    
    complaint_category = models.CharField(max_length=64, help_text="e.g. Defect, Performance, Documentation, Packaging")
    severity = models.CharField(max_length=16, choices=SeverityLevel.choices, default=SeverityLevel.MINOR, db_index=True)
    description = models.TextField(help_text="Customer complaint details")
    
    reported_by_customer = models.CharField(max_length=128, blank=True, default='', help_text="Customer contact name")
    received_by = models.ForeignKey(Employee, on_delete=models.SET_NULL, null=True, blank=True, related_name='received_complaints')
    assigned_to = models.ForeignKey(Employee, on_delete=models.SET_NULL, null=True, blank=True, related_name='assigned_complaints')
    
    status = models.CharField(max_length=32, choices=COMPLAINT_STATUS_CHOICES, default='received', db_index=True)
    resolution = models.TextField(blank=True, default='')
    resolved_at = models.DateTimeField(null=True, blank=True)
    resolved_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='resolved_complaints')
    
    is_escalated = models.BooleanField(default=False)
    escalation_notes = models.TextField(blank=True, default='')
    related_non_conformance = models.ForeignKey(NonConformance, on_delete=models.SET_NULL, null=True, blank=True, related_name='customer_complaints')
    
    attachments = models.JSONField(default=list, blank=True)
    
    class Meta:
        verbose_name = "Customer Complaint"
        verbose_name_plural = "Customer Complaints"
        ordering = ['-complaint_date', 'severity']
        indexes = [
            models.Index(fields=['company', 'status', 'severity']),
            models.Index(fields=['customer', 'complaint_date']),
        ]

    def __str__(self):
        return f"CC-{self.complaint_number} - {self.customer.name} [{self.get_severity_display()}]"
