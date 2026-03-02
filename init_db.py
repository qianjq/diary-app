#!/usr/bin/env python3
"""初始化数据库"""
from models import init_db

if __name__ == '__main__':
    init_db()
    print("数据库初始化完成！")