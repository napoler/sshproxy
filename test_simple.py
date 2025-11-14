#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
简化的Bug修复验证
"""

import sys
import os
from pathlib import Path

# 添加src目录到Python路径
project_root = Path(__file__).parent
src_path = project_root / "src"
sys.path.insert(0, str(src_path))

def test_basic_imports():
    """测试基本导入"""
    print("测试基本导入...")
    
    try:
        from src.ssh_tunnel import TunnelConfig, SSHTunnel, NetworkTester
        print("✓ ssh_tunnel 模块导入成功")
        
        from src.config_manager import ConfigManager
        print("✓ config_manager 模块导入成功")
        
        from src.gui_main import MainWindow
        print("✓ gui_main 模块导入成功")
        
        return True
    except Exception as e:
        print(f"✗ 导入失败: {e}")
        return False

def test_tunnel_config():
    """测试隧道配置"""
    print("\n测试隧道配置...")
    
    try:
        from src.ssh_tunnel import TunnelConfig
        
        # 测试有效配置
        config = TunnelConfig(
            name="test",
            ssh_host="127.0.0.1",
            ssh_port=22,
            ssh_username="test",
            local_port=9999,
            remote_port=22
        )
        print("✓ 有效配置创建成功")
        
        # 测试无效配置
        try:
            invalid_config = TunnelConfig(
                name="",
                ssh_host="",
                ssh_port=22,
                ssh_username="test",
                local_port=9999,
                remote_port=22
            )
            print("✗ 应该抛出异常")
            return False
        except ValueError:
            print("✓ 无效配置正确被拒绝")
        
        return True
    except Exception as e:
        print(f"✗ 配置测试失败: {e}")
        return False

def test_network_tester():
    """测试网络测试器"""
    print("\n测试网络测试器...")
    
    try:
        from src.ssh_tunnel import NetworkTester
        
        # 测试连接
        if NetworkTester.test_connection("httpbin.org", 80):
            print("✓ 网络连接测试通过")
        else:
            print("⚠ 网络连接失败（可能是网络问题）")
        
        # 测试ping
        avg_latency, packet_loss = NetworkTester.ping("8.8.8.8")
        print(f"✓ Ping测试: 延迟 {avg_latency:.2f}ms, 丢包率 {packet_loss:.1f}%")
        
        return True
    except Exception as e:
        print(f"✗ 网络测试失败: {e}")
        return False

def main():
    """主函数"""
    print("🔍 SSH隧道管理器 Bug修复验证")
    print("=" * 50)
    
    tests = [
        test_basic_imports,
        test_tunnel_config,
        test_network_tester
    ]
    
    passed = 0
    total = len(tests)
    
    for test in tests:
        if test():
            passed += 1
    
    print("=" * 50)
    print(f"📊 测试结果: {passed}/{total} 通过")
    
    if passed == total:
        print("🎉 所有基本测试通过！")
        return 0
    else:
        print("⚠️ 部分测试失败")
        return 1

if __name__ == "__main__":
    sys.exit(main())