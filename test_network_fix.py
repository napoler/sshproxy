#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
测试修复后的ping功能
"""

import sys
import os
from pathlib import Path

# 添加src目录到Python路径
project_root = Path(__file__).parent
src_path = project_root / "src"
sys.path.insert(0, str(src_path))

from src.ssh_tunnel import NetworkTester

def test_ping():
    """测试ping功能"""
    print("测试ping功能...")
    
    # 测试一个已知的地址
    avg_latency, packet_loss = NetworkTester.ping("8.8.8.8")
    print(f"8.8.8.8 - 平均延迟: {avg_latency:.2f}ms, 丢包率: {packet_loss:.1f}%")
    
    # 测试另一个地址
    avg_latency, packet_loss = NetworkTester.ping("1.1.1.1")
    print(f"1.1.1.1 - 平均延迟: {avg_latency:.2f}ms, 丢包率: {packet_loss:.1f}%")

def test_connection():
    """测试连接功能"""
    print("\n测试连接功能...")
    
    # 测试一些常见的连接
    test_cases = [
        ("www.google.com", 80),
        ("httpbin.org", 80),
        ("8.8.8.8", 53),
        ("127.0.0.1", 22)
    ]
    
    for host, port in test_cases:
        if NetworkTester.test_connection(host, port):
            print(f"✓ {host}:{port} 连接正常")
        else:
            print(f"✗ {host}:{port} 连接失败")

if __name__ == "__main__":
    test_ping()
    test_connection()