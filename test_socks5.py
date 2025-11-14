#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
SOCKS5代理测试脚本
用于诊断SOCKS5代理连接问题
"""

import sys
import os
import time
import socket
import threading
from pathlib import Path

# 添加src目录到Python路径
project_root = Path(__file__).parent
src_path = project_root / "src"
sys.path.insert(0, str(src_path))

from src.ssh_tunnel import TunnelConfig, SSHTunnel, NetworkTester


def test_socks5_manual():
    """手动测试SOCKS5代理连接"""
    print("=" * 50)
    print("测试SOCKS5代理连接")
    print("=" * 50)
    
    # 测试连接到本地SOCKS5代理
    proxy_host = "127.0.0.1"
    proxy_port = 1090  # 用户报告的端口
    
    print(f"1. 测试SOCKS5代理端口 {proxy_port} 是否监听...")
    
    # 检查端口是否监听
    if NetworkTester.test_connection(proxy_host, proxy_port):
        print(f"✓ 端口 {proxy_port} 正在监听")
    else:
        print(f"✗ 端口 {proxy_port} 未监听")
        print("  可能的原因:")
        print("  - SOCKS5代理服务器未启动")
        print("  - 端口被其他程序占用")
        print("  - 绑定地址配置错误")
        return False
    
    print(f"\n2. 测试SOCKS5握手...")
    
    try:
        # 创建socket连接到SOCKS5代理
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(5)
        sock.connect((proxy_host, proxy_port))
        
        # SOCKS5握手
        sock.send(b'\x05\x01\x00')  # 版本5，1个方法，无认证
        
        response = sock.recv(2)
        if len(response) == 2 and response[0] == 5 and response[1] == 0:
            print("✓ SOCKS5握手成功")
        else:
            print(f"✗ SOCKS5握手失败: {response}")
            sock.close()
            return False
        
        # 发送CONNECT请求
        connect_request = b'\x05\x01\x00\x03\x0bwww.google.com\x00\x50'
        sock.send(connect_request)
        
        response = sock.recv(10)
        if len(response) >= 2 and response[0] == 5 and response[1] == 0:
            print("✓ SOCKS5连接请求成功")
        else:
            print(f"✗ SOCKS5连接请求失败: {response}")
            sock.close()
            return False
        
        sock.close()
        return True
        
    except Exception as e:
        print(f"✗ SOCKS5测试失败: {e}")
        return False


def test_socks5_with_curl():
    """使用curl测试SOCKS5代理"""
    print("\n" + "=" * 50)
    print("使用curl测试SOCKS5代理")
    print("=" * 50)
    
    import subprocess
    
    proxy_host = "127.0.0.1"
    proxy_port = 1090
    
    cmd = [
        "curl", "-v", "--socks5", f"{proxy_host}:{proxy_port}",
        "--max-time", "10", "http://www.google.com"
    ]
    
    print(f"执行命令: {' '.join(cmd)}")
    
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=15)
        
        if result.returncode == 0:
            print("✓ curl测试成功")
            print("响应内容:", result.stdout[:200])
        else:
            print("✗ curl测试失败")
            print("错误输出:", result.stderr)
            
    except subprocess.TimeoutExpired:
        print("✗ curl测试超时")
    except Exception as e:
        print(f"✗ curl测试异常: {e}")


def test_network_connectivity():
    """测试网络连通性"""
    print("\n" + "=" * 50)
    print("测试网络连通性")
    print("=" * 50)
    
    # 测试基本网络连通性
    test_hosts = [
        ("www.google.com", 80),
        ("httpbin.org", 80),
        ("8.8.8.8", 53)
    ]
    
    for host, port in test_hosts:
        if NetworkTester.test_connection(host, port):
            print(f"✓ {host}:{port} 连接正常")
        else:
            print(f"✗ {host}:{port} 连接失败")
    
    # 测试ping延迟
    avg_latency, packet_loss = NetworkTester.ping("www.google.com")
    print(f"\n网络延迟测试:")
    print(f"  平均延迟: {avg_latency:.2f}ms")
    print(f"  丢包率: {packet_loss:.1f}%")


def main():
    """主函数"""
    print("SOCKS5代理诊断工具")
    print("时间:", time.strftime("%Y-%m-%d %H:%M:%S"))
    
    # 测试基本网络连通性
    test_network_connectivity()
    
    # 测试SOCKS5代理
    socks5_ok = test_socks5_manual()
    
    # 如果SOCKS5基本功能正常，使用curl测试
    if socks5_ok:
        test_socks5_with_curl()
    
    print("\n" + "=" * 50)
    print("诊断完成")
    print("=" * 50)
    
    if not socks5_ok:
        print("\n建议检查:")
        print("1. 确认SSH隧道已成功建立")
        print("2. 确认SOCKS5代理服务器已启动")
        print("3. 检查防火墙设置")
        print("4. 查看应用程序日志")


if __name__ == "__main__":
    main()