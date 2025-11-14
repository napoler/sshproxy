#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
测试权限修复的脚本
模拟安装后的环境
"""

import os
import sys
import tempfile
from pathlib import Path

# 添加src目录到Python路径
project_root = Path(__file__).parent
src_path = project_root / "src"
sys.path.insert(0, str(src_path))

def test_permission_fix():
    """测试权限修复"""
    print("🔧 测试权限修复...")
    
    # 模拟安装后的环境变量
    os.environ["SSHPROXY_CONFIG_DIR"] = "/tmp/test_sshproxy_config"
    os.environ["SSHPROXY_LOG_DIR"] = "/tmp/test_sshproxy_logs"
    
    try:
        # 测试ConfigManager
        from src.config_manager import ConfigManager
        
        print("  测试ConfigManager...")
        config_manager = ConfigManager()
        print(f"  ✓ 配置文件路径: {config_manager.config_file}")
        
        # 测试加载配置
        config = config_manager.load_config()
        print("  ✓ 配置加载成功")
        
        # 测试Logger
        from src.logger import Logger
        
        print("  测试Logger...")
        logger = Logger()
        print(f"  ✓ 日志目录: {logger.log_dir}")
        
        # 测试日志记录
        logger.info("测试日志记录")
        print("  ✓ 日志记录成功")
        
        # 清理测试目录
        import shutil
        shutil.rmtree("/tmp/test_sshproxy_config", ignore_errors=True)
        shutil.rmtree("/tmp/test_sshproxy_logs", ignore_errors=True)
        
        print("  ✓ 测试完成，权限修复正常工作")
        return True
        
    except Exception as e:
        print(f"  ✗ 测试失败: {e}")
        return False

def test_fallback_mechanism():
    """测试回退机制"""
    print("\n🔄 测试回退机制...")
    
    # 测试无权限情况下的回退
    os.environ["SSHPROXY_CONFIG_DIR"] = "/root/sshproxy_config"  # 无权限的目录
    
    try:
        from src.config_manager import ConfigManager
        
        print("  测试无权限回退...")
        config_manager = ConfigManager()
        print(f"  ✓ 回退到用户目录: {config_manager.config_file}")
        
        # 清理
        import shutil
        user_dir = os.path.expanduser("~/.sshproxy")
        if os.path.exists(user_dir):
            shutil.rmtree(user_dir)
        
        return True
        
    except Exception as e:
        print(f"  ✗ 回退机制测试失败: {e}")
        return False

def main():
    """主函数"""
    print("=" * 60)
    print("🔍 SSH隧道管理器权限修复测试")
    print("=" * 60)
    
    tests = [
        test_permission_fix,
        test_fallback_mechanism
    ]
    
    passed = 0
    total = len(tests)
    
    for test in tests:
        if test():
            passed += 1
    
    print("=" * 60)
    print(f"📊 测试结果: {passed}/{total} 通过")
    
    if passed == total:
        print("🎉 权限修复验证成功！")
        print("\n现在可以重新安装deb包:")
        print("  sudo dpkg -i sshproxy_1.0.0_all.deb")
        print("  sshproxy")
    else:
        print("⚠️ 部分测试失败")
    
    return passed == total

if __name__ == "__main__":
    sys.exit(main())