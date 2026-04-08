# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 项目概述

SSH隧道管理器是一个基于 Python + PyQt5 的图形化 SSH 端口转发管理工具，支持多隧道管理、实时监控、端口占用检测和配置导入导出。

## 常用命令

```bash
# 启动GUI
python main.py

# 调试模式
python main.py --debug

# 无GUI后台运行（自动启动隧道）
python main.py --no-gui --auto-start

# 指定配置文件
python main.py --config /path/to/tunnels.json

# 使用启动脚本（自动管理虚拟环境和依赖）
./start.sh          # Linux/macOS
./start.bat         # Windows
./start.sh --debug  # 调试模式
./start.sh --auto-start  # 自动启动隧道
```

## 技术栈

- **GUI**: PyQt5 (Qt Widgets)
- **SSH**: Paramiko
- **系统监控**: psutil
- **配置**: JSON (config/tunnels.json)
- **密码加密**: Base64 + SHA256 (以 `enc:` 前缀存储)

## 架构设计

```
┌─────────────────────────────────────────────┐
│  GUI层 (gui_main.py)                       │
│  - MainWindow: 主窗口                       │
│  - TunnelEditDialog: 隧道编辑对话框         │
│  - LogViewerWidget: 日志查看器              │
├─────────────────────────────────────────────┤
│  业务逻辑层                                 │
│  - TunnelManager: 多隧道生命周期管理         │
│  - ConfigManager: 配置CRUD                  │
│  - MultiTunnelManager: 批量操作             │
├─────────────────────────────────────────────┤
│  核心功能层 (ssh_tunnel.py)                 │
│  - SSHTunnel: 单隧道连接 + 端口转发         │
│  - PortChecker: 端口占用检测                │
│  - NetworkTester: 延迟/带宽/丢包率测试      │
│  - TunnelStatus: STOPPED/CONNECTING/        │
│                  CONNECTED/ERROR/PORT_OCCUPIED│
└─────────────────────────────────────────────┘
```

## 核心模块

### src/ssh_tunnel.py
- `PasswordDecryptionError(Exception)`: 密码解密失败异常
- `TunnelStatus(Enum)`: 隧道状态枚举
- `TunnelConfig(dataclass)`: 隧道配置（含 Fernet 加密密码存取）
- `SSHTunnel`: 单隧道管理类，start/stop/is_active/get_metrics
- `TunnelManager`: 多隧道管理器，add/remove/start_all/stop_all
- `PortChecker`: 端口检测，check_port_occupied/find_available_port
- `NetworkTester`: 网络性能测试，ping/test_bandwidth

### src/config_manager.py
- `ConfigManager`: JSON配置CRUD操作
- 配置文件位置: `~/.config/sshproxy/config/tunnels.json` (Linux)

### src/gui_main.py
- PyQt5 主窗口，负责所有 UI 交互
- 通过回调函数与 TunnelManager 通信

### src/logger.py
- 文件 + 控制台日志输出
- 日志轮转（保留30天）

## 配置格式

```json
{
  "tunnels": [{
    "name": "隧道名称",
    "ssh_host": "服务器地址",
    "ssh_port": 22,
    "ssh_username": "用户名",
    "ssh_password": "enc:...",  // 加密存储
    "ssh_key_file": "/path/to/key",
    "local_host": "127.0.0.1",
    "local_port": 8080,
    "remote_host": "127.0.0.1",
    "remote_port": 80,
    "auto_start": false
  }],
  "groups": { "组名": ["隧道1", "隧道2"] },
  "settings": { "auto_start": false, "minimize_to_tray": true }
}
```

## 入口点

- **main.py**: 主入口，支持 `--no-gui --auto-start` CLI 模式
- **src/__init__.py**: 空包标识
- **src/gui_main.py**: GUI 入口，`main()` 函数

## 依赖安装

```bash
pip install -r requirements.txt
# 或使用国内镜像
pip install -i https://pypi.tuna.tsinghua.edu.cn/simple -r requirements.txt
```

## 目录结构

```
sshproxy/
├── main.py                 # 主程序入口
├── requirements.txt         # 依赖
├── start.sh / start.bat     # 一键启动脚本
├── src/                    # 源代码
│   ├── ssh_tunnel.py       # SSH隧道核心
│   ├── gui_main.py         # GUI主窗口
│   ├── config_manager.py   # 配置管理
│   ├── logger.py           # 日志系统
│   └── ...
├── config/                 # 配置文件目录
│   └── tunnels.json        # 隧道配置
└── logs/                   # 日志文件目录
```
