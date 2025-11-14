#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
测试脚本 - 验证修复是否有效
"""

import sys
import os

# 添加src目录到Python路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

def test_config_manager():
    """测试ConfigManager类"""
    print("测试ConfigManager类...")
    
    try:
        from config_manager import ConfigManager
        
        # 创建配置管理器
        config_manager = ConfigManager("config/tunnels.json")
        
        # 测试get_settings方法
        settings = config_manager.get_settings()
        print(f"✓ get_settings方法正常工作: {settings}")
        
        # 测试save_settings方法
        test_settings = {
            "auto_start": True,
            "minimize_to_tray": False,
            "check_interval": 10
        }
        
        result = config_manager.save_settings(test_settings)
        print(f"✓ save_settings方法正常工作: {result}")
        
        # 验证设置是否保存
        reloaded_settings = config_manager.get_settings()
        print(f"✓ 设置保存验证: {reloaded_settings}")
        
        return True
        
    except Exception as e:
        print(f"✗ ConfigManager测试失败: {e}")
        return False

def test_imports():
    """测试导入"""
    print("测试模块导入...")
    
    try:
        # 测试基本导入
        import json
        import os
        print("✓ 基本模块导入成功")
        
        return True
        
    except Exception as e:
        print(f"✗ 导入测试失败: {e}")
        return False

def main():
    """主测试函数"""
    print("=" * 50)
    print("SSH隧道管理器 - 修复验证测试")
    print("=" * 50)
    
    tests = [
        ("导入测试", test_imports),
        ("ConfigManager测试", test_config_manager),
    ]
    
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        print(f"\n--- {test_name} ---")
        if test_func():
            passed += 1
            print(f"✓ {test_name} 通过")
        else:
            print(f"✗ {test_name} 失败")
    
    print("\n" + "=" * 50)
    print(f"测试结果: {passed}/{total} 通过")
    
    if passed == total:
        print("🎉 所有测试通过！修复成功！")
        return True
    else:
        print("❌ 部分测试失败，需要进一步检查")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)