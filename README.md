# SSH端口隧道转发管理器

一个基于Python和PyQt5的SSH隧道管理GUI应用程序，提供直观的图形界面来管理SSH端口转发隧道。

![Python](https://img.shields.io/badge/Python-3.6+-blue.svg)
![PyQt5](https://img.shields.io/badge/PyQt5-5.15+-green.svg)
![License](https://img.shields.io/badge/License-MIT-yellow.svg)

## 🚀 功能特性

### 核心功能
- **图形化管理界面** - 直观的PyQt5 GUI界面，操作简单
- **多隧道管理** - 支持同时管理多个SSH隧道连接
- **实时状态监控** - 实时显示隧道连接状态和性能指标
- **端口占用检测** - 自动检测端口占用并提供解决方案
- **配置导入导出** - 支持配置文件的备份和迁移
- **日志系统** - 完整的日志记录和查看功能

### 代理模式支持
- **本地端口转发** - 传统的SSH本地端口转发模式
- **SOCKS5代理** - 支持局域网共享，绑定0.0.0.0（RFC 1928）
- **SOCKS5认证** - 支持RFC 1929用户名/密码认证
- **HTTP代理** - 支持HTTP CONNECT代理模式，不依赖局域网

### 高级功能
- **连接池** - 支持1-20个并发连接（默认5个），提升吞吐量
- **自动重连** - 指数退避重连策略（1s base, 60s max）
- **健康检查** - 内置隧道稳定性监控，自动故障检测
- **网络性能测试** - 延迟测试、带宽测试、丢包率检测
- **隧道分组管理** - 支持将隧道分组批量管理
- **系统托盘集成** - 最小化到系统托盘后台运行
- **一键启动脚本** - 跨平台启动脚本，自动检查依赖

### Docker部署
- **容器化部署** - Dockerfile + docker-compose完整配置
- **健康检查** - 内置SOCKS5端口健康检测
- **无头模式** - PyQt5 headless运行（QT_QPA_PLATFORM=offscreen）
- **自动启动** - AUTO_START环境变量支持
- **开箱即用** - 首次启动自动生成示例配置

## 📦 安装说明

### 环境要求
- Python 3.6 或更高版本
- Windows / macOS / Linux 操作系统
- 网络连接（用于安装依赖）

### 快速安装

1. **克隆项目**
```bash
git clone https://github.com/napoler/sshproxy.git
cd sshproxy
```

2. **创建虚拟环境（推荐）**
```bash
python -m venv venv

# Windows
venv\Scripts\activate

# Linux/macOS
source venv/bin/activate
```

3. **安装依赖**
```bash
pip install -r requirements.txt
```

4. **运行应用**
```bash
python main.py
```

### Docker部署（推荐用于服务器）

#### 前置要求
- Docker Engine 20.10+
- Docker Compose 2.0+

#### 快速启动（开箱即用）
```bash
# 构建并启动 - 首次启动自动生成示例配置
docker compose up -d

# 查看状态
docker compose ps

# 查看日志
docker compose logs -f

# 停止服务
docker compose down
```

**首次启动后**，示例配置会保存到 `config/tunnels.json`，可以直接修改使用。

#### 端口说明
| 端口 | 说明 |
|------|------|
| 1080 | SOCKS5代理端口 |
| 8080 | HTTP代理端口 |
| 8081 | GUI管理端口（可选） |

#### 环境变量
| 变量 | 默认值 | 说明 |
|------|--------|------|
| `SOCKS5_PORT` | 1080 | SOCKS5代理端口 |
| `HTTP_PROXY_PORT` | 8080 | HTTP代理端口 |
| `AUTO_START` | true | 自动启动隧道 |
| `LOG_LEVEL` | INFO | 日志级别 |

#### 使用启动脚本（推荐）

#### Windows
```bash
start.bat
```

#### Linux/macOS
```bash
chmod +x start.sh
./start.sh
```

启动脚本会自动：
- 检查Python环境
- 创建虚拟环境（如果不存在）
- 安装/更新依赖包
- 启动应用程序

## 📖 使用指南

### 基本使用

#### 1. 添加SSH隧道

1. 点击"添加隧道"按钮
2. 填写隧道信息：
   - **隧道名称**: 为隧道起一个有意义的名字
   - **SSH主机**: 目标服务器的IP地址或域名
   - **SSH端口**: SSH服务端口（默认22）
   - **用户名**: SSH登录用户名
   - **密码或密钥文件**: 选择一种认证方式
   - **本地端口**: 本地监听端口
   - **远程主机**: 目标服务地址
   - **远程端口**: 目标服务端口
3. 点击"确定"保存

#### 2. 管理隧道

- **启动隧道**: 选择隧道后点击"启动隧道"或使用行内启动按钮
- **停止隧道**: 选择隧道后点击"停止隧道"或使用行内停止按钮
- **编辑隧道**: 选择隧道后点击"编辑隧道"修改配置
- **删除隧道**: 选择隧道后点击"删除隧道"

#### 3. 批量操作

- **启动所有**: 一键启动所有配置的隧道
- **停止所有**: 一键停止所有运行的隧道

### 高级功能

#### 端口占用处理

当本地端口被占用时，系统会自动弹出对话框提供解决方案：

1. **更换端口**: 自动查找可用端口并更新配置
2. **终止进程**: 终止占用端口的进程（需确认）
3. **重试**: 等待端口释放后重试连接

#### 网络性能测试

在隧道编辑对话框中，可以测试：
- **连接测试**: 验证SSH连接是否正常
- **延迟测试**: 测量网络延迟
- **带宽测试**: 测量可用带宽
- **丢包率**: 测量网络稳定性

#### 配置管理

##### 导出配置
1. 进入"设置"标签页
2. 点击"导出配置"
3. 选择要导出的隧道
4. 选择保存位置
5. 确认导出

##### 导入配置
1. 进入"设置"标签页
2. 点击"导入配置"
3. 选择配置文件
4. 预览配置内容
5. 确认导入

### 常见使用场景

#### 1. 访问远程数据库
```
隧道名称: 开发数据库
SSH主机: 192.168.1.100
本地端口: 3306
远程主机: 127.0.0.1
远程端口: 3306
```

#### 2. 访问远程Web服务
```
隧道名称: 测试环境
SSH主机: server.example.com
本地端口: 8080
远程主机: 192.168.1.200
远程端口: 80
```

#### 3. 访问远程Redis
```
隧道名称: Redis隧道
SSH主机: redis-server.com
本地端口: 6379
远程主机: 127.0.0.1
远程端口: 6379
```

## 🔧 配置说明

### 配置文件位置
- **Windows**: `%APPDATA%/sshproxy/config/tunnels.json`
- **Linux/macOS**: `~/.config/sshproxy/config/tunnels.json`

### 配置文件格式
```json
{
  "tunnels": [
    {
      "name": "示例隧道",
      "ssh_host": "192.168.1.100",
      "ssh_port": 22,
      "ssh_username": "user",
      "ssh_password": "",
      "ssh_key_file": "/path/to/key",
      "local_host": "127.0.0.1",
      "local_port": 8080,
      "remote_host": "127.0.0.1",
      "remote_port": 80,
      "tunnel_type": "local",
      "socks5_bind_address": "0.0.0.0",
      "socks5_auth_enabled": false,
      "socks5_username": "",
      "socks5_password": "",
      "http_proxy_port": 8080,
      "http_auth_enabled": false,
      "http_username": "",
      "http_password": "",
      "max_connections": 5
    }
  ],
  "settings": {
    "auto_start": false,
    "minimize_to_tray": true,
    "check_interval": 5
  }
}
```

### 应用设置
- **auto_start**: 是否自动启动所有隧道
- **minimize_to_tray**: 是否最小化到系统托盘
- **check_interval**: 状态检查间隔（秒）

### 隧道类型说明
| 类型 | tunnel_type值 | 说明 |
|------|---------------|------|
| 本地端口转发 | `local` | 传统SSH端口转发 |
| SOCKS5代理 | `socks5` | 支持局域网共享，绑定0.0.0.0 |
| HTTP代理 | `http` | HTTP CONNECT模式，不依赖局域网 |

### SOCKS5代理配置
- **socks5_bind_address**: 绑定地址，`0.0.0.0`表示接受所有网卡连接
- **socks5_auth_enabled**: 是否启用RFC 1929认证
- **socks5_username/socks5_password**: 认证凭据

### HTTP代理配置
- **http_proxy_port**: HTTP代理监听端口（默认8080）
- **http_auth_enabled**: 是否启用Basic认证
- **http_username/http_password**: Basic认证凭据

### 连接池配置
- **max_connections**: 最大并发连接数（1-20，默认5）

## 📋 命令行参数

```bash
python main.py [选项]

选项:
  --version              显示版本信息
  --debug               启用调试模式
  --config FILE         指定配置文件路径
  --log-level LEVEL     设置日志级别 (DEBUG/INFO/WARNING/ERROR)
  --no-gui              不启动GUI界面
  --auto-start          自动启动标记为auto_start的隧道
```

### 示例
```bash
# 启用调试模式
python main.py --debug

# 使用自定义配置文件
python main.py --config /path/to/custom.json

# 设置日志级别
python main.py --log-level DEBUG

# 自动启动隧道（无GUI）
python main.py --no-gui --auto-start
```

## 🐛 故障排除

### 常见问题

#### 1. 连接失败
- 检查SSH服务器地址和端口
- 验证用户名和密码/密钥
- 确认网络连接正常
- 检查防火墙设置

#### 2. 端口占用
- 使用"检查端口"功能检测
- 终止占用进程或更换端口
- 检查是否有其他SSH隧道在使用相同端口

#### 3. 认证失败
- 确认SSH密钥文件路径正确
- 检查密钥文件权限（Linux/macOS）
- 验证密码是否正确
- 确认SSH服务器允许密钥/密码认证

#### 4. GUI启动失败
- 确认PyQt5正确安装
- 检查系统是否支持GUI
- 尝试使用`--no-gui`参数运行

### 日志查看
1. 进入"日志查看"标签页
2. 选择日志文件
3. 查看详细错误信息

### 日志文件位置
- **Windows**: `%APPDATA%/sshproxy/logs/`
- **Linux/macOS**: `~/.config/sshproxy/logs/`

## 🛠️ 开发说明

### 项目结构
```
sshproxy/
├── main.py                 # 主程序入口
├── requirements.txt        # 依赖包列表
├── start.sh               # Linux/macOS启动脚本
├── start.bat              # Windows启动脚本
├── src/
│   ├── __init__.py
│   ├── ssh_tunnel.py       # SSH隧道核心功能
│   ├── gui_main.py         # 主界面
│   ├── config_manager.py   # 配置管理
│   ├── config_import_export.py  # 配置导入导出
│   └── logger.py           # 日志系统
├── config/
│   └── tunnels.json        # 默认配置文件
├── docs/                   # 文档目录
└── logs/                   # 日志目录
```

### 核心模块

#### ssh_tunnel.py
- `SSHTunnel`: 单个SSH隧道实现
- `TunnelManager`: 多隧道管理器
- `PortChecker`: 端口占用检测
- `NetworkTester`: 网络性能测试

#### gui_main.py
- `MainWindow`: 主窗口界面
- `TunnelEditDialog`: 隧道编辑对话框
- `LogViewerWidget`: 日志查看组件
- `SettingsWidget`: 设置页面组件

#### config_manager.py
- `ConfigManager`: 配置文件管理
- `TunnelGroup`: 隧道分组管理
- `MultiTunnelManager`: 多隧道扩展管理

### 扩展开发
1. 添加新的隧道类型
2. 实现自定义认证方式
3. 添加新的网络测试功能
4. 扩展配置选项

## 📝 更新日志

### v1.0.0 (2025-11-15)
- 初始版本发布
- 基本SSH隧道管理功能
- 图形化用户界面
- 配置导入导出功能
- 端口占用检测和解决
- 网络性能测试功能
- 系统托盘集成
- 跨平台启动脚本

## 🤝 贡献指南

欢迎提交Issue和Pull Request！

1. Fork 项目
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 开启 Pull Request

## 📄 许可证

本项目采用 MIT 许可证 - 查看 [LICENSE](LICENSE) 文件了解详情。

## 📞 联系方式

- 项目主页: https://github.com/napoler/sshproxy
- 问题反馈: https://github.com/napoler/sshproxy/issues
- 邮箱: your-email@example.com

## 🙏 致谢

感谢以下开源项目：
- [PyQt5](https://www.riverbankcomputing.com/software/pyqt/) - GUI框架
- [Paramiko](https://www.paramiko.org/) - SSH库
- [psutil](https://psutil.readthedocs.io/) - 系统和进程工具库