# -*- coding: utf-8 -*-
"""数据模型 - 任务和统计数据"""

import json
import os
from datetime import datetime, date, timedelta
from typing import List, Dict, Optional
from dataclasses import dataclass, asdict


@dataclass
class Task:
    """任务数据类"""
    id: int
    title: str
    pomodoros_completed: int = 0
    pomodoros_planned: int = 4
    completed: bool = False
    created_at: str = ""

    def __post_init__(self):
        if not self.created_at:
            self.created_at = datetime.now().isoformat()


@dataclass
class PomodoroRecord:
    """番茄记录数据类"""
    id: int
    task_id: Optional[int]
    task_title: str
    duration: int  # 秒
    start_time: str
    end_time: str
    pomodoro_type: str  # 'standard', 'short_break', 'long_break'


class DataManager:
    """数据管理器"""

    DATA_DIR = os.path.expanduser("~/.pomodoro_app")
    TASKS_FILE = os.path.join(DATA_DIR, "tasks.json")
    RECORDS_FILE = os.path.join(DATA_DIR, "records.json")

    def __init__(self):
        self.tasks: Dict[int, Task] = {}
        self.records: Dict[int, PomodoroRecord] = {}
        self.next_task_id = 1
        self.next_record_id = 1
        self._ensure_data_dir()
        self._load_data()

    def _ensure_data_dir(self):
        """确保数据目录存在"""
        if not os.path.exists(self.DATA_DIR):
            os.makedirs(self.DATA_DIR)

    def _load_data(self):
        """加载数据"""
        # 加载任务
        if os.path.exists(self.TASKS_FILE):
            try:
                with open(self.TASKS_FILE, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    for task_data in data.get('tasks', []):
                        task = Task(**task_data)
                        self.tasks[task.id] = task
                    self.next_task_id = data.get('next_id', 1)
            except (json.JSONDecodeError, KeyError):
                pass

        # 加载记录
        if os.path.exists(self.RECORDS_FILE):
            try:
                with open(self.RECORDS_FILE, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    for record_data in data.get('records', []):
                        record = PomodoroRecord(**record_data)
                        self.records[record.id] = record
                    self.next_record_id = data.get('next_id', 1)
            except (json.JSONDecodeError, KeyError):
                pass

    def save_data(self):
        """保存数据"""
        # 保存任务
        with open(self.TASKS_FILE, 'w', encoding='utf-8') as f:
            json.dump({
                'tasks': [asdict(t) for t in self.tasks.values()],
                'next_id': self.next_task_id
            }, f, ensure_ascii=False, indent=2)

        # 保存记录
        with open(self.RECORDS_FILE, 'w', encoding='utf-8') as f:
            json.dump({
                'records': [asdict(r) for r in self.records.values()],
                'next_id': self.next_record_id
            }, f, ensure_ascii=False, indent=2)

    def add_task(self, title: str, planned: int = 4) -> Task:
        """添加新任务"""
        task = Task(
            id=self.next_task_id,
            title=title,
            pomodoros_planned=planned
        )
        self.tasks[task.id] = task
        self.next_task_id += 1
        self.save_data()
        return task

    def delete_task(self, task_id: int):
        """删除任务"""
        if task_id in self.tasks:
            del self.tasks[task_id]
            self.save_data()

    def update_task(self, task_id: int, **kwargs):
        """更新任务"""
        if task_id in self.tasks:
            task = self.tasks[task_id]
            for key, value in kwargs.items():
                if hasattr(task, key):
                    setattr(task, key, value)
            self.save_data()

    def get_all_tasks(self) -> List[Task]:
        """获取所有任务"""
        return sorted(self.tasks.values(), key=lambda t: (t.completed, t.created_at))

    def get_active_tasks(self) -> List[Task]:
        """获取未完成的任务"""
        return [t for t in self.tasks.values() if not t.completed]

    def add_record(self, task_id: Optional[int], task_title: str,
                   duration: int, pomodoro_type: str,
                   start_time: datetime, end_time: datetime) -> PomodoroRecord:
        """添加番茄记录"""
        record = PomodoroRecord(
            id=self.next_record_id,
            task_id=task_id,
            task_title=task_title or "未分配任务",
            duration=duration,
            start_time=start_time.isoformat(),
            end_time=end_time.isoformat(),
            pomodoro_type=pomodoro_type
        )
        self.records[record.id] = record
        self.next_record_id += 1
        self.save_data()
        return record

    def get_today_stats(self) -> Dict:
        """获取今日统计"""
        today = date.today()
        return self._get_date_stats(today)

    def get_week_stats(self) -> Dict:
        """获取本周统计"""
        today = date.today()
        week_start = today - timedelta(days=today.weekday())

        total_pomodoros = 0
        total_minutes = 0
        daily_data = []

        for i in range(7):
            current_day = week_start + timedelta(days=i)
            day_records = [r for r in self.records.values()
                          if datetime.fromisoformat(r.start_time).date() == current_day
                          and r.pomodoro_type == 'standard']

            day_pomodoros = len(day_records)
            day_minutes = sum(r.duration // 60 for r in day_records)

            total_pomodoros += day_pomodoros
            total_minutes += day_minutes
            daily_data.append({
                'date': current_day.strftime('%m-%d'),
                'weekday': current_day.strftime('%a'),
                'pomodoros': day_pomodoros,
                'minutes': day_minutes
            })

        return {
            'total_pomodoros': total_pomodoros,
            'total_minutes': total_minutes,
            'daily_data': daily_data
        }

    def _get_date_stats(self, target_date: date) -> Dict:
        """获取指定日期的统计"""
        records = [r for r in self.records.values()
                  if datetime.fromisoformat(r.start_time).date() == target_date]

        standard_records = [r for r in records if r.pomodoro_type == 'standard']
        short_break_records = [r for r in records if r.pomodoro_type == 'short_break']
        long_break_records = [r for r in records if r.pomodoro_type == 'long_break']

        total_focus = sum(r.duration for r in standard_records)

        return {
            'date': target_date,
            'pomodoros_completed': len(standard_records),
            'focus_minutes': total_focus // 60,
            'short_breaks': len(short_break_records),
            'long_breaks': len(long_break_records)
        }
