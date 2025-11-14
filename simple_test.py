#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
简单测试 - 验证ConfigManager修复
"""

import sys
import os

# 添加src目录到Python路径
project_root = os.path.dirname(__file__)
src_path = os.path.join(project_root, 'src')
sys.path.insert(0, src_path)

def main():
    print("测试ConfigManager修复...")
    
    try:
        # 直接测试ConfigManager
        from config_manager import ConfigManager
        
        # 创建实例
        config_manager = ConfigManager("config/tunnels.json")
        
        # 测试get_settings方法
        settings = config_manager.get_settings()
        print(f"✓ get_settings方法正常工作")
        print(f"  设置内容: {settings}")
        
        # 测试save_settings方法
        test_settings = settings.copy()
        test_settings["test"] = True
        result = config_manager.save_settings(test_settings)
        print(f"✓ save_settings方法正常工作: {result}")
        
        print("🎉 ConfigManager修复验证成功！")
        return True
        
    except Exception as e:
        print(f"✗ 测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)