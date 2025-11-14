@echo off
:: SSH隧道管理器一键启动脚本
:: 支持Windows系统

setlocal enabledelayedexpansion

:: 项目配置
set PROJECT_NAME=sshproxy
set VENV_NAME=venv
set PYTHON_MIN_VERSION=3.7
set REQUIREMENTS_FILE=requirements.txt
set MAIN_SCRIPT=main.py

:: 颜色定义（Windows 10+支持ANSI转义序列）
set "RED=[91m"
set "GREEN=[92m"
set "YELLOW=[93m"
set "BLUE=[94m"
set "PURPLE=[95m"
set "CYAN=[96m"
set "NC=[0m"

:: 显示横幅
echo %CYAN%
echo ==================================================
echo        SSH隧道管理器 一键启动脚本
echo ==================================================
echo %NC%

:: 检查Python是否安装
echo %BLUE%[INFO]%NC% 检查Python环境...

python --version >nul 2>&1
if errorlevel 1 (
    echo %RED%[ERROR]%NC% 未找到Python，请先安装Python 3.7或更高版本
    echo 下载地址: https://www.python.org/downloads/
    pause
    exit /b 1
)

:: 获取Python版本
for /f "tokens=2" %%i in ('python --version 2^>^&1') do set PYTHON_VERSION=%%i
echo %GREEN%[SUCCESS]%NC% Python版本: %PYTHON_VERSION%

:: 检查项目文件
echo %BLUE%[INFO]%NC% 检查项目文件...

if not exist "%REQUIREMENTS_FILE%" (
    echo %RED%[ERROR]%NC% 未找到依赖文件: %REQUIREMENTS_FILE%
    pause
    exit /b 1
)

if not exist "%MAIN_SCRIPT%" (
    echo %RED%[ERROR]%NC% 未找到主程序文件: %MAIN_SCRIPT%
    pause
    exit /b 1
)

if not exist "src" (
    echo %RED%[ERROR]%NC% 未找到源代码目录: src
    pause
    exit /b 1
)

echo %GREEN%[SUCCESS]%NC% 项目文件检查通过

:: 创建虚拟环境
echo %BLUE%[INFO]%NC% 检查虚拟环境...

if not exist "%VENV_NAME%" (
    echo %BLUE%[INFO]%NC% 创建虚拟环境: %VENV_NAME%
    python -m venv %VENV_NAME%
    if errorlevel 1 (
        echo %RED%[ERROR]%NC% 虚拟环境创建失败
        pause
        exit /b 1
    )
    echo %GREEN%[SUCCESS]%NC% 虚拟环境创建完成
) else (
    echo %BLUE%[INFO]%NC% 虚拟环境已存在: %VENV_NAME%
)

:: 激活虚拟环境
echo %BLUE%[INFO]%NC% 激活虚拟环境...

if exist "%VENV_NAME%\Scripts\activate.bat" (
    call %VENV_NAME%\Scripts\activate.bat
    echo %GREEN%[SUCCESS]%NC% 虚拟环境激活成功
) else (
    echo %RED%[ERROR]%NC% 虚拟环境激活失败
    pause
    exit /b 1
)

:: 升级pip
echo %BLUE%[INFO]%NC% 升级pip...
python -m pip install --upgrade pip
if errorlevel 1 (
    echo %YELLOW%[WARNING]%NC% pip升级失败，继续执行...
) else (
    echo %GREEN%[SUCCESS]%NC% pip升级完成
)

:: 安装依赖
echo %BLUE%[INFO]%NC% 检查并安装依赖包...

pip install -r %REQUIREMENTS_FILE%
if errorlevel 1 (
    echo %RED%[ERROR]%NC% 依赖包安装失败
    pause
    exit /b 1
)

echo %GREEN%[SUCCESS]%NC% 依赖包安装完成

:: 验证依赖
echo %BLUE%[INFO]%NC% 验证依赖包...

python -c "import PyQt5, paramiko, psutil, cryptography" 2>nul
if errorlevel 1 (
    echo %RED%[ERROR]%NC% 依赖包验证失败
    pause
    exit /b 1
)

echo %GREEN%[SUCCESS]%NC% 所有依赖包验证通过

:: 创建必要目录
echo %BLUE%[INFO]%NC% 创建必要目录...

if not exist "config" mkdir config
if not exist "logs" mkdir logs
if not exist "data" mkdir data

echo %GREEN%[SUCCESS]%NC% 目录创建完成

:: 检查配置文件
echo %BLUE%[INFO]%NC% 检查配置文件...

set CONFIG_FILE=config\tunnels.json
if not exist "%CONFIG_FILE%" (
    echo %BLUE%[INFO]%NC% 创建默认配置文件...
    (
        echo {
        echo   "tunnels": [],
        echo   "groups": {},
        echo   "settings": {
        echo     "auto_start": false,
        echo     "minimize_to_tray": true,
        echo     "check_interval": 5,
        echo     "window_width": 1000,
        echo     "window_height": 700,
        echo     "log_level": "INFO"
        echo   }
        echo }
    ) > "%CONFIG_FILE%"
    echo %GREEN%[SUCCESS]%NC% 默认配置文件创建完成
) else (
    echo %BLUE%[INFO]%NC% 配置文件已存在: %CONFIG_FILE%
)

:: 设置环境变量
set PYTHONPATH=%PYTHONPATH%;%CD%
set SSHPROXY_CONFIG_DIR=%CD%\config
set SSHPROXY_LOG_DIR=%CD%\logs

:: 解析命令行参数
set START_ARGS=
set DEBUG_MODE=0
set AUTO_START=0

:parse_args
if "%~1"=="" goto start_app
if "%~1"=="--debug" (
    set START_ARGS=%START_ARGS% --debug --log-level DEBUG
    set DEBUG_MODE=1
    echo %YELLOW%[INFO]%NC% 启用调试模式
)
if "%~1"=="--auto-start" (
    set START_ARGS=%START_ARGS% --auto-start
    set AUTO_START=1
    echo %YELLOW%[INFO]%NC% 启用自动启动模式
)
if "%~1"=="--help" goto show_help
if "%~1"=="-h" goto show_help
shift
goto parse_args

:show_help
echo 用法: %~nx0 [选项]
echo.
echo 选项:
echo   --debug       启用调试模式
echo   --auto-start  自动启动所有隧道
echo   --help, -h    显示此帮助信息
echo.
echo 示例:
echo   %~nx0                # 正常启动
echo   %~nx0 --debug        # 调试模式启动
echo   %~nx0 --auto-start   # 自动启动隧道
pause
exit /b 0

:start_app
:: 启动应用
echo %BLUE%[INFO]%NC% 启动SSH隧道管理器...
echo ==================================================

python %MAIN_SCRIPT% %START_ARGS%

:: 如果程序异常退出，显示错误信息
if errorlevel 1 (
    echo.
    echo %RED%[ERROR]%NC% 程序异常退出
    pause
)

endlocal