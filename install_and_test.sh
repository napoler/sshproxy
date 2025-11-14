#!/bin/bash
# SSH隧道管理器 deb包安装测试脚本

set -e

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# 包文件
PACKAGE="sshproxy_1.0.0_all.deb"

log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

log_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# 检查包文件
if [[ ! -f "$PACKAGE" ]]; then
    log_error "包文件 $PACKAGE 不存在"
    exit 1
fi

log_info "开始安装SSH隧道管理器..."

# 检查是否是root用户
if [[ $EUID -eq 0 ]]; then
    log_warning "检测到root用户，将直接安装"
    INSTALL_CMD="dpkg -i"
else
    log_info "使用sudo安装"
    INSTALL_CMD="sudo dpkg -i"
fi

# 安装包
log_info "安装deb包..."
$INSTALL_CMD "$PACKAGE"

# 检查依赖问题
if [[ $? -ne 0 ]]; then
    log_warning "安装过程中出现依赖问题，尝试修复..."
    if [[ $EUID -eq 0 ]]; then
        apt-get install -f -y
    else
        sudo apt-get install -f -y
    fi
fi

# 验证安装
log_info "验证安装..."

# 检查命令是否可用
if command -v sshproxy >/dev/null 2>&1; then
    log_success "sshproxy 命令安装成功"
else
    log_error "sshproxy 命令未找到"
    exit 1
fi

# 检查桌面文件
if [[ -f "/usr/share/applications/sshproxy.desktop" ]]; then
    log_success "桌面文件安装成功"
else
    log_warning "桌面文件未找到"
fi

# 检查图标
if [[ -f "/usr/share/icons/hicolor/256x256/apps/sshproxy.svg" ]]; then
    log_success "应用图标安装成功"
else
    log_warning "应用图标未找到"
fi

# 检查配置目录
if [[ -d "/etc/sshproxy" ]]; then
    log_success "配置目录创建成功"
else
    log_warning "配置目录未找到"
fi

# 检查日志目录
if [[ -d "/var/log/sshproxy" ]]; then
    log_success "日志目录创建成功"
else
    log_warning "日志目录未找到"
fi

# 显示包信息
log_info "包信息："
dpkg -s sshproxy | grep -E "(Version|Size|Status)"

echo
log_success "SSH隧道管理器安装完成！"
echo
echo "使用方法："
echo "  命令行启动: sshproxy"
echo "  图形界面: 在应用菜单中查找 'SSH隧道管理器'"
echo
echo "配置文件位置: /etc/sshproxy/tunnels.json"
echo "日志文件位置: /var/log/sshproxy/"
echo
echo "卸载方法："
echo "  sudo dpkg -r sshproxy    # 保留配置文件"
echo "  sudo dpkg -P sshproxy    # 完全删除"

# 可选：测试启动
read -p "是否现在启动应用进行测试？(y/n): " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    log_info "启动SSH隧道管理器..."
    sshproxy &
    log_info "应用已启动，请检查图形界面"
fi