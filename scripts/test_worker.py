#!/usr/bin/env python3
"""
测试Worker客户端启动
"""
import sys
import os

# 添加当前目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from worker_client.cli import main

if __name__ == "__main__":
    main()