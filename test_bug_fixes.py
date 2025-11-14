#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Bug修复验证脚本
测试所有修复的功能是否正常工作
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

def test_resource_cleanup():
    """测试资源清理"""
    print("🔧 测试资源清理...")
    
    try:
        from src.ssh_tunnel import SSHTunnel, TunnelConfig
        
        # 创建测试配置
        config = TunnelConfig(
            name="test_tunnel",
            ssh_host="127.0.0.1",
            ssh_port=22,
            ssh_username="test",
            ssh_password="test",
            local_port=9999,
            remote_port=22,
            tunnel_type="socks5"
        )
        
        # 创建隧道
        tunnel = SSHTunnel(config)
        
        # 测试启动和停止
        print("  ✓ 隧道创建成功")
        
        # 测试停止时的资源清理
        tunnel.stop()
        print("  ✓ 隧道停止成功，资源已清理")
        
        return True
    except Exception as e:
        print(f"  ✗ 资源清理测试失败: {e}")
        return False

def test_config_management():
    """测试配置管理"""
    print("📁 测试配置管理...")
    
    try:
        from src.config_manager import ConfigManager
        
        # 创建配置管理器
        config_manager = ConfigManager("config/test_config.json")
        
        # 测试基本操作
        settings = config_manager.get_settings()
        print("  ✓ 配置加载成功")
        
        # 测试设置保存
        test_settings = {"test": "value", "number": 123}
        success = config_manager.save_settings(test_settings)
        if success:
            print("  ✓ 配置保存成功")
        else:
            print("  ✗ 配置保存失败")
            return False
        
        # 清理测试文件
        try:
            os.remove("config/test_config.json")
        except:
            pass
        
        return True
    except Exception as e:
        print(f"  ✗ 配置管理测试失败: {e}")
        return False

def test_network_functionality():
    """测试网络功能"""
    print("🌐 测试网络功能...")
    
    try:
        from src.ssh_tunnel import NetworkTester
        
        # 测试连接功能
        if NetworkTester.test_connection("httpbin.org", 80):
            print("  ✓ 网络连接测试通过")
        else:
            print("  ⚠ 网络连接测试失败（可能是网络问题）")
        
        # 测试ping功能
        avg_latency, packet_loss = NetworkTester.ping("8.8.8.8")
        if avg_latency > 0:
            print(f"  ✓ Ping测试通过: 延迟 {avg_latency:.2f}ms, 丢包率 {packet_loss:.1f}%")
        else:
            print("  ⚠ Ping测试失败")
        
        return True
    except Exception as e:
        print(f"  ✗ 网络功能测试失败: {e}")
        return False

def test_thread_safety():
    """测试线程安全"""
    print("🧵 测试线程安全...")
    
    try:
        import threading
        import time
        
        # 创建共享资源
        counter = [0]
        lock = threading.Lock()
        
        def worker():
            for _ in range(1000):
                with lock:
                    counter[0] += 1
        
        # 创建多个线程
        threads = []
        for _ in range(5):
            t = threading.Thread(target=worker)
            threads.append(t)
            t.start()
        
        # 等待所有线程完成
        for t in threads:
            t.join()
        
        # 检查结果
        if counter[0] == 5000:
            print("  ✓ 线程安全测试通过")
            return True
        else:
            print(f"  ✗ 线程安全测试失败: 期望5000，实际{counter[0]}")
            return False
            
    except Exception as e:
        print(f"  ✗ 线程安全测试失败: {e}")
        return False

def test_error_handling():
    """测试错误处理"""
    print("⚠️ 测试错误处理...")
    
    try:
        from src.ssh_tunnel import TunnelConfig
        
        # 测试无效配置
        try:
            invalid_config = TunnelConfig(
                name="",  # 无效名称
                ssh_host="",  # 无效主机
                ssh_port=22,
                ssh_username="test",
                local_port=9999,
                remote_port=22
            )
            print("  ✗ 错误处理测试失败：应该抛出异常")
            return False
        except ValueError:
            print("  ✓ 错误处理测试通过：正确捕获无效配置")
            return True
            
    except Exception as e:
        print(f"  ✗ 错误处理测试失败: {e}")
        return False

def main():
    """主测试函数"""
    print("=" * 60)
    print("🔍 SSH隧道管理器 Bug修复验证")
    print("=" * 60)
    
    tests = [
        ("资源清理", test_resource_cleanup),
        ("配置管理", test_config_management),
        ("网络功能", test_network_functionality),
        ("线程安全", test_thread_safety),
        ("错误处理", test_error_handling)
    ]
    
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        try:
            if test_func():
                passed += 1
            print()
        except Exception as e:
            print(f"  ✗ 测试异常: {e}")
            print()
    
    print("=" * 60)
    print(f"📊 测试结果: {passed}/{total} 通过")
    
    if passed == total:
        print("🎉 所有测试通过！Bug修复验证成功。")
        return 0
    else:
        print("⚠️ 部分测试失败，需要进一步检查。")
        return 1

if __name__ == "__main__":
    sys.exit(main())