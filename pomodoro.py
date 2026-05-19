#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""桌面番茄钟启动入口（完整版 PyQt5）"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "pomodoro"))

from main import main

if __name__ == "__main__":
    main()
