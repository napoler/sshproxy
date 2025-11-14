#!/bin/bash

# SSH隧道管理器启动脚本 - 无OpenGL警告版本
# 此脚本设置正确的环境变量以避免OpenGL相关警告

echo "[STEP] 检查Python环境..."

# 检查Python是否安装
if ! command -v python3 &> /dev/null; then
    if ! command -v python &> /dev/null; then
        echo "[ERROR] 未找到Python，请先安装Python 3.6或更高版本"
        exit 1
    else
        PYTHON_CMD="python"
    fi
else
    PYTHON_CMD="python3"
fi

echo "[SUCCESS] Python环境检查通过: $PYTHON_CMD"

# 检查虚拟环境
if [ ! -d "venv" ]; then
    echo "[INFO] 创建虚拟环境..."
    $PYTHON_CMD -m venv venv
    if [ $? -ne 0 ]; then
        echo "[ERROR] 创建虚拟环境失败"
        exit 1
    fi
    echo "[SUCCESS] 虚拟环境创建成功"
fi

# 激活虚拟环境
echo "[INFO] 激活虚拟环境..."
source venv/bin/activate

# 升级pip
echo "[INFO] 升级pip..."
pip install --upgrade pip > /dev/null 2>&1

# 安装依赖
echo "[INFO] 检查并安装依赖..."
if [ -f "requirements.txt" ]; then
    pip install -r requirements.txt > /dev/null 2>&1
    if [ $? -eq 0 ]; then
        echo "[SUCCESS] 依赖安装完成"
    else
        echo "[WARNING] 部分依赖安装失败，尝试继续运行..."
    fi
else
    echo "[WARNING] 未找到requirements.txt文件"
fi

# 设置环境变量以避免OpenGL警告
echo "[STEP] 设置环境变量..."
export QT_OPENGL="software"
export QT_XCB_FORCE_SOFTWARE_OPENGL="1"
export LIBGL_ALWAYS_SOFTWARE="1"
export QT_QPA_PLATFORM="xcb"
export QT_AUTO_SCREEN_SCALE_FACTOR="1"

echo "[SUCCESS] 环境变量设置完成"

# 确保必要目录存在
echo "[STEP] 检查目录结构..."
mkdir -p config logs docs
echo "[SUCCESS] 目录结构检查通过"

# 启动应用
echo "[STEP] 启动SSH隧道管理器..."
echo "[SUCCESS] 正在启动应用..."
echo "=================================================="
echo "提示: 按 Ctrl+C 退出应用"
echo "=================================================="

# 启动应用
$PYTHON_CMD main.py

echo "[INFO] 应用已退出"