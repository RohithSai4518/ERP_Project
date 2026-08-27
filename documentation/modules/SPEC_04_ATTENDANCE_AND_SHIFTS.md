# Technical Specification: Time Tracking, Shifts & Attendance (App 04)

## 1. Module Overview
The Attendance subsystem (`apps.attendance`) records daily employee attendance punches, evaluates shift grace periods, computes overtime hours, and validates mobile geolocation punches against branch coordinates using the Haversine formula.

---

## 2. Data Models & Entity Schemas

### 2.1. `Shift`
- `start_time`, `end_time` (TimeField): Operational shift hours.
- `grace_period_minutes` (IntegerField): Allowable late arrival threshold before tardiness penalties (e.g. 15 mins).
- `unpaid_break_minutes` (IntegerField): Meal/break deduction (e.g. 60 mins).

### 2.2. `AttendanceRecord`
- `check_in`, `check_out` (DateTimeField): Precise arrival and departure timestamps.
- `total_hours`, `regular_hours`, `overtime_hours` (DecimalField): Calculated durations.
- `late_minutes` (IntegerField): Minutes late past grace period.
- `status` (CharField): `present`, `absent`, `late`, `half_day`.

---

## 3. Mathematical & Algorithmic Engines

### 3.1. Haversine Geofence Verification
$$\Delta \sigma = 2 \arcsin \sqrt{\sin^2\left(\frac{\Delta \phi}{2}\right) + \cos \phi_1 \cos \phi_2 \sin^2\left(\frac{\Delta \lambda}{2}\right)}$$
$$d = R \cdot \Delta \sigma$$
Punches outside the branch radius (e.g., 250 meters) are flagged for supervisor review.
