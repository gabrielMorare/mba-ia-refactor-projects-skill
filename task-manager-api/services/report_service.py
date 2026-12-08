"""Relatórios: agregações sobre tasks e usuários, com consultas agrupadas (sem N+1)."""
from collections import Counter
from datetime import timedelta

from sqlalchemy import case, func

from database import db
from models.category import Category
from models.task import Task
from models.user import User
from services import task_service, user_service
from utils.constants import (
    HIGH_PRIORITY_THRESHOLD,
    PRIORITY_LABELS,
    RECENT_ACTIVITY_DAYS,
    STATUS_DONE,
    VALID_STATUSES,
)
from utils.helpers import calculate_percentage, utc_now


def _count_by_priority():
    rows = db.session.query(Task.priority, func.count(Task.id)).group_by(Task.priority).all()
    counts = dict(rows)
    return {label: counts.get(priority, 0) for priority, label in PRIORITY_LABELS.items()}


def _overdue_section(now):
    overdue_tasks = task_service.list_overdue_tasks(now)
    return {
        'count': len(overdue_tasks),
        'tasks': [
            {
                'id': task.id,
                'title': task.title,
                'due_date': str(task.due_date),
                'days_overdue': (now - task.due_date).days,
            }
            for task in overdue_tasks
        ],
    }


def _recent_activity(now):
    since = now - timedelta(days=RECENT_ACTIVITY_DAYS)
    return {
        'tasks_created_last_7_days': Task.query.filter(Task.created_at >= since).count(),
        'tasks_completed_last_7_days': Task.query.filter(
            Task.status == STATUS_DONE, Task.updated_at >= since
        ).count(),
    }


def _user_productivity():
    completed_case = case((Task.status == STATUS_DONE, 1), else_=0)
    rows = (
        db.session.query(Task.user_id, func.count(Task.id), func.sum(completed_case))
        .group_by(Task.user_id)
        .all()
    )
    totals = {user_id: (total, int(completed or 0)) for user_id, total, completed in rows}

    productivity = []
    for user in User.query.all():
        total, completed = totals.get(user.id, (0, 0))
        productivity.append({
            'user_id': user.id,
            'user_name': user.name,
            'total_tasks': total,
            'completed_tasks': completed,
            'completion_rate': calculate_percentage(completed, total),
        })
    return productivity


def summary_report():
    now = utc_now()
    status_counts = task_service.count_by_status()
    return {
        'generated_at': str(now),
        'overview': {
            'total_tasks': sum(status_counts.values()),
            'total_users': User.query.count(),
            'total_categories': Category.query.count(),
        },
        'tasks_by_status': {status: status_counts.get(status, 0) for status in VALID_STATUSES},
        'tasks_by_priority': _count_by_priority(),
        'overdue': _overdue_section(now),
        'recent_activity': _recent_activity(now),
        'user_productivity': _user_productivity(),
    }


def user_report(user_id):
    user = user_service.get_user(user_id)
    tasks = user_service.list_user_tasks(user_id)
    now = utc_now()

    status_counts = Counter(task.status for task in tasks)
    total = len(tasks)
    statistics = {status: status_counts.get(status, 0) for status in VALID_STATUSES}
    statistics.update({
        'total_tasks': total,
        'overdue': sum(1 for task in tasks if task.is_overdue(now)),
        'high_priority': sum(1 for task in tasks if task.priority <= HIGH_PRIORITY_THRESHOLD),
        'completion_rate': calculate_percentage(status_counts.get(STATUS_DONE, 0), total),
    })
    return {
        'user': {'id': user.id, 'name': user.name, 'email': user.email},
        'statistics': statistics,
    }
