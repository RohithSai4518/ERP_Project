"""
Nexus ERP - Critical Path Method (CPM) & Project Schedule Gantt Engine
Calculates early/late start and finish dates, total float slack,
and identifies the Critical Path of task dependencies.
"""

from typing import NamedTuple

class ScheduleTask(NamedTuple):
    task_id: str
    duration_days: int
    predecessors: list[str]

class CriticalPathMethodEngine:
    """
    Computes Early Start (ES), Early Finish (EF), Late Start (LS), Late Finish (LF),
    Float, and Critical Path for a directed acyclic graph (DAG) of project tasks.
    """

    @classmethod
    def calculate_critical_path(cls, tasks: list[ScheduleTask]) -> dict:
        """
        Executes Forward and Backward pass algorithms.
        """
        task_map = {t.task_id: t for t in tasks}

        # 1. Forward Pass (Calculate Early Start and Early Finish)
        es = {}
        ef = {}

        for t in tasks:
            if not t.predecessors:
                es[t.task_id] = 0
            else:
                max_pred_ef = max((ef.get(p, 0) for p in t.predecessors), default=0)
                es[t.task_id] = max_pred_ef

            ef[t.task_id] = es[t.task_id] + t.duration_days

        project_duration = max(ef.values(), default=0)

        # 2. Backward Pass (Calculate Late Start and Late Finish)
        lf = {}
        ls = {}

        # Initialize end tasks
        for t in reversed(tasks):
            # Find successors
            successors = [other for other in tasks if t.task_id in other.predecessors]
            if not successors:
                lf[t.task_id] = project_duration
            else:
                min_succ_ls = min((ls.get(s.task_id, project_duration) for s in successors), default=project_duration)
                lf[t.task_id] = min_succ_ls

            ls[t.task_id] = lf[t.task_id] - t.duration_days

        # 3. Calculate Slack / Total Float and Critical Path (Float == 0)
        critical_path = []
        schedule_details = []

        for t in tasks:
            float_days = ls[t.task_id] - es[t.task_id]
            is_critical = (float_days == 0)

            if is_critical:
                critical_path.append(t.task_id)

            schedule_details.append({
                'task_id': t.task_id,
                'duration_days': t.duration_days,
                'early_start': es[t.task_id],
                'early_finish': ef[t.task_id],
                'late_start': ls[t.task_id],
                'late_finish': lf[t.task_id],
                'slack_float_days': float_days,
                'is_on_critical_path': is_critical
            })

        return {
            'total_project_duration_days': project_duration,
            'critical_path_tasks': critical_path,
            'task_schedules': schedule_details
        }
