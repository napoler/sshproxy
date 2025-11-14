# SSH隧道管理器打包文档

本文档详细说明如何将SSH隧道管理器打包为可执行文件，方便在不同平台上分发和部署。

## 📦 打包方案概览

### 支持的打包工具
- **PyInstaller** - 推荐方案，支持单文件打包
- **cx_Freeze** - 跨平台打包工具
- **PyOxidizer** - 现代Python打包工具
- **Docker** - 容器化部署方案

### 目标平台
- Windows (x64)
- Linux (x64)
- macOS (Intel/Apple Silicon)

## 🔧 PyInstaller 打包（推荐）

### 安装PyInstaller

```bash
pip install pyinstaller
```

### 基本打包命令

```bash
# 基本打包
pyinstaller main.py

# 单文件打包
pyinstaller --onefile main.py

# 无控制台窗口打包
pyinstaller --onefile --windowed main.py

# 指定应用名称
pyinstaller --name "SSH隧道管理器" --onefile main.py
```

### 完整打包配置

#### 1. 创建spec文件

```bash
pyinstaller --onefile --windowed --name "SSH隧道管理器" main.py --specpath=.
```

#### 2. 编辑spec文件

创建文件 `sshproxy.spec`：

```python
# -*- mode: python ; coding: utf-8 -*-

block_cipher = None

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    datas=[
        ('config', 'config'),
        ('docs', 'docs'),
        ('src', 'src'),
    ],
    hiddenimports=[
        'PyQt5.QtCore',
        'PyQt5.QtGui',
        'PyQt5.QtWidgets',
        'paramiko',
        'psutil',
        'cryptography',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        'matplotlib',
        'numpy',
        'scipy',
        'PIL',
    ],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='SSH隧道管理器',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon='assets/icon.ico',  # Windows图标
)
```

#### 3. 执行打包

```bash
pyinstaller sshproxy.spec
```

### 平台特定配置

#### Windows 打包

```bash
# 安装Windows依赖
pip install pyinstaller windows-curses

# 创建Windows图标文件（可选）
# 将256x256的PNG转换为ICO格式

# 打包命令
pyinstaller --onefile --windowed --icon=assets/icon.ico --name "SSH隧道管理器" main.py
```

Windows批处理脚本 `build_windows.bat`：

```batch
@echo off
echo 开始打包Windows版本...

:: 清理之前的构建
if exist dist rmdir /s /q dist
if exist build rmdir /s /q build

:: 执行打包
pyinstaller sshproxy.spec

:: 复制必要文件
xcopy /E /I config dist\config
xcopy /E /I docs dist\docs

echo 打包完成！
echo 可执行文件位置: dist\SSH隧道管理器.exe
pause
```

#### Linux 打包

```bash
# 安装Linux依赖
sudo apt-get install python3-dev python3-setuptools
pip install pyinstaller

# 打包命令
pyinstaller --onefile --windowed --name "SSH隧道管理器" main.py
```

Linux脚本 `build_linux.sh`：

```bash
#!/bin/bash
echo "开始打包Linux版本..."

# 清理之前的构建
rm -rf dist build

# 执行打包
pyinstaller sshproxy.spec

# 创建AppImage（可选）
mkdir -p appimage/usr/bin
cp dist/SSH* appimage/usr/bin/
cp -r config appimage/usr/
cp -r docs appimage/usr/

echo "打包完成！"
echo "可执行文件位置: dist/SSH隧道管理器"
```

#### macOS 打包

```bash
# 安装macOS依赖
pip install pyinstaller

# 创建应用包
pyinstaller --onefile --windowed --name "SSH隧道管理器" --icon=assets/icon.icns main.py

# 创建DMG（可选）
hdiutil create -volname "SSH隧道管理器" -srcfolder dist -ov -format UDZO sshproxy.dmg
```

### 高级打包选项

#### 1. 减小文件大小

```python
# 在spec文件中添加
excludes=[
    'matplotlib',
    'numpy',
    'scipy',
    'PIL',
    'tkinter',
    'unittest',
    'test',
    'tests',
    'pytest',
]
```

#### 2. 优化启动速度

```bash
# 使用UPX压缩
upx --best dist/SSH隧道管理器

# 或在spec文件中启用
exe = EXE(
    ...
    upx=True,
    upx_exclude=[],
    ...
)
```

#### 3. 添加版本信息

Windows版本信息文件 `version_info.txt`：

```
# UTF-8
#
# For more details about fixed file info 'ffi' see:
# http://msdn.microsoft.com/en-us/library/ms646997.aspx
VSVersionInfo(
  ffi=FixedFileInfo(
# filevers and prodvers should be always a tuple with four items: (1, 2, 3, 4)
# Set not needed items to zero 0.
filevers=(1,0,0,0),
prodvers=(1,0,0,0),
# Contains a bitmask that specifies the valid bits 'flags'r
mask=0x3f,
# Contains a bitmask that specifies the Boolean attributes of the file.
flags=0x0,
# The operating system for which this file was designed.
# 0x4 - NT and there is no need to change it.
OS=0x4,
# The general type of file.
# 0x1 - the file is an application.
fileType=0x1,
# The function of the file.
# 0x0 - the function is not defined for this fileType
subtype=0x0,
# Creation date and time stamp.
date=(0, 0)
),
  kids=[
StringFileInfo(
  [
  StringTable(
    u'040904B0',
    [StringStruct(u'CompanyName', u'Your Company'),
    StringStruct(u'FileDescription', u'SSH隧道管理器'),
    StringStruct(u'FileVersion', u'1.0.0'),
    StringStruct(u'InternalName', u'sshproxy'),
    StringStruct(u'LegalCopyright', u'Copyright © 2025'),
    StringStruct(u'OriginalFilename', u'SSH隧道管理器.exe'),
    StringStruct(u'ProductName', u'SSH隧道管理器'),
    StringStruct(u'ProductVersion', u'1.0.0')])
  ]), 
VarFileInfo([VarStruct(u'Translation', [1033, 1200])])
  ]
)
```

在spec文件中使用：
```python
exe = EXE(
    ...
    version='version_info.txt',
    ...
)
```

## 🐳 Docker 打包

### 创建Dockerfile

```dockerfile
FROM python:3.9-slim

# 设置工作目录
WORKDIR /app

# 安装系统依赖
RUN apt-get update && apt-get install -y \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# 复制依赖文件
COPY requirements.txt .

# 安装Python依赖
RUN pip install --no-cache-dir -r requirements.txt

# 复制应用代码
COPY . .

# 创建非root用户
RUN useradd -m -u 1000 appuser && chown -R appuser:appuser /app
USER appuser

# 暴露端口（如果需要）
EXPOSE 8080

# 启动命令
CMD ["python", "main.py", "--no-gui"]
```

### 构建Docker镜像

```bash
# 构建镜像
docker build -t sshproxy:latest .

# 运行容器
docker run -d \
  --name sshproxy \
  -v /path/to/config:/app/config \
  -v /path/to/logs:/app/logs \
  sshproxy:latest
```

### Docker Compose配置

```yaml
version: '3.8'

services:
  sshproxy:
    build: .
    container_name: sshproxy
    restart: unless-stopped
    volumes:
      - ./config:/app/config
      - ./logs:/app/logs
    environment:
      - TZ=Asia/Shanghai
    networks:
      - sshproxy-network

networks:
  sshproxy-network:
    driver: bridge
```

## 📱 Nuitka 打包（替代方案）

### 安装Nuitka

```bash
pip install nuitka
```

### 打包命令

```bash
# 基本打包
python -m nuitka --onefile --windowed main.py

# 完整打包
python -m nuitka \
    --onefile \
    --windowed \
    --include-module=PyQt5 \
    --include-module=paramiko \
    --include-module=psutil \
    --include-data-dir=config=config \
    --include-data-dir=docs=docs \
    --output-filename=SSH隧道管理器 \
    main.py
```

## 🚀 自动化打包脚本

### 跨平台打包脚本 `build.py`

```python
#!/usr/bin/env python3
import os
import sys
import platform
import subprocess
import shutil

def run_command(cmd):
    """执行命令并返回结果"""
    print(f"执行: {cmd}")
    result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    if result.returncode != 0:
        print(f"错误: {result.stderr}")
        sys.exit(1)
    return result.stdout

def clean_build():
    """清理构建目录"""
    dirs_to_clean = ['build', 'dist', '__pycache__']
    for dir_name in dirs_to_clean:
        if os.path.exists(dir_name):
            shutil.rmtree(dir_name)
            print(f"清理目录: {dir_name}")

def build_windows():
    """Windows平台打包"""
    print("开始Windows平台打包...")
    
    # 清理
    clean_build()
    
    # 执行打包
    cmd = 'pyinstaller --onefile --windowed --name "SSH隧道管理器" main.py'
    run_command(cmd)
    
    # 复制必要文件
    if os.path.exists('config'):
        shutil.copytree('config', 'dist/config', dirs_exist_ok=True)
    if os.path.exists('docs'):
        shutil.copytree('docs', 'dist/docs', dirs_exist_ok=True)
    
    print("Windows打包完成！")
    print(f"可执行文件: {os.path.abspath('dist/SSH隧道管理器.exe')}")

def build_linux():
    """Linux平台打包"""
    print("开始Linux平台打包...")
    
    # 清理
    clean_build()
    
    # 执行打包
    cmd = 'pyinstaller --onefile --windowed --name "SSH隧道管理器" main.py'
    run_command(cmd)
    
    # 复制必要文件
    if os.path.exists('config'):
        shutil.copytree('config', 'dist/config', dirs_exist_ok=True)
    if os.path.exists('docs'):
        shutil.copytree('docs', 'dist/docs', dirs_exist_ok=True)
    
    print("Linux打包完成！")
    print(f"可执行文件: {os.path.abspath('dist/SSH隧道管理器')}")

def build_macos():
    """macOS平台打包"""
    print("开始macOS平台打包...")
    
    # 清理
    clean_build()
    
    # 执行打包
    cmd = 'pyinstaller --onefile --windowed --name "SSH隧道管理器" main.py'
    run_command(cmd)
    
    # 复制必要文件
    if os.path.exists('config'):
        shutil.copytree('config', 'dist/config', dirs_exist_ok=True)
    if os.path.exists('docs'):
        shutil.copytree('docs', 'dist/docs', dirs_exist_ok=True)
    
    print("macOS打包完成！")
    print(f"可执行文件: {os.path.abspath('dist/SSH隧道管理器')}")

def main():
    """主函数"""
    system = platform.system().lower()
    
    print(f"检测到操作系统: {system}")
    
    if system == 'windows':
        build_windows()
    elif system == 'linux':
        build_linux()
    elif system == 'darwin':
        build_macos()
    else:
        print(f"不支持的操作系统: {system}")
        sys.exit(1)

if __name__ == '__main__':
    main()
```

### GitHub Actions 自动化

创建 `.github/workflows/build.yml`：

```yaml
name: Build and Release

on:
  push:
    tags:
      - 'v*'
  pull_request:
    branches: [ main ]

jobs:
  build:
    strategy:
      matrix:
        os: [ubuntu-latest, windows-latest, macos-latest]
    
    runs-on: ${{ matrix.os }}
    
    steps:
    - uses: actions/checkout@v2
    
    - name: Set up Python
      uses: actions/setup-python@v2
      with:
        python-version: 3.9
    
    - name: Install dependencies
      run: |
        python -m pip install --upgrade pip
        pip install -r requirements.txt
        pip install pyinstaller
    
    - name: Build with PyInstaller
      run: |
        pyinstaller --onefile --windowed --name "SSH隧道管理器" main.py
    
    - name: Copy additional files
      run: |
        mkdir -p dist/config dist/docs
        cp -r config/* dist/config/ || true
        cp -r docs/* dist/docs/ || true
    
    - name: Upload artifacts
      uses: actions/upload-artifact@v2
      with:
        name: sshproxy-${{ matrix.os }}
        path: dist/
```

## 📋 打包检查清单

### 打包前检查
- [ ] 确认所有依赖已安装
- [ ] 测试应用在开发环境中正常运行
- [ ] 检查配置文件路径是否正确
- [ ] 确认图标和资源文件存在
- [ ] 验证许可证文件包含在内

### 打包后验证
- [ ] 在干净环境中测试可执行文件
- [ ] 检查所有功能是否正常工作
- [ ] 验证配置文件读写权限
- [ ] 测试日志记录功能
- [ ] 确认错误处理正常

### 分发前准备
- [ ] 创建安装包（如需要）
- [ ] 编写安装说明
- [ ] 准备用户手册
- [ ] 测试卸载过程
- [ ] 检查文件签名（Windows）

## 🔍 常见问题

### 1. 模块找不到
```
ModuleNotFoundError: No module named 'xxx'
```

**解决方案：**
- 在spec文件的`hiddenimports`中添加模块名
- 检查模块是否正确安装
- 确认模块路径在Python路径中

### 2. 文件路径问题
```
FileNotFoundError: [Errno 2] No such file or directory: 'config/tunnels.json'
```

**解决方案：**
- 使用资源文件打包配置文件
- 在代码中使用相对路径或获取可执行文件路径
- 设置正确的数据文件路径

### 3. GUI启动失败
```
qt.qpa.xcb: could not connect to display
```

**解决方案：**
- 确认系统支持GUI
- 检查显示环境变量
- 使用`--no-gui`参数测试

### 4. 文件过大
**解决方案：**
- 排除不必要的模块
- 使用UPX压缩
- 考虑使用目录打包而非单文件

## 📚 参考资源

- [PyInstaller官方文档](https://pyinstaller.readthedocs.io/)
- [Nuitka官方文档](https://nuitka.net/doc/)
- [Docker Python最佳实践](https://docs.docker.com/develop/develop-images/dockerfile_best-practices/)
- [GitHub Actions文档](https://docs.github.com/en/actions)