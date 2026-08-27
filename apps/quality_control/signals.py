from django.db.models.signals import post_save
from django.dispatch import receiver
from .models import QualityCheck, NonConformance


@receiver(post_save, sender=QualityCheck)
def auto_generate_nc_on_failure(sender, instance, created, **kwargs):
    if created and instance.result == 'failed':
        from apps.quality_control.models import NonConformance
        from apps.quality_control.services import NonConformanceService
        NonConformanceService.create_non_conformance(
            company=instance.company,
            branch=instance.branch,
            source='inspection',
            product=instance.product,
            severity='major',
            description=f"Auto-generated NC from failed quality check {instance.inspection_number}. Findings: {instance.findings_summary}",
            quality_check=instance,
            reported_by=instance.inspector,
            batch_number=instance.batch_number,
        )
