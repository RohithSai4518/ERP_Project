"""
Unit Tests for apps.projects.gantt_engine:
Tests Critical Path Method (CPM), Early/Late Date Calculations, and Slack Float.
"""

from django.test import TestCase
from apps.projects.gantt_engine import CriticalPathMethodEngine, ScheduleTask

class GanttEngineTestCase(TestCase):
    def test_critical_path_calculation(self):
        # Tasks:
        # A: 3 days (no pred) -> ES:0, EF:3
        # B: 4 days (pred: A) -> ES:3, EF:7
        # C: 2 days (pred: A) -> ES:3, EF:5
        # D: 5 days (pred: B, C) -> ES:7, EF:12
        # Critical Path: A -> B -> D (Total duration: 12 days)
        tasks = [
            ScheduleTask("A", 3, []),
            ScheduleTask("B", 4, ["A"]),
            ScheduleTask("C", 2, ["A"]),
            ScheduleTask("D", 5, ["B", "C"]),
        ]

        cpm = CriticalPathMethodEngine.calculate_critical_path(tasks)
        self.assertEqual(cpm['total_project_duration_days'], 12)
        self.assertEqual(cpm['critical_path_tasks'], ["A", "B", "D"])
        
        # Verify task C has slack float (2 days float)
        task_c = next(t for t in cpm['task_schedules'] if t['task_id'] == 'C')
        self.assertEqual(task_c['slack_float_days'], 2)
        self.assertFalse(task_c['is_on_critical_path'])
