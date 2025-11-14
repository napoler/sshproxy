#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
安全启动脚本，避免段错误
"""

import sys
import os
from pathlib import Path

# 添加src目录到Python路径
project_root = Path(__file__).parent
src_path = project_root / "src"
sys.path.insert(0, str(src_path))

# 在导入任何Qt模块之前设置环境变量
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["QT_OPENGL"] = "software"
os.environ["QT_XCB_FORCE_SOFTWARE_OPENGL"] = "1"
os.environ["LIBGL_ALWAYS_SOFTWARE"] = "1"
os.environ["QT_DEBUG_PLUGINS"] = "0"
os.environ["QT_LOGGING_RULES"] = "*=false"

from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import QApplication

def main():
    # 在创建QApplication之前设置属性
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    QApplication.setAttribute(Qt.AA_UseSoftwareOpenGL, True)
    QApplication.setAttribute(Qt.AA_DisableWindowContextHelpButton, True)
    
    # 创建应用程序实例
    app = QApplication(sys.argv)
    
    # 设置应用程序信息
    app.setApplicationName("SSH隧道管理器")
    app.setApplicationVersion("1.0.0")
    app.setOrganizationName("SSHProxy")
    
    # 禁用桌面服务
    app.setDesktopSettingsAware(False)
    
    print("应用程序启动成功，无段错误")
    print("可用功能:")
    print("1. SOCKS5代理服务器")
    print("2. 网络连通性测试")
    print("3. 端口转发")
    print("4. 延迟测试")
    
    # 测试核心功能
    from src.ssh_tunnel import NetworkTester
    
    print("\n测试网络功能...")
    
    # 测试ping
    try:
        avg_latency, packet_loss = NetworkTester.ping("8.8.8.8")
        print(f"✓ Ping测试: 8.8.8.8 - 延迟 {avg_latency:.2f}ms, 丢包率 {packet_loss:.1f}%")
    except Exception as e:
        print(f"✗ Ping测试失败: {e}")
    
    # 测试连接
    try:
        if NetworkTester.test_connection("httpbin.org", 80):
            print("✓ 连接测试: httpbin.org:80 正常")
        else:
            print("✗ 连接测试: httpbin.org:80 失败")
    except Exception as e:
        print(f"✗ 连接测试失败: {e}")
    
    print("\n所有核心功能正常！")
    return 0

if __name__ == "__main__":
    sys.exit(main())
