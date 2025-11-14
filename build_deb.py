#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
SSH隧道管理器打包脚本
生成deb包用于Ubuntu/Debian系统
"""

import os
import sys
import subprocess
import shutil
from pathlib import Path

def run_command(cmd, check=True):
    """运行命令"""
    print(f"执行: {cmd}")
    try:
        result = subprocess.run(cmd, shell=True, check=check, capture_output=True, text=True)
        if result.stdout:
            print(result.stdout)
        return result
    except subprocess.CalledProcessError as e:
        print(f"命令执行失败: {e}")
        if e.stderr:
            print(f"错误信息: {e.stderr}")
        if check:
            sys.exit(1)
        return e

def create_debian_structure():
    """创建debian打包目录结构"""
    print("创建debian目录结构...")
    
    # 创建debian目录
    debian_dirs = [
        "debian/sshproxy",
        "debian/sshproxy/usr/bin",
        "debian/sshproxy/usr/share/applications",
        "debian/sshproxy/usr/share/icons/hicolor/256x256/apps",
        "debian/sshproxy/usr/share/doc/sshproxy",
        "debian/sshproxy/etc/sshproxy",
        "debian/sshproxy/var/log/sshproxy",
        "debian/sshproxy/DEBIAN"
    ]
    
    for dir_path in debian_dirs:
        Path(dir_path).mkdir(parents=True, exist_ok=True)
        print(f"  ✓ 创建目录: {dir_path}")

def create_control_file():
    """创建DEBIAN/control文件"""
    print("创建control文件...")
    
    control_content = """Package: sshproxy
Version: 1.0.0
Section: net
Priority: optional
Architecture: all
Depends: python3 (>= 3.7), python3-pyqt5, python3-paramiko, python3-psutil, python3-cryptography
Maintainer: SSH Proxy Team <sshproxy@example.com>
Description: SSH隧道管理器
 一个功能强大的SSH隧道和SOCKS5代理管理工具
 .
 特性:
  • 图形化界面管理SSH隧道
  • 支持本地端口转发和SOCKS5代理
  • 网络连通性测试和延迟监控
  • 端口占用检测和自动解决
  • 配置导入导出功能
Homepage: https://github.com/napoler/sshproxy
"""
    
    with open("debian/sshproxy/DEBIAN/control", "w", encoding="utf-8") as f:
        f.write(control_content)
    
    print("  ✓ control文件创建完成")

def create_postinst_script():
    """创建安装后脚本"""
    print("创建postinst脚本...")
    
    postinst_content = """#!/bin/bash
set -e

# 创建配置目录
mkdir -p /etc/sshproxy
mkdir -p /var/log/sshproxy

# 设置权限
chmod 755 /etc/sshproxy
chmod 755 /var/log/sshproxy

# 创建默认配置文件
if [ ! -f /etc/sshproxy/tunnels.json ]; then
    cat > /etc/sshproxy/tunnels.json << 'EOF'
{
  "tunnels": [],
  "settings": {
    "auto_start": false,
    "minimize_to_tray": true,
    "check_interval": 5
  }
}
EOF
    chmod 644 /etc/sshproxy/tunnels.json
fi

# 更新桌面数据库
update-desktop-database -q /usr/share/applications || true

# 更新图标缓存
gtk-update-icon-cache -q -t -f /usr/share/icons/hicolor || true

echo "SSH隧道管理器安装完成！"
echo "使用 'sshproxy' 命令启动应用"
"""
    
    with open("debian/sshproxy/DEBIAN/postinst", "w", encoding="utf-8") as f:
        f.write(postinst_content)
    
    # 设置执行权限
    os.chmod("debian/sshproxy/DEBIAN/postinst", 0o755)
    print("  ✓ postinst脚本创建完成")

def create_postrm_script():
    """创建卸载后脚本"""
    print("创建postrm脚本...")
    
    postrm_content = """#!/bin/bash
set -e

if [ "$1" = "purge" ]; then
    # 删除配置文件
    rm -rf /etc/sshproxy || true
    rm -rf /var/log/sshproxy || true
    
    # 删除用户
    if getent passwd sshproxy >/dev/null 2>&1; then
        deluser --system sshproxy || true
    fi
fi

# 更新桌面数据库
update-desktop-database -q /usr/share/applications || true

# 更新图标缓存
gtk-update-icon-cache -q -t -f /usr/share/icons/hicolor || true

echo "SSH隧道管理器卸载完成"
"""
    
    with open("debian/sshproxy/DEBIAN/postrm", "w", encoding="utf-8") as f:
        f.write(postrm_content)
    
    # 设置执行权限
    os.chmod("debian/sshproxy/DEBIAN/postrm", 0o755)
    print("  ✓ postrm脚本创建完成")

def create_desktop_file():
    """创建桌面文件"""
    print("创建desktop文件...")
    
    desktop_content = """[Desktop Entry]
Version=1.0
Type=Application
Name=SSH隧道管理器
Name[en]=SSH Tunnel Manager
Comment=管理SSH隧道和SOCKS5代理
Comment[en]=Manage SSH tunnels and SOCKS5 proxy
Exec=sshproxy
Icon=sshproxy
Terminal=false
Categories=Network;RemoteAccess;
Keywords=ssh;tunnel;proxy;socks5;network;
StartupNotify=true
"""
    
    with open("debian/sshproxy/usr/share/applications/sshproxy.desktop", "w", encoding="utf-8") as f:
        f.write(desktop_content)
    
    print("  ✓ desktop文件创建完成")

def create_launcher_script():
    """创建启动脚本"""
    print("创建启动脚本...")
    
    launcher_content = """#!/bin/bash
# SSH隧道管理器启动脚本

# 设置环境变量以避免OpenGL问题
export QT_OPENGL="software"
export QT_XCB_FORCE_SOFTWARE_OPENGL="1"
export LIBGL_ALWAYS_SOFTWARE="1"

# 设置配置目录
export SSHPROXY_CONFIG_DIR="/etc/sshproxy"
export SSHPROXY_LOG_DIR="/var/log/sshproxy"

# 启动应用
python3 /usr/bin/sshproxy_app.py "$@"
"""
    
    with open("debian/sshproxy/usr/bin/sshproxy", "w", encoding="utf-8") as f:
        f.write(launcher_content)
    
    # 设置执行权限
    os.chmod("debian/sshproxy/usr/bin/sshproxy", 0o755)
    print("  ✓ 启动脚本创建完成")

def copy_application_files():
    """复制应用文件"""
    print("复制应用文件...")
    
    # 复制主程序
    shutil.copy("main.py", "debian/sshproxy/usr/bin/sshproxy_app.py")
    print("  ✓ 复制main.py")
    
    # 复制源代码目录
    if os.path.exists("src"):
        shutil.copytree("src", "debian/sshproxy/usr/bin/src")
        print("  ✓ 复制src目录")
    
    # 复制requirements.txt
    if os.path.exists("requirements.txt"):
        shutil.copy("requirements.txt", "debian/sshproxy/usr/share/doc/sshproxy/")
        print("  ✓ 复制requirements.txt")
    
    # 复制文档
    doc_files = ["README.md", "LICENSE"]
    for doc_file in doc_files:
        if os.path.exists(doc_file):
            shutil.copy(doc_file, f"debian/sshproxy/usr/share/doc/sshproxy/")
            print(f"  ✓ 复制{doc_file}")

def create_icon():
    """创建应用图标"""
    print("创建应用图标...")
    
    # 创建一个简单的SVG图标
    icon_content = """<?xml version="1.0" encoding="UTF-8"?>
<svg width="256" height="256" viewBox="0 0 256 256" xmlns="http://www.w3.org/2000/svg">
  <rect width="256" height="256" fill="#2196F3" rx="32"/>
  <path d="M128 64C96 64 64 96 64 128C64 160 96 192 128 192C160 192 192 160 192 128C192 96 160 64 128 64ZM128 80C152 80 172 100 172 124C172 148 152 168 128 168C104 168 84 148 84 124C84 100 104 80 128 80Z" fill="white"/>
  <path d="M100 120C100 124 96 128 92 128C88 128 84 124 84 120C84 116 88 112 92 112C96 112 100 116 100 120ZM172 120C172 124 168 128 164 128C160 128 156 124 156 120C156 116 160 112 164 112C168 112 172 116 172 120Z" fill="white"/>
  <path d="M128 140C140 140 150 146 156 154L148 162C144 156 136 152 128 152C120 152 112 156 108 162L100 154C106 146 116 140 128 140Z" fill="white"/>
</svg>
"""
    
    with open("debian/sshproxy/usr/share/icons/hicolor/256x256/apps/sshproxy.svg", "w", encoding="utf-8") as f:
        f.write(icon_content)
    
    print("  ✓ 图标创建完成")

def create_copyright_file():
    """创建copyright文件"""
    print("创建copyright文件...")
    
    copyright_content = """Format: https://www.debian.org/doc/packaging-manuals/copyright-format/1.0/
Upstream-Name: sshproxy
Upstream-Contact: SSH Proxy Team <sshproxy@example.com>
Source: https://github.com/napoler/sshproxy

Files: *
Copyright: 2024 SSH Proxy Team
License: MIT

License: MIT
 Permission is hereby granted, free of charge, to any person obtaining a copy
 of this software and associated documentation files (the "Software"), to deal
 in the Software without restriction, including without limitation the rights
 to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
 copies of the Software, and to permit persons to whom the Software is
 furnished to do so, subject to the following conditions:
 .
 The above copyright notice and this permission notice shall be included in
 all copies or substantial portions of the Software.
 .
 THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
 IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
 FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
 AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
 LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
 OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN
 THE SOFTWARE.
"""
    
    with open("debian/sshproxy/usr/share/doc/sshproxy/copyright", "w", encoding="utf-8") as f:
        f.write(copyright_content)
    
    print("  ✓ copyright文件创建完成")

def calculate_package_size():
    """计算包大小"""
    print("计算包大小...")
    
    du_result = run_command("du -sk debian/sshproxy", check=False)
    if du_result.returncode == 0:
        size_kb = du_result.stdout.split()[0]
        print(f"  ✓ 包大小: {size_kb} KB")
        return size_kb
    else:
        print("  ⚠ 无法计算包大小，使用默认值")
        return "1024"

def build_deb_package():
    """构建deb包"""
    print("构建deb包...")
    
    # 计算包大小
    size = calculate_package_size()
    
    # 更新control文件中的Installed-Size
    control_file = "debian/sshproxy/DEBIAN/control"
    with open(control_file, "r", encoding="utf-8") as f:
        content = f.read()
    
    if "Installed-Size:" not in content:
        content = content.replace("Architecture: all", f"Architecture: all\nInstalled-Size: {size}")
        with open(control_file, "w", encoding="utf-8") as f:
            f.write(content)
        print(f"  ✓ 更新包大小: {size} KB")
    
    # 构建deb包
    package_name = "sshproxy_1.0.0_all.deb"
    run_command(f"dpkg-deb --build debian/sshproxy {package_name}")
    
    print(f"  ✓ deb包构建完成: {package_name}")
    return package_name

def verify_package(package_name):
    """验证包"""
    print("验证包...")
    
    # 检查包信息
    run_command(f"dpkg-deb --info {package_name}")
    
    # 检查包内容
    run_command(f"dpkg-deb --contents {package_name}")
    
    print("  ✓ 包验证完成")

def main():
    """主函数"""
    print("=" * 60)
    print("📦 SSH隧道管理器 deb包打包工具")
    print("=" * 60)
    
    # 检查依赖
    print("检查打包依赖...")
    run_command("which dpkg-deb", check=False)
    if os.system("which dpkg-deb > /dev/null 2>&1") != 0:
        print("❌ 缺少dpkg-deb工具，请安装dpkg-dev")
        print("   sudo apt-get install dpkg-dev")
        sys.exit(1)
    print("  ✓ 打包依赖检查通过")
    
    # 清理之前的构建
    if os.path.exists("debian"):
        shutil.rmtree("debian")
        print("  ✓ 清理之前的构建")
    
    # 创建目录结构
    create_debian_structure()
    
    # 创建各种配置文件
    create_control_file()
    create_postinst_script()
    create_postrm_script()
    create_desktop_file()
    create_launcher_script()
    create_copyright_file()
    
    # 复制应用文件
    copy_application_files()
    
    # 创建图标
    create_icon()
    
    # 构建deb包
    package_name = build_deb_package()
    
    # 验证包
    verify_package(package_name)
    
    print("=" * 60)
    print(f"🎉 deb包打包完成！")
    print(f"📁 包文件: {package_name}")
    print(f"📊 包大小: {os.path.getsize(package_name) / 1024:.1f} KB")
    print()
    print("安装方法:")
    print(f"  sudo dpkg -i {package_name}")
    print("  sudo apt-get install -f  # 如果有依赖问题")
    print()
    print("卸载方法:")
    print("  sudo dpkg -r sshproxy    # 保留配置文件")
    print("  sudo dpkg -P sshproxy    # 完全删除")
    print("=" * 60)

if __name__ == "__main__":
    main()