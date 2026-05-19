#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""桌面番茄钟应用程序"""

import sys
from PyQt5.QtWidgets import QApplication

from app_window import PomodoroWindow


def main():
    """主函数"""
    app = QApplication(sys.argv)
    app.setApplicationName("番茄时钟")
    app.setOrganizationName("Pomodoro")

    # 设置应用样式
    app.setStyle('Fusion')

    # 创建主窗口
    window = PomodoroWindow()
    window.show()

    sys.exit(app.exec_())


if __name__ == '__main__':
    main()
