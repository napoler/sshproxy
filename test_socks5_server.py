#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
简单的SOCKS5服务器测试
"""

import sys
import os
import time
import threading
from pathlib import Path

# 添加src目录到Python路径
project_root = Path(__file__).parent
src_path = project_root / "src"
sys.path.insert(0, str(src_path))

from src.ssh_tunnel import SOCKS5Server
import paramiko


class MockSSHTransport:
    """模拟SSH传输对象用于测试"""
    def __init__(self):
        self.connected = True
    
    def open_channel(self, channel_type, dest, src):
        """模拟打开通道"""
        if channel_type == 'direct-tcpip':
            return MockSSHChannel(dest)
        return None
    
    def is_active(self):
        return self.connected


class MockSSHChannel(paramiko.Channel):
    """模拟SSH通道"""
    def __init__(self, dest):
        self.dest = dest
        self.connected = True
        self.data_buffer = b""
    
    def send(self, data):
        """模拟发送数据"""
        # 简单的HTTP响应
        if b"GET" in data:
            response = b"HTTP/1.1 200 OK\r\nContent-Length: 13\r\n\r\nHello, World!"
            self.data_buffer = response
        return len(data)
    
    def recv(self, size):
        """模拟接收数据"""
        if self.data_buffer:
            data = self.data_buffer[:size]
            self.data_buffer = self.data_buffer[size:]
            return data
        return b""
    
    def close(self):
        """关闭通道"""
        self.connected = False


def test_socks5_server():
    """测试SOCKS5服务器"""
    print("=" * 50)
    print("测试SOCKS5服务器")
    print("=" * 50)
    
    # 创建模拟SSH传输
    mock_transport = MockSSHTransport()
    
    # 创建SOCKS5服务器
    socks5_server = SOCKS5Server("127.0.0.1", 1090, mock_transport)
    
    try:
        # 启动服务器
        print("启动SOCKS5服务器...")
        if socks5_server.start():
            print("✓ SOCKS5服务器启动成功")
            
            # 等待服务器启动
            time.sleep(2)
            
            # 测试连接
            import socket
            try:
                sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                sock.settimeout(5)
                result = sock.connect_ex(("127.0.0.1", 1090))
                sock.close()
                
                if result == 0:
                    print("✓ 端口1090正在监听")
                else:
                    print("✗ 端口1090未监听")
                    
            except Exception as e:
                print(f"✗ 连接测试失败: {e}")
            
            # 保持运行一段时间
            print("服务器运行中，按Ctrl+C停止...")
            time.sleep(30)
            
        else:
            print("✗ SOCKS5服务器启动失败")
            
    except KeyboardInterrupt:
        print("\n收到中断信号，停止服务器...")
    except Exception as e:
        print(f"✗ 测试失败: {e}")
    finally:
        # 停止服务器
        print("停止SOCKS5服务器...")
        socks5_server.stop()
        print("服务器已停止")


if __name__ == "__main__":
    test_socks5_server()