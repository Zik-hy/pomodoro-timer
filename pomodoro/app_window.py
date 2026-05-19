# -*- coding: utf-8 -*-
"""主应用程序窗口"""

import sys
import os
import winsound
from datetime import datetime
from typing import Optional

from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QStackedWidget,
    QLabel, QPushButton, QListWidget, QListWidgetItem, QLineEdit,
    QMessageBox, QDialog, QDialogButtonBox, QSystemTrayIcon, QMenu,
    QAction, QFrame, QSpinBox, QGroupBox, QFormLayout, QTabWidget,
    QGraphicsDropShadowEffect, QHeaderView, QTableWidget, QTableWidgetItem,
    QStyle
)
from PyQt5.QtCore import Qt, QTimer, pyqtSignal, QPropertyAnimation, QEasingCurve
from PyQt5.QtGui import QFont, QIcon, QPainter, QColor, QFontDatabase

from models import DataManager, Task
from config import TIMER_DURATIONS, MODE_NAMES, THEME_COLORS, STYLESHEET


class TimerDisplay(QLabel):
    """计时器显示控件"""

    def __init__(self, parent=None):
        super().__init__("25:00", parent)
        self.setAlignment(Qt.AlignCenter)
        self.setObjectName("timerDisplay")


class CircularProgressBar(QWidget):
    """圆形进度条"""

    value_changed = pyqtSignal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMaximumSize(300, 300)
        self.current_value = 0
        self.max_value = 100
        self.progress_color = QColor(THEME_COLORS['primary'])
        self.background_color = QColor('#ecf0f1')
        self.bar_width = 8

    def setProgress(self, value: int):
        """设置进度值"""
        self.current_value = max(0, min(value, self.max_value))
        self.value_changed.emit(int((self.current_value / self.max_value) * 100))
        self.update()

    def setCurrentTime(self, current: int, maximum: int):
        """设置当前时间和最大时间"""
        if maximum > 0:
            progress = int((current / maximum) * 100)
            self.setProgress(progress)

    def paintEvent(self, event):
        """绘制事件"""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        center_x = self.width() // 2
        center_y = self.height() // 2
        radius = min(center_x, center_y) - self.bar_width // 2 - 5

        # 背景圆弧
        background_pen = painter.pen()
        background_pen.setColor(self.background_color)
        background_pen.setWidth(self.bar_width)
        painter.setPen(background_pen)
        painter.drawArc(
            center_x - radius, center_y - radius,
            radius * 2, radius * 2,
            0, 360 * 16
        )

        # 进度圆弧
        progress_pen = painter.pen()
        progress_pen.setColor(self.progress_color)
        progress_pen.setWidth(self.bar_width)
        painter.setPen(progress_pen)

        start_angle = 90 * 16
        span_angle = int(-self.current_value / self.max_value * 360 * 16)

        painter.drawArc(
            center_x - radius, center_y - radius,
            radius * 2, radius * 2,
            start_angle, span_angle
        )


class AddTaskDialog(QDialog):
    """添加任务对话框"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("添加新任务")
        self.setModal(True)
        self.setMinimumWidth(400)
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)

        name_layout = QHBoxLayout()
        name_layout.addWidget(QLabel("任务名称:"))
        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText("请输入任务名称...")
        self.name_edit.textChanged.connect(self._validate_input)
        name_layout.addWidget(self.name_edit)
        layout.addLayout(name_layout)

        plan_layout = QHBoxLayout()
        plan_layout.addWidget(QLabel("计划番茄数:"))
        self.plan_spin = QSpinBox()
        self.plan_spin.setRange(1, 20)
        self.plan_spin.setValue(4)
        plan_layout.addWidget(self.plan_spin)
        plan_layout.addStretch()
        layout.addLayout(plan_layout)

        layout.addStretch()

        button_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        button_box.accepted.connect(self.accept)
        button_box.rejected.connect(self.reject)
        self.ok_button = button_box.button(QDialogButtonBox.Ok)
        self.ok_button.setEnabled(False)
        layout.addWidget(button_box)

    def _validate_input(self):
        self.ok_button.setEnabled(bool(self.name_edit.text().strip()))

    def get_task_data(self) -> tuple:
        return self.name_edit.text().strip(), self.plan_spin.value()


class StatisticsDialog(QDialog):
    """统计对话框"""

    def __init__(self, data_manager: DataManager, parent=None):
        super().__init__(parent)
        self.data_manager = data_manager
        self.setWindowTitle("专注统计")
        self.setMinimumSize(600, 450)
        self._setup_ui()
        self._update_stats()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        self.tabs = QTabWidget()

        # 今日页
        today_widget = QWidget()
        today_layout = QVBoxLayout(today_widget)
        today_layout.setSpacing(20)

        overview_card = QFrame()
        overview_card.setObjectName("card")
        overview_layout = QVBoxLayout(overview_card)

        self.today_pomodoro_label = QLabel("0")
        self.today_pomodoro_label.setAlignment(Qt.AlignCenter)
        self.today_pomodoro_label.setStyleSheet("font-size: 48px; font-weight: bold; color: #e74c3c;")

        pomodoro_info = QLabel("今日完成番茄钟")
        pomodoro_info.setAlignment(Qt.AlignCenter)
        pomodoro_info.setStyleSheet("color: #7f8c8d;")

        flex_layout = QVBoxLayout()
        flex_layout.addWidget(self.today_pomodoro_label)
        flex_layout.addWidget(pomodoro_info)

        self.today_minutes_label = QLabel("0")
        self.today_minutes_label.setAlignment(Qt.AlignCenter)
        self.today_minutes_label.setStyleSheet("font-size: 48px; font-weight: bold; color: #27ae60;")

        minutes_info = QLabel("专注时长（分钟）")
        minutes_info.setAlignment(Qt.AlignCenter)
        minutes_info.setStyleSheet("color: #7f8c8d;")

        flex_layout_2 = QVBoxLayout()
        flex_layout_2.addWidget(self.today_minutes_label)
        flex_layout_2.addWidget(minutes_info)

        hlayout = QHBoxLayout()
        hlayout.addLayout(flex_layout, 1)
        hlayout.addLayout(flex_layout_2, 1)
        overview_layout.addLayout(hlayout)
        today_layout.addWidget(overview_card)

        table_group = QGroupBox("今日详情")
        table_layout = QVBoxLayout(table_group)
        self.today_table = QTableWidget()
        self.today_table.setColumnCount(4)
        self.today_table.setHorizontalHeaderLabels(["时间段", "任务", "类型", "时长"])
        self.today_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.today_table.setAlternatingRowColors(True)
        table_layout.addWidget(self.today_table)
        today_layout.addWidget(table_group)

        self.tabs.addTab(today_widget, "📅 今日")

        # 本周页
        week_widget = QWidget()
        week_layout = QVBoxLayout(week_widget)

        week_overview_card = QFrame()
        week_overview_card.setObjectName("card")
        week_overview_layout = QVBoxLayout(week_overview_card)

        self.week_pomodoro_label = QLabel("0")
        self.week_pomodoro_label.setAlignment(Qt.AlignCenter)
        self.week_pomodoro_label.setStyleSheet("font-size: 48px; font-weight: bold; color: #e74c3c;")

        week_pomodoro_info = QLabel("本周完成番茄钟")
        week_pomodoro_info.setAlignment(Qt.AlignCenter)
        week_pomodoro_info.setStyleSheet("color: #7f8c8d;")

        flex_w_layout = QVBoxLayout()
        flex_w_layout.addWidget(self.week_pomodoro_label)
        flex_w_layout.addWidget(week_pomodoro_info)

        self.week_minutes_label = QLabel("0")
        self.week_minutes_label.setAlignment(Qt.AlignCenter)
        self.week_minutes_label.setStyleSheet("font-size: 48px; font-weight: bold; color: #27ae60;")

        week_minutes_info = QLabel("专注时长（分钟）")
        week_minutes_info.setAlignment(Qt.AlignCenter)
        week_minutes_info.setStyleSheet("color: #7f8c8d;")

        flex_w_layout_2 = QVBoxLayout()
        flex_w_layout_2.addWidget(self.week_minutes_label)
        flex_w_layout_2.addWidget(week_minutes_info)

        hlayout_w = QHBoxLayout()
        hlayout_w.addLayout(flex_w_layout, 1)
        hlayout_w.addLayout(flex_w_layout_2, 1)
        week_overview_layout.addLayout(hlayout_w)
        week_layout.addWidget(week_overview_card)

        daily_group = QGroupBox("每日详情")
        daily_layout = QVBoxLayout(daily_group)
        self.daily_table = QTableWidget()
        self.daily_table.setColumnCount(4)
        self.daily_table.setHorizontalHeaderLabels(["日期", "星期", "番茄钟", "时长"])
        self.daily_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.daily_table.setAlternatingRowColors(True)
        daily_layout.addWidget(self.daily_table)
        week_layout.addWidget(daily_group)
        week_layout.addStretch()

        self.tabs.addTab(week_widget, "📊 本周")
        layout.addWidget(self.tabs)

        button_layout = QHBoxLayout()
        button_layout.addStretch()
        refresh_btn = QPushButton("刷新")
        refresh_btn.clicked.connect(self._update_stats)
        button_layout.addWidget(refresh_btn)
        close_btn = QPushButton("关闭")
        close_btn.clicked.connect(self.close)
        button_layout.addWidget(close_btn)
        layout.addLayout(button_layout)

    def _update_stats(self):
        today_stats = self.data_manager.get_today_stats()
        self.today_pomodoro_label.setText(str(today_stats['pomodoros_completed']))
        self.today_minutes_label.setText(str(today_stats['focus_minutes']))

        today = today_stats['date']
        self.today_table.setRowCount(0)

        for record in self.data_manager.records.values():
            record_date = datetime.fromisoformat(record.start_time).date()
            if record_date == today:
                row = self.today_table.rowCount()
                self.today_table.insertRow(row)
                start_dt = datetime.fromisoformat(record.start_time)
                end_dt = datetime.fromisoformat(record.end_time)
                time_range = f"{start_dt.strftime('%H:%M')} - {end_dt.strftime('%H:%M')}"
                self.today_table.setItem(row, 0, QTableWidgetItem(time_range))
                self.today_table.setItem(row, 1, QTableWidgetItem(record.task_title))
                type_map = {'standard': '🍅 专注', 'short_break': '☕ 短休', 'long_break': '🏖️ 长休'}
                self.today_table.setItem(row, 2, QTableWidgetItem(type_map.get(record.pomodoro_type, '')))
                self.today_table.setItem(row, 3, QTableWidgetItem(f"{record.duration // 60}分钟"))

        week_stats = self.data_manager.get_week_stats()
        self.week_pomodoro_label.setText(str(week_stats['total_pomodoros']))
        self.week_minutes_label.setText(str(week_stats['total_minutes']))

        self.daily_table.setRowCount(0)
        for i, day_data in enumerate(week_stats['daily_data']):
            self.daily_table.insertRow(i)
            self.daily_table.setItem(i, 0, QTableWidgetItem(day_data['date']))
            self.daily_table.setItem(i, 1, QTableWidgetItem(day_data['weekday']))
            self.daily_table.setItem(i, 2, QTableWidgetItem(str(day_data['pomodoros'])))
            self.daily_table.setItem(i, 3, QTableWidgetItem(f"{day_data['minutes']}分钟"))


class PomodoroWindow(QMainWindow):
    """主窗口"""

    def __init__(self):
        super().__init__()
        self.data_manager = DataManager()
        self.current_task: Optional[Task] = None

        self.timer = QTimer()
        self.timer.timeout.connect(self._on_timer_tick)
        self.current_mode = 'standard'
        self.time_remaining = TIMER_DURATIONS['standard']
        self.is_running = False
        self.start_time: Optional[datetime] = None

        self.completed_count = 0  # 完成的番茄钟计数

        self._setup_tray_icon()
        self._setup_ui()
        self._refresh_task_list()

    def _setup_ui(self):
        self.setWindowTitle("🍅 番茄时钟")
        self.setMinimumSize(900, 650)
        self.setStyleSheet(STYLESHEET)

        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        main_layout = QHBoxLayout(central_widget)
        main_layout.setSpacing(20)
        main_layout.setContentsMargins(20, 20, 20, 20)

        # 左侧 - 计时器区域
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        left_layout.setSpacing(20)

        # 标题栏
        title_layout = QHBoxLayout()
        title_label = QLabel("🍅 番茄时钟")
        title_label.setObjectName("titleLabel")
        title_label.setStyleSheet("font-size: 28px; font-weight: bold;")
        title_layout.addWidget(title_label)
        title_layout.addStretch()

        toolbar_btn_style = f"""
            QPushButton {{
                background-color: {THEME_COLORS['surface']};
                color: {THEME_COLORS['text']};
                border: 2px solid #dfe6e9;
                border-radius: 8px;
                padding: 8px 15px;
            }}
            QPushButton:hover {{
                border-color: {THEME_COLORS['primary']};
            }}
        """
        self.mode_menu_button = QPushButton("📋 切换模式 ▼")
        self.mode_menu_button.setStyleSheet(toolbar_btn_style)
        self.mode_menu_button.clicked.connect(self._show_mode_menu)
        title_layout.addWidget(self.mode_menu_button)

        stats_button = QPushButton("📊 统计")
        stats_button.setStyleSheet(toolbar_btn_style)
        stats_button.clicked.connect(self._show_statistics)
        title_layout.addWidget(stats_button)

        left_layout.addLayout(title_layout)

        # 模式标签
        self.mode_label = QLabel(MODE_NAMES['standard'])
        self.mode_label.setObjectName("modeLabel")
        self.mode_label.setAlignment(Qt.AlignCenter)
        left_layout.addWidget(self.mode_label)

        # 圆形进度条
        self.circular_progress = CircularProgressBar()
        left_layout.addWidget(self.circular_progress, alignment=Qt.AlignCenter)

        # 计时器显示
        self.timer_display = TimerDisplay()
        self.timer_display.setObjectName("timerDisplay")
        left_layout.addWidget(self.timer_display)

        # 控制按钮
        control_layout = QHBoxLayout()
        control_layout.setSpacing(12)

        self.main_button = QPushButton("开始专注")
        self.main_button.setObjectName("mainButton")
        self.main_button.clicked.connect(self._on_main_button_click)
        control_layout.addWidget(self.main_button, 2)

        reset_btn = QPushButton("重置")
        reset_btn.clicked.connect(self._reset_timer)
        control_layout.addWidget(reset_btn, 1)

        skip_btn = QPushButton("跳过")
        skip_btn.clicked.connect(self._skip_timer)
        control_layout.addWidget(skip_btn, 1)

        left_layout.addLayout(control_layout)

        # 当前任务显示
        self.current_task_frame = QFrame()
        self.current_task_frame.setObjectName("card")
        self.current_task_frame.hide()
        current_task_layout = QVBoxLayout(self.current_task_frame)

        task_header = QHBoxLayout()
        task_header_label = QLabel("📌 当前任务")
        task_header_label.setStyleSheet("font-weight: bold;")
        task_header.addWidget(task_header_label)
        task_header.addStretch()

        select_task_btn = QPushButton("更换")
        select_task_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: transparent;
                color: {THEME_COLORS['primary']};
                border: none;
                padding: 5px 10px;
            }}
            QPushButton:hover {{
                background-color: rgba(231, 76, 60, 0.1);
            }}
        """)
        select_task_btn.clicked.connect(self._select_current_task)
        task_header.addWidget(select_task_btn)
        current_task_layout.addLayout(task_header)

        self.current_task_label = QLabel("")
        self.current_task_label.setStyleSheet("font-size: 16px; padding: 10px 0;")
        current_task_layout.addWidget(self.current_task_label)
        left_layout.addWidget(self.current_task_frame)

        # 分割线
        separator = QFrame()
        separator.setFrameShape(QFrame.VLine)
        separator.setStyleSheet("background-color: #dfe6e9;")
        main_layout.addWidget(separator)

        # 右侧 - 任务列表区域
        right_widget = QWidget()
        right_layout = QVBoxLayout(right_widget)
        right_layout.setSpacing(15)

        list_header_layout = QHBoxLayout()
        tasks_label = QLabel("📝 任务列表")
        tasks_label.setObjectName("titleLabel")
        tasks_label.setStyleSheet("font-size: 20px; font-weight: bold;")
        list_header_layout.addWidget(tasks_label)
        list_header_layout.addStretch()

        add_task_btn = QPushButton("+ 添加任务")
        add_task_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {THEME_COLORS['secondary']};
                color: white;
                border: none;
                border-radius: 8px;
                padding: 8px 16px;
                font-weight: bold;
            }}
            QPushButton:hover {{
                background-color: #219a52;
            }}
        """)
        add_task_btn.clicked.connect(self._add_task)
        list_header_layout.addWidget(add_task_btn)
        right_layout.addLayout(list_header_layout)

        self.task_list = QListWidget()
        self.task_list.itemDoubleClicked.connect(self._on_task_double_clicked)
        self.task_list.setContextMenuPolicy(Qt.CustomContextMenu)
        self.task_list.customContextMenuRequested.connect(self._show_task_context_menu)
        right_layout.addWidget(self.task_list)

        info_label = QLabel("💡 提示：双击任务设为当前任务，右键可删除")
        info_label.setStyleSheet("color: #95a5a6; font-size: 12px;")
        right_layout.addWidget(info_label)

        main_layout.addWidget(left_widget, 1)
        main_layout.addWidget(right_widget, 1)

        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(20)
        shadow.setXOffset(0)
        shadow.setYOffset(10)
        shadow.setColor(QColor(0, 0, 0, 50))
        central_widget.setGraphicsEffect(shadow)

        # 进度信号连接
        self.circular_progress.value_changed.connect(self._on_progress_changed)

    def _setup_tray_icon(self):
        self.tray_icon = QSystemTrayIcon(self)
        self.tray_icon.setIcon(self.style().standardIcon(QStyle.SP_ComputerIcon))
        self.tray_icon.setToolTip("番茄时钟")

        tray_menu = QMenu()
        show_action = QAction("显示主窗口", self)
        show_action.triggered.connect(self.show)
        tray_menu.addAction(show_action)
        tray_menu.addSeparator()
        quit_action = QAction("退出", self)
        quit_action.triggered.connect(self.close)
        tray_menu.addAction(quit_action)

        self.tray_icon.setContextMenu(tray_menu)
        self.tray_icon.activated.connect(self._on_tray_activated)
        self.tray_icon.show()

    def _on_tray_activated(self, reason):
        if reason == 2:  # Double click
            self.show()
            self.activateWindow()

    def _show_mode_menu(self):
        menu = QMenu(self)
        for mode, name in MODE_NAMES.items():
            action = QAction(name, self)
            action.triggered.connect(lambda checked, m=mode: self._switch_mode(m))
            if mode == self.current_mode:
                action.setCheckable(True)
                action.setChecked(True)
            menu.addAction(action)
        menu.exec_(self.mode_menu_button.mapToGlobal(self.mode_menu_button.pos()))

    def _switch_mode(self, mode: str):
        if self.is_running:
            reply = QMessageBox.question(self, "确认", "切换模式将重置计时器，确定吗？")
            if reply != QMessageBox.Yes:
                return
        self.current_mode = mode
        self.time_remaining = TIMER_DURATIONS[mode]
        self.mode_label.setText(MODE_NAMES[mode])
        self.timer_display.setText(self._format_time(self.time_remaining))

        # 更新颜色
        if mode == 'standard':
            self.mode_label.setStyleSheet(f"color: {THEME_COLORS['primary']};")
            self.circular_progress.progress_color = QColor(THEME_COLORS['primary'])
        elif mode == 'short_break':
            self.mode_label.setStyleSheet("color: #27ae60;")
            self.circular_progress.progress_color = QColor('#27ae60')
        else:
            self.mode_label.setStyleSheet("color: #3498db;")
            self.circular_progress.progress_color = QColor('#3498db')

        self.circular_progress.update()
        self._update_timer_display()

    def _on_main_button_click(self):
        if self.is_running:
            self._pause_timer()
        else:
            self._start_timer()

    def _start_timer(self):
        self.is_running = True
        self.start_time = datetime.now()
        self.timer.start(1000)
        self.main_button.setText("暂停")
        self.main_button.setStyleSheet(f"""
            QPushButton#mainButton {{
                background-color: {THEME_COLORS['accent']};
                padding: 15px 40px;
                font-size: 18px;
                border-radius: 12px;
            }}
        """)

    def _pause_timer(self):
        self.is_running = False
        self.timer.stop()
        self.main_button.setText("继续")
        self.main_button.setStyleSheet(f"""
            QPushButton#mainButton {{
                background-color: {THEME_COLORS['secondary']};
                padding: 15px 40px;
                font-size: 18px;
                border-radius: 12px;
            }}
        """)

    def _reset_timer(self):
        if self.is_running:
            reply = QMessageBox.question(self, "确认", "确定要重置当前计时吗？")
            if reply != QMessageBox.Yes:
                return
        self.is_running = False
        self.timer.stop()
        self.start_time = None
        self.time_remaining = TIMER_DURATIONS[self.current_mode]
        self.main_button.setText("开始专注" if self.current_mode == 'standard' else "开始休息")
        self.main_button.setStyleSheet(f"""
            QPushButton#mainButton {{
                background-color: {THEME_COLORS['primary']};
                padding: 15px 40px;
                font-size: 18px;
                border-radius: 12px;
            }}
        """)
        self._update_timer_display()

    def _skip_timer(self):
        if self.time_remaining > 0:
            reply = QMessageBox.question(self, "确认", "跳过当前时段并进入下一阶段？")
            if reply != QMessageBox.Yes:
                return
        self.time_remaining = 0
        self._timer_complete()

    def _on_timer_tick(self):
        if self.time_remaining > 0:
            self.time_remaining -= 1
            self._update_timer_display()
        else:
            self._timer_complete()

    def _timer_complete(self):
        self.is_running = False
        self.timer.stop()

        # 播放提示音
        self._play_sound()

        # 记录完成
        if self.current_mode == 'standard' and self.start_time:
            duration = int((datetime.now() - self.start_time).total_seconds())
            task_title = self.current_task.title if self.current_task else None
            self.data_manager.add_record(
                self.current_task.id if self.current_task else None,
                task_title or "未分配任务",
                duration,
                'standard',
                self.start_time,
                datetime.now()
            )
            # 更新任务进度
            if self.current_task:
                self.current_task.pomodoros_completed += 1
                self.data_manager.update_task(self.current_task.id,
                                            pomodoros_completed=self.current_task.pomodoros_completed)
                self._refresh_task_list()

            # 增加计数
            self.completed_count += 1

            # 记录休息时间（根据完成次数决定长/短休息）
            break_type = 'long_break' if self.completed_count % 4 == 0 else 'short_break'
            QMessageBox.information(
                self, "完成！",
                f"🎉 专注时间完成！\n\n已完成 {self.completed_count} 个番茄钟\n\n建议进行{MODE_NAMES[break_type]}"
            )

            # 自动切换到休息模式
            self.current_mode = break_type
            self.time_remaining = TIMER_DURATIONS[break_type]
            self.mode_label.setText(MODE_NAMES[break_type])
            if break_type == 'short_break':
                self.mode_label.setStyleSheet("color: #27ae60;")
                self.circular_progress.progress_color = QColor('#27ae60')
            else:
                self.mode_label.setStyleSheet("color: #3498db;")
                self.circular_progress.progress_color = QColor('#3498db')
            self.circular_progress.update()
            self.main_button.setText("开始休息")
        elif self.start_time:
            # 休息结束
            duration = int((datetime.now() - self.start_time).total_seconds())
            self.data_manager.add_record(
                None, "休息", duration, self.current_mode,
                self.start_time, datetime.now()
            )
            QMessageBox.information(self, "休息结束", "准备好开始下一个专注时段了吗？")
            self.current_mode = 'standard'
            self.time_remaining = TIMER_DURATIONS['standard']
            self.mode_label.setText(MODE_NAMES['standard'])
            self.mode_label.setStyleSheet(f"color: {THEME_COLORS['primary']};")
            self.circular_progress.progress_color = QColor(THEME_COLORS['primary'])
            self.circular_progress.update()
            self.main_button.setText("开始专注")

        self.start_time = None
        self._update_timer_display()
        self.circular_progress.update()

    def _update_timer_display(self):
        self.timer_display.setText(self._format_time(self.time_remaining))

        # 更新进度条
        total_time = TIMER_DURATIONS[self.current_mode]
        elapsed = total_time - self.time_remaining
        self.circular_progress.setCurrentTime(elapsed, total_time)

    def _format_time(self, seconds: int) -> str:
        mins = seconds // 60
        secs = seconds % 60
        return f"{mins:02d}:{secs:02d}"

    def _on_progress_changed(self, value: int):
        pass  # 保留接口供扩展使用

    def _add_task(self):
        dialog = AddTaskDialog(self)
        if dialog.exec_() == QDialog.Accepted:
            title, planned = dialog.get_task_data()
            if title:
                self.data_manager.add_task(title, planned)
                self._refresh_task_list()

    def _refresh_task_list(self):
        self.task_list.clear()
        tasks = self.data_manager.get_all_tasks()

        for task in tasks:
            item = QListWidgetItem(f"{'✓ ' if task.completed else ''}{task.title}")
            item.setData(Qt.UserRole, task.id)

            # 创建自定义小部件
            widget = QWidget()
            layout = QHBoxLayout(widget)
            layout.setContentsMargins(10, 5, 10, 5)

            checkbox = QPushButton("○" if not task.completed else "●")
            checkbox.setFixedSize(24, 24)
            checkbox.setStyleSheet(f"""
                QPushButton {{
                    background-color: transparent;
                    border: 2px solid {"#e74c3c" if task.completed else "#bdc3c7"};
                    border-radius: 12px;
                    color: {"#e74c3c" if task.completed else "#bdc3c7"};
                }}
            """)
            checkbox.clicked.connect(lambda checked, t=task: self._toggle_task(t))
            layout.addWidget(checkbox)

            title_label = QLabel(task.title)
            if task.completed:
                title_label.setStyleSheet("color: #95a5a6; font-style: italic;")
            layout.addWidget(title_label, 1)

            pomodoro_label = QLabel(f"🍅 {task.pomodoros_completed}/{task.pomodoros_planned}")
            pomodoro_label.setStyleSheet("color: #7f8c8d; font-size: 12px;")
            layout.addWidget(pomodoro_label)

            layout.addStretch()
            self.task_list.addItem(item)
            self.task_list.setItemWidget(item, widget)

    def _toggle_task(self, task: Task):
        task.completed = not task.completed
        self.data_manager.update_task(task.id, completed=task.completed)
        self._refresh_task_list()

    def _on_task_double_clicked(self, item: QListWidgetItem):
        task_id = item.data(Qt.UserRole)
        task = self.data_manager.tasks.get(task_id)
        if task and not task.completed:
            self.current_task = task
            self.current_task_frame.show()
            self.current_task_label.setText(task.title)

    def _select_current_task(self):
        active_tasks = self.data_manager.get_active_tasks()
        if not active_tasks:
            QMessageBox.information(self, "提示", "没有可用的任务，请先添加任务。")
            return

        menu = QMenu(self)
        for task in active_tasks:
            action = QAction(f"{task.title} (🍅 {task.pomodoros_completed}/{task.pomodoros_planned})", self)
            action.triggered.connect(lambda checked, t=task: self._set_current_task(t))
            menu.addAction(action)
        menu.exec_(self.mapToGlobal(self.current_task_frame.pos()))

    def _set_current_task(self, task: Task):
        self.current_task = task
        self.current_task_label.setText(task.title)

    def _show_task_context_menu(self, position):
        item = self.task_list.itemAt(position)
        if not item:
            return

        menu = QMenu(self)
        task_id = item.data(Qt.UserRole)
        task = self.data_manager.tasks.get(task_id)

        delete_action = QAction("删除任务", self)
        delete_action.triggered.connect(lambda: self._delete_task(task_id))
        menu.addAction(delete_action)

        edit_action = QAction("编辑任务", self)
        edit_action.triggered.connect(lambda: self._edit_task(task_id))
        menu.addAction(edit_action)

        if not task.completed:
            set_current_action = QAction("设为当前任务", self)
            set_current_action.triggered.connect(lambda: self._set_current_task(task))
            menu.addAction(set_current_action)

        menu.exec_(self.task_list.mapToGlobal(position))

    def _delete_task(self, task_id: int):
        task = self.data_manager.tasks.get(task_id)
        if task:
            reply = QMessageBox.question(
                self, "确认删除", f"确定要删除任务「{task.title}」吗？"
            )
            if reply == QMessageBox.Yes:
                self.data_manager.delete_task(task_id)
                self._refresh_task_list()

    def _edit_task(self, task_id: int):
        task = self.data_manager.tasks.get(task_id)
        if task:
            dialog = AddTaskDialog(self)
            dialog.name_edit.setText(task.title)
            dialog.plan_spin.setValue(task.pomodoros_planned)
            if dialog.exec_() == QDialog.Accepted:
                title, planned = dialog.get_task_data()
                if title:
                    self.data_manager.update_task(task_id, title=title, pomodoros_planned=planned)
                    self._refresh_task_list()
                    if self.current_task and self.current_task.id == task_id:
                        self.current_task_label.setText(title)

    def _show_statistics(self):
        dialog = StatisticsDialog(self.data_manager, self)
        dialog.show()

    def _play_sound(self):
        try:
            # Windows 系统提示音
            winsound.MessageBeep(winsound.MB_ICONASTERISK)
        except Exception:
            pass

    def closeEvent(self, event):
        self.hide()
        event.ignore()


if __name__ == '__main__':
    import sys
    from PyQt5.QtWidgets import QApplication
    app = QApplication(sys.argv)
    window = PomodoroWindow()
    window.show()
    sys.exit(app.exec_())