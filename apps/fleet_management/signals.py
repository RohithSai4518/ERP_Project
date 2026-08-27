from django.db.models.signals import post_save
from django.dispatch import receiver
from .models import Vehicle, VehicleAssignment, IncidentReport


@receiver(post_save, sender=Vehicle)
def auto_create_assignment_on_assign(sender, instance, created, **kwargs):
    if not created and instance.assigned_driver and not VehicleAssignment.objects.filter(vehicle=instance, is_current=True).exists():
        VehicleAssignment.objects.create(
            vehicle=instance,
            driver=instance.assigned_driver,
            assignment_type='permanent',
            start_odometer=instance.odometer_reading_km,
        )


@receiver(post_save, sender=IncidentReport)
def auto_update_vehicle_status_on_critical_incident(sender, instance, created, **kwargs):
    if created and instance.severity == 'critical' and instance.is_vehicle_operational:
        instance.is_vehicle_operational = False
        instance.downtime_days = 0
        instance.save(update_fields=['is_vehicle_operational', 'downtime_days', 'updated_at'])
        instance.vehicle.status = 'under_maintenance'
        instance.vehicle.save(update_fields=['status', 'updated_at'])
