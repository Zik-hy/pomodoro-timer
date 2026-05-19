# -*- coding: utf-8 -*-
"""配置常量"""

# 定时器时长（秒）
TIMER_DURATIONS = {
    'standard': 25 * 60,      # 标准番茄钟：25 分钟
    'short_break': 5 * 60,    # 短休息：5 分钟
    'long_break': 15 * 60     # 长休息：15 分钟
}

# 模式名称
MODE_NAMES = {
    'standard': '专注时间',
    'short_break': '短休息',
    'long_break': '长休息'
}

# 主题颜色
THEME_COLORS = {
    'primary': '#e74c3c',      # 主色调 - 红色
    'secondary': '#27ae60',    # 次要色 - 绿色
    'accent': '#3498db',       # 强调色 - 蓝色
    'background': '#ecf0f1',   # 背景色
    'surface': '#ffffff',      # 表面色
    'text': '#2c3e50',         # 文字颜色
    'text_secondary': '#7f8c8d' # 次要文字
}

# 样式表模板（不直接格式化，在使用时再替换）
STYLESHEET_TEMPLATE = '''
/* 全局样式 */
QMainWindow {
    background-color: %background%;
}

QWidget {
    font-family: "Microsoft YaHei UI", "Segoe UI", sans-serif;
    font-size: 14px;
    color: %text%;
    background-color: %background%;
}

/* 按钮样式 */
QPushButton {
    background-color: %primary%;
    color: white;
    border: none;
    border-radius: 8px;
    padding: 10px 20px;
    font-size: 14px;
    font-weight: bold;
}

QPushButton:hover {
    background-color: #c0392b;
}

QPushButton:pressed {
    background-color: #a93226;
}

QPushButton:disabled {
    background-color: #bdc3c7;
}

/* 主按钮特殊样式 */
QPushButton#mainButton {
    background-color: %primary%;
    padding: 15px 40px;
    font-size: 18px;
    border-radius: 12px;
}

/* 计时器按钮 */
QPushButton#timerButton {
    background-color: transparent;
    color: %primary%;
    border: 3px solid %primary%;
    border-radius: 50px;
    padding: 15px 50px;
    font-size: 20px;
    font-weight: bold;
}

QPushButton#timerButton:hover {
    background-color: %primary%;
    color: white;
}

QPushButton#timerButton.running {
    background-color: #e74c3c;
    color: white;
    border-color: #e74c3c;
}

/* 输入框样式 */
QLineEdit {
    background-color: %surface%;
    border: 2px solid #dfe6e9;
    border-radius: 8px;
    padding: 10px 15px;
    font-size: 14px;
}

QLineEdit:focus {
    border-color: %primary%;
}

/* 列表控件样式 */
QListWidget, QTreeWidget {
    background-color: %surface%;
    border: none;
    border-radius: 8px;
    outline: none;
}

QListWidgetItem, QTreeWidgetItem {
    height: 50px;
    padding: 10px;
    border-bottom: 1px solid #ecf0f1;
}

QListWidgetItem:selected, QTreeWidgetItem:selected {
    background-color: rgba(231, 76, 60, 0.1);
}

/* 标签样式 */
QLabel {
    background-color: transparent;
}

QLabel#titleLabel {
    font-size: 24px;
    font-weight: bold;
    color: %text%;
}

QLabel#timerDisplay {
    font-size: 72px;
    font-weight: bold;
    color: %text%;
    font-family: "Segoe UI Symbol", monospace;
}

QLabel#modeLabel {
    font-size: 18px;
    font-weight: bold;
    color: %primary%;
}

/* 滚动条样式 */
QScrollBar:vertical {
    width: 8px;
    background: #ecf0f1;
    border-radius: 4px;
}

QScrollBar::handle:vertical {
    background: #bdc3c7;
    border-radius: 4px;
    min-height: 30px;
}

QScrollBar::handle:vertical:hover {
    background: #95a5a6;
}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0px;
}

/* 对话框样式 */
QDialog {
    background-color: %surface%;
}

QDialogButtonBox {
    spacing: 10px;
}

/* 卡片容器样式 */
QFrame#card {
    background-color: %surface%;
    border-radius: 12px;
    padding: 20px;
}

/* 组合框样式 */
QComboBox {
    background-color: %surface%;
    border: 2px solid #dfe6e9;
    border-radius: 8px;
    padding: 8px 15px;
    font-size: 14px;
}

QComboBox:hover {
    border-color: %primary%;
}

QComboBox::drop-down {
    border: none;
    padding-right: 10px;
}

QComboBox QAbstractItemView {
    background-color: %surface%;
    border: 1px solid #dfe6e9;
    border-radius: 8px;
    selection-background-color: rgba(231, 76, 60, 0.1);
}
'''


def get_stylesheet(colors=None):
    """获取样式表，支持自定义颜色"""
    if colors is None:
        colors = THEME_COLORS
    stylesheet = STYLESHEET_TEMPLATE
    for key, value in colors.items():
        stylesheet = stylesheet.replace(f'%{key}%', value)
    return stylesheet


# 预生成的样式表（向后兼容）
STYLESHEET = get_stylesheet()
