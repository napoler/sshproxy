#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
启动单个隧道进行测试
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

from src.ssh_tunnel import TunnelConfig, SSHTunnel, TunnelStatus


def tunnel_status_callback(name, status, error_msg=""):
    """隧道状态回调"""
    print(f"[{time.strftime('%H:%M:%S')}] 隧道 '{name}' 状态变更: {status.value}")
    if error_msg:
        print(f"  错误信息: {error_msg}")


def main():
    """主函数"""
    print("=" * 60)
    print("SSH隧道启动测试")
    print("=" * 60)
    
    # 从配置文件加载隧道配置
    import json
    with open("config/tunnels.json", "r", encoding="utf-8") as f:
        config_data = json.load(f)
    
    tunnel_configs = []
    for tunnel_data in config_data["tunnels"]:
        try:
            # 设置默认值以兼容旧配置
            tunnel_data.setdefault("tunnel_type", "local")
            tunnel_data.setdefault("socks5_bind_address", "127.0.0.1")
            
            tunnel_config = TunnelConfig(**tunnel_data)
            tunnel_configs.append(tunnel_config)
        except Exception as e:
            print(f"加载隧道配置失败: {tunnel_data.get('name', '未知')}, 错误: {e}")
    
    if not tunnel_configs:
        print("没有找到隧道配置")
        return
    
    # 启动第一个隧道
    tunnel_config = tunnel_configs[0]
    print(f"启动隧道: {tunnel_config.name}")
    print(f"  SSH主机: {tunnel_config.ssh_host}:{tunnel_config.ssh_port}")
    print(f"  本地地址: {tunnel_config.local_host}:{tunnel_config.local_port}")
    print(f"  隧道类型: {tunnel_config.tunnel_type}")
    
    if tunnel_config.tunnel_type == "socks5":
        print(f"  SOCKS5绑定: {tunnel_config.socks5_bind_address}:{tunnel_config.local_port}")
    else:
        print(f"  远程地址: {tunnel_config.remote_host}:{tunnel_config.remote_port}")
    
    print()
    
    # 创建隧道
    tunnel = SSHTunnel(tunnel_config, tunnel_status_callback)
    
    try:
        # 启动隧道
        print("正在启动隧道...")
        success = tunnel.start()
        
        if success:
            print("✓ 隧道启动成功")
            
            # 等待连接建立
            print("等待连接建立...")
            time.sleep(5)
            
            # 检查状态
            status = tunnel.status
            print(f"当前状态: {status.value}")
            
            if status == TunnelStatus.CONNECTED:
                print("✓ 隧道连接成功")
                
                # 检查端口
                from src.ssh_tunnel import NetworkTester
                if NetworkTester.test_connection(tunnel_config.local_host, tunnel_config.local_port):
                    print(f"✓ 端口 {tunnel_config.local_port} 正在监听")
                else:
                    print(f"✗ 端口 {tunnel_config.local_port} 未监听")
                
                # 如果是SOCKS5，进行简单测试
                if tunnel_config.tunnel_type == "socks5":
                    print("测试SOCKS5代理...")
                    import socket
                    
                    try:
                        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                        sock.settimeout(5)
                        sock.connect((tunnel_config.local_host, tunnel_config.local_port))
                        
                        # SOCKS5握手
                        sock.send(b'\x05\x01\x00')
                        response = sock.recv(2)
                        
                        if len(response) == 2 and response[0] == 5 and response[1] == 0:
                            print("✓ SOCKS5握手成功")
                        else:
                            print(f"✗ SOCKS5握手失败: {response}")
                        
                        sock.close()
                    except Exception as e:
                        print(f"✗ SOCKS5测试失败: {e}")
                
                # 保持运行
                print("\n隧道运行中，按Ctrl+C停止...")
                while True:
                    time.sleep(1)
                    
            else:
                print(f"✗ 隧道连接失败: {status.value}")
                if tunnel.error_message:
                    print(f"错误信息: {tunnel.error_message}")
        else:
            print("✗ 隧道启动失败")
            if tunnel.error_message:
                print(f"错误信息: {tunnel.error_message}")
    
    except KeyboardInterrupt:
        print("\n收到中断信号，停止隧道...")
    except Exception as e:
        print(f"✗ 测试失败: {e}")
    finally:
        # 停止隧道
        print("停止隧道...")
        tunnel.stop()
        print("隧道已停止")


if __name__ == "__main__":
    main()