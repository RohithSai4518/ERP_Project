import uuid
from django.db import models
from django.utils import timezone
from django.conf import settings

class TimeStampedModel(models.Model):
    """Abstract model providing self-updating creation and modification timestamps."""
    created_at = models.DateTimeField(auto_now_add=True, db_index=True, help_text="Timestamp when record was created")
    updated_at = models.DateTimeField(auto_now=True, help_text="Timestamp when record was last updated")

    class Meta:
        abstract = True
        ordering = ['-created_at']

class SoftDeleteQuerySet(models.QuerySet):
    def delete(self):
        return self.update(is_deleted=True, deleted_at=timezone.now())

    def hard_delete(self):
        return super().delete()

    def alive(self):
        return self.filter(is_deleted=False)

    def dead(self):
        return self.filter(is_deleted=True)

class SoftDeleteManager(models.Manager):
    def __init__(self, *args, **kwargs):
        self.alive_only = kwargs.pop('alive_only', True)
        super().__init__(*args, **kwargs)

    def get_queryset(self):
        if self.alive_only:
            return SoftDeleteQuerySet(self.model, using=self._db).alive()
        return SoftDeleteQuerySet(self.model, using=self._db)

    def hard_delete(self):
        return self.get_queryset().hard_delete()

class SoftDeleteModel(models.Model):
    """Abstract model providing soft-deletion capability."""
    is_deleted = models.BooleanField(default=False, db_index=True)
    deleted_at = models.DateTimeField(null=True, blank=True)

    objects = SoftDeleteManager()
    all_objects = SoftDeleteManager(alive_only=False)

    class Meta:
        abstract = True

    def delete(self, using=None, keep_parents=False):
        self.is_deleted = True
        self.deleted_at = timezone.now()
        self.save(using=using)

    def hard_delete(self, using=None, keep_parents=False):
        super().delete(using=using, keep_parents=keep_parents)

    def restore(self):
        self.is_deleted = False
        self.deleted_at = None
        self.save()

class AuditModel(TimeStampedModel):
    """Abstract model tracking creator and last modifier user."""
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="%(app_label)s_%(class)s_created",
        help_text="User who created this record"
    )
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="%(app_label)s_%(class)s_updated",
        help_text="User who last updated this record"
    )

    class Meta:
        abstract = True

class SequenceGenerator(TimeStampedModel):
    """
    Robust sequential code generator with row-level locking.
    Generates formatted codes like INV-2026-00001, PO-2026-00042, etc.
    """
    RESET_NEVER = 'never'
    RESET_YEARLY = 'yearly'
    RESET_MONTHLY = 'monthly'
    
    RESET_CHOICES = (
        (RESET_NEVER, 'Never'),
        (RESET_YEARLY, 'Yearly'),
        (RESET_MONTHLY, 'Monthly'),
    )

    code = models.CharField(max_length=64, unique=True, help_text="Unique sequence identifier key (e.g. invoice, purchase_order)")
    name = models.CharField(max_length=128, help_text="Human-readable name for this sequence")
    prefix = models.CharField(max_length=32, blank=True, default='', help_text="Prefix for generated code (e.g. INV-)")
    suffix = models.CharField(max_length=32, blank=True, default='', help_text="Suffix for generated code")
    padding = models.PositiveIntegerField(default=5, help_text="Zero-padding length (e.g. 5 -> 00001)")
    next_number = models.PositiveIntegerField(default=1, help_text="Next sequential integer to assign")
    step = models.PositiveIntegerField(default=1, help_text="Increment step")
    reset_frequency = models.CharField(max_length=16, choices=RESET_CHOICES, default=RESET_YEARLY)
    last_year = models.PositiveIntegerField(default=2026)
    last_month = models.PositiveIntegerField(default=1)
    include_year = models.BooleanField(default=True, help_text="Include current 4-digit year in sequence code")
    include_month = models.BooleanField(default=False, help_text="Include 2-digit month in sequence code")

    class Meta:
        verbose_name = "Sequence Generator"
        verbose_name_plural = "Sequence Generators"
        ordering = ['code']

    def __str__(self):
        return f"{self.name} ({self.code})"
