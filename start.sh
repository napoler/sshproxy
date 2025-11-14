#!/bin/bash
# SSH隧道管理器一键启动脚本
# 支持Linux/macOS系统

set -e  # 遇到错误立即退出

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
PURPLE='\033[0;35m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

# 项目配置
PROJECT_NAME="sshproxy"
VENV_NAME="venv"
PYTHON_MIN_VERSION="3.7"
REQUIREMENTS_FILE="requirements.txt"
MAIN_SCRIPT="main.py"

# 日志函数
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

log_step() {
    echo -e "${PURPLE}[STEP]${NC} $1"
}

# 显示横幅
show_banner() {
    echo -e "${CYAN}"
    echo "=================================================="
    echo "       SSH隧道管理器 一键启动脚本"
    echo "=================================================="
    echo -e "${NC}"
}

# 检查命令是否存在
command_exists() {
    command -v "$1" >/dev/null 2>&1
}

# 检查Python版本
check_python_version() {
    log_step "检查Python版本..."
    
    if ! command_exists python3; then
        log_error "未找到Python3，请先安装Python 3.7或更高版本"
        exit 1
    fi
    
    PYTHON_VERSION=$(python3 -c 'import sys; print(".".join(map(str, sys.version_info[:2])))')
    REQUIRED_VERSION=$(echo $PYTHON_MIN_VERSION | awk -F. '{print $1"."$2}')
    
    if python3 -c "import sys; exit(0 if sys.version_info >= tuple(map(int, '$REQUIRED_VERSION'.split('.'))) else 1)"; then
        log_success "Python版本检查通过: $PYTHON_VERSION"
    else
        log_error "Python版本过低: $PYTHON_VERSION，需要 $PYTHON_MIN_VERSION 或更高版本"
        exit 1
    fi
}

# 检查项目文件
check_project_files() {
    log_step "检查项目文件..."
    
    if [[ ! -f "$REQUIREMENTS_FILE" ]]; then
        log_error "未找到依赖文件: $REQUIREMENTS_FILE"
        exit 1
    fi
    
    if [[ ! -f "$MAIN_SCRIPT" ]]; then
        log_error "未找到主程序文件: $MAIN_SCRIPT"
        exit 1
    fi
    
    if [[ ! -d "src" ]]; then
        log_error "未找到源代码目录: src"
        exit 1
    fi
    
    log_success "项目文件检查通过"
}

# 创建虚拟环境
create_virtual_env() {
    log_step "检查虚拟环境..."
    
    if [[ ! -d "$VENV_NAME" ]]; then
        log_info "创建虚拟环境: $VENV_NAME"
        python3 -m venv $VENV_NAME
        log_success "虚拟环境创建完成"
    else
        log_info "虚拟环境已存在: $VENV_NAME"
    fi
}

# 激活虚拟环境
activate_virtual_env() {
    log_step "激活虚拟环境..."
    
    if [[ -f "$VENV_NAME/bin/activate" ]]; then
        source $VENV_NAME/bin/activate
        log_success "虚拟环境激活成功"
    else
        log_error "虚拟环境激活失败，请检查虚拟环境是否正确创建"
        exit 1
    fi
}

# 升级pip
upgrade_pip() {
    log_step "升级pip..."
    pip install --upgrade pip
    log_success "pip升级完成"
}

# 安装依赖
install_dependencies() {
    log_step "检查并安装依赖包..."
    
    # 检查依赖是否已安装
    if pip list --format=freeze | grep -f <(grep -v '^#' $REQUIREMENTS_FILE | cut -d'=' -f1) > /dev/null 2>&1; then
        log_info "依赖包已安装，检查更新..."
        pip install -r $REQUIREMENTS_FILE --upgrade
    else
        log_info "安装依赖包..."
        pip install -r $REQUIREMENTS_FILE
    fi
    
    log_success "依赖包安装完成"
}

# 验证依赖
verify_dependencies() {
    log_step "验证依赖包..."
    
    local missing_packages=()
    local packages=("PyQt5" "paramiko" "psutil" "cryptography")
    
    for package in "${packages[@]}"; do
        if ! python3 -c "import $package" 2>/dev/null; then
            missing_packages+=($package)
        fi
    done
    
    if [[ ${#missing_packages[@]} -eq 0 ]]; then
        log_success "所有依赖包验证通过"
    else
        log_error "缺少依赖包: ${missing_packages[*]}"
        log_info "尝试重新安装缺少的包..."
        pip install "${missing_packages[@]}"
        
        # 再次验证
        local still_missing=()
        for package in "${missing_packages[@]}"; do
            if ! python3 -c "import $package" 2>/dev/null; then
                still_missing+=($package)
            fi
        done
        
        if [[ ${#still_missing[@]} -gt 0 ]]; then
            log_error "仍缺少依赖包: ${still_missing[*]}"
            exit 1
        fi
    fi
}

# 创建必要目录
create_directories() {
    log_step "创建必要目录..."
    
    local directories=("config" "logs" "data")
    
    for dir in "${directories[@]}"; do
        if [[ ! -d "$dir" ]]; then
            mkdir -p "$dir"
            log_info "创建目录: $dir"
        fi
    done
    
    log_success "目录创建完成"
}

# 检查配置文件
check_config() {
    log_step "检查配置文件..."
    
    local config_file="config/tunnels.json"
    
    if [[ ! -f "$config_file" ]]; then
        log_info "创建默认配置文件..."
        cat > "$config_file" << 'EOF'
{
  "tunnels": [],
  "groups": {},
  "settings": {
    "auto_start": false,
    "minimize_to_tray": true,
    "check_interval": 5,
    "window_width": 1000,
    "window_height": 700,
    "log_level": "INFO"
  }
}
EOF
        log_success "默认配置文件创建完成"
    else
        log_info "配置文件已存在: $config_file"
    fi
}

# 检查显示环境
check_display() {
    log_step "检查显示环境..."
    
    if [[ "$OSTYPE" == "linux-gnu"* ]]; then
        # Linux系统
        if [[ -z "$DISPLAY" ]]; then
            log_warning "未检测到DISPLAY环境变量，GUI可能无法正常显示"
            log_info "如果使用SSH连接，请确保启用了X11转发: ssh -X user@host"
        else
            log_success "显示环境检查通过"
        fi
    elif [[ "$OSTYPE" == "darwin"* ]]; then
        # macOS系统
        log_success "macOS显示环境检查通过"
    fi
}

# 启动应用
start_application() {
    log_step "启动SSH隧道管理器..."
    
    # 设置环境变量
    export PYTHONPATH="${PYTHONPATH}:$(pwd)"
    export SSHPROXY_CONFIG_DIR="$(pwd)/config"
    export SSHPROXY_LOG_DIR="$(pwd)/logs"
    
    # 启动参数
    local args=""
    if [[ "$1" == "--debug" ]]; then
        args="$args --debug --log-level DEBUG"
        log_info "启用调试模式"
    fi
    
    if [[ "$1" == "--auto-start" ]]; then
        args="$args --auto-start"
        log_info "启用自动启动模式"
    fi
    
    log_success "正在启动应用..."
    echo "=================================================="
    python3 $MAIN_SCRIPT $args
}

# 主函数
main() {
    local start_args=""
    
    # 解析命令行参数
    while [[ $# -gt 0 ]]; do
        case $1 in
            --debug)
                start_args="--debug"
                shift
                ;;
            --auto-start)
                start_args="--auto-start"
                shift
                ;;
            --help|-h)
                echo "用法: $0 [选项]"
                echo ""
                echo "选项:"
                echo "  --debug       启用调试模式"
                echo "  --auto-start  自动启动所有隧道"
                echo "  --help, -h    显示此帮助信息"
                echo ""
                echo "示例:"
                echo "  $0                # 正常启动"
                echo "  $0 --debug        # 调试模式启动"
                echo "  $0 --auto-start   # 自动启动隧道"
                exit 0
                ;;
            *)
                log_error "未知参数: $1"
                echo "使用 --help 查看帮助信息"
                exit 1
                ;;
        esac
    done
    
    # 显示横幅
    show_banner
    
    # 执行启动流程
    check_python_version
    check_project_files
    create_virtual_env
    activate_virtual_env
    upgrade_pip
    install_dependencies
    verify_dependencies
    create_directories
    check_config
    check_display
    
    # 启动应用
    start_application $start_args
}

# 错误处理
trap 'log_error "脚本执行失败，请检查错误信息"; exit 1' ERR

# 运行主函数
main "$@"