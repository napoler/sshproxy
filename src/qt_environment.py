#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Qt环境设置模块
用于设置正确的Qt环境变量，避免OpenGL相关警告
"""

import os
import sys
import platform
import logging

logger = logging.getLogger('sshproxy.qt')


def setup_qt_environment():
    """设置Qt运行环境，解决OpenGL警告问题"""
    
    # 获取操作系统信息
    system = platform.system().lower()
    
    # 基础环境变量设置
    qt_env_vars = {
        # 强制使用软件渲染
        "QT_OPENGL": "software",
        "QT_XCB_FORCE_SOFTWARE_OPENGL": "1",
        "LIBGL_ALWAYS_SOFTWARE": "1",
        
        # 禁用一些可能引起警告的功能
        "QT_XCB_NO_MITSHM": "1",
        "QT_XCB_NO_XI2": "1",
        "QT_XCB_NO_XRANDR": "1",
        
        # 设置缩放和DPI
        "QT_AUTO_SCREEN_SCALE_FACTOR": "1",
        "QT_SCALE_FACTOR": "1",
        
        # 禁用不必要的功能
        "QT_DISABLE_DEPRECATED": "1",
        "QT_ENABLE_FREETYPE": "1",
    }
    
    # Linux特定设置
    if system == "linux":
        qt_env_vars.update({
            "QT_QPA_PLATFORM": "xcb",
            "QT_XKB_CONFIG_ROOT": "/usr/share/X11/xkb",
            "XCURSOR_THEME": "default",
        })
    
    # Windows特定设置
    elif system == "windows":
        qt_env_vars.update({
            "QT_QPA_PLATFORM": "windows",
            "QT_ANGLE_PLATFORM": "d3d9",
        })
    
    # macOS特定设置
    elif system == "darwin":
        qt_env_vars.update({
            "QT_QPA_PLATFORM": "cocoa",
        })
    
    # 应用环境变量
    for key, value in qt_env_vars.items():
        os.environ[key] = value
    
    # 设置Qt应用程序属性
    try:
        from PyQt5.QtWidgets import QApplication
        from PyQt5.QtCore import Qt
        
        # 如果还没有QApplication实例，创建一个临时的来设置属性
        if not QApplication.instance():
            app = QApplication([])
            # 设置应用程序属性
            app.setAttribute(Qt.AA_DisableWindowContextHelpButton, True)
            app.setAttribute(Qt.AA_UseHighDpiPixmaps, True)
            app.setAttribute(Qt.AA_EnableHighDpiScaling, True)
            app.setAttribute(Qt.AA_Use96Dpi, True)
            
            # 禁用一些可能导致警告的功能
            app.setAttribute(Qt.AA_DisableWindowContextHelpButton, True)
            app.setAttribute(Qt.AA_DontCreateNativeWidgetSiblings, True)
            
            # 设置桌面服务感知为False
            app.setDesktopSettingsAware(False)
            
            # 清理临时应用
            app.quit()
            
    except ImportError:
        pass
    except Exception as e:
        logger.warning(f"设置Qt环境时出现警告: {e}")
    
    return qt_env_vars


def suppress_qt_warnings():
    """抑制Qt相关的警告输出"""
    
    # 重定向标准错误输出，过滤OpenGL警告
    import io
    import contextlib
    
    class WarningFilter:
        def __init__(self):
            self.original_stderr = sys.stderr
            self.buffer = io.StringIO()
            
        def __enter__(self):
            sys.stderr = self
            return self
            
        def __exit__(self, exc_type, exc_val, exc_tb):
            sys.stderr = self.original_stderr
            
        def write(self, text):
            # 过滤掉OpenGL相关的警告
            if any(keyword in text.lower() for keyword in [
                "qt.glx", "opengl", "glx", "fbconfig", "qglx",
                "failed to find", "matching", "surface format"
            ]):
                return  # 不输出这些警告
            else:
                self.original_stderr.write(text)
                
        def flush(self):
            self.original_stderr.flush()
    
    return WarningFilter


def setup_environment():
    """完整的环境设置"""
    print("[INFO] 设置Qt运行环境...")
    
    # 设置Qt环境变量
    env_vars = setup_qt_environment()
    logger.info(f"设置了 {len(env_vars)} 个环境变量")
    
    # 返回警告过滤器
    return suppress_qt_warnings()


if __name__ == "__main__":
    # 测试环境设置
    setup_environment()
    print("Qt环境设置完成")