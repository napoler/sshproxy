# SSH隧道管理器开发文档

## 目录
1. [项目概述](#项目概述)
2. [架构设计](#架构设计)
3. [核心模块](#核心模块)
4. [API文档](#api文档)
5. [配置管理](#配置管理)
6. [日志系统](#日志系统)
7. [错误处理](#错误处理)
8. [性能监控](#性能监控)
9. [开发指南](#开发指南)
10. [部署说明](#部署说明)

## 项目概述

SSH隧道管理器是一个基于Python和PyQt5开发的图形化SSH端口转发管理工具，支持多隧道管理、性能监控、端口占用检测等功能。

### 主要功能
- 图形化管理SSH隧道配置
- 实时监控隧道连接状态
- 端口占用检测和解决方案
- 性能指标监控（延迟、带宽、丢包率）
- 隧道分组管理
- 配置导入导出
- 日志记录和查看

### 技术栈
- **GUI框架**: PyQt5
- **SSH连接**: Paramiko
- **系统监控**: psutil
- **配置管理**: JSON
- **日志系统**: Python logging

## 架构设计

### 整体架构
```
┌─────────────────────────────────────────────────────────┐
│                   GUI层 (PyQt5)                        │
├─────────────────────────────────────────────────────────┤
│                   业务逻辑层                            │
│  ┌─────────────┐ ┌─────────────┐ ┌──────────────────┐  │
│  │ 隧道管理器   │ │ 配置管理器   │ │ 性能监控器       │  │
│  └─────────────┘ └─────────────┘ └──────────────────┘  │
├─────────────────────────────────────────────────────────┤
│                   核心功能层                            │
│  ┌─────────────┐ ┌─────────────┐ ┌──────────────────┐  │
│  │ SSH隧道     │ │ 端口检查器   │ │ 网络测试器       │  │
│  └─────────────┘ └─────────────┘ └──────────────────┘  │
├─────────────────────────────────────────────────────────┤
│                   基础设施层                            │
│  ┌─────────────┐ ┌─────────────┐ ┌──────────────────┐  │
│  │ 日志系统     │ │ 配置存储     │ │ 网络通信         │  │
│  └─────────────┘ └─────────────┘ └──────────────────┘  │
└─────────────────────────────────────────────────────────┘
```

### 模块关系
- `gui_main.py`: 主界面和用户交互
- `ssh_tunnel.py`: SSH隧道核心功能
- `config_manager.py`: 配置和组管理
- `logger.py`: 日志记录系统

## 核心模块

### SSH隧道模块 (ssh_tunnel.py)

#### TunnelStatus 枚举
```python
class TunnelStatus(Enum):
    STOPPED = "已停止"
    CONNECTING = "连接中"
    CONNECTED = "已连接"
    ERROR = "错误"
    PORT_OCCUPIED = "端口占用"
```

#### TunnelConfig 数据类
```python
@dataclass
class TunnelConfig:
    name: str                    # 隧道名称
    ssh_host: str               # SSH服务器地址
    ssh_port: int = 22          # SSH端口
    ssh_username: str = ""      # SSH用户名
    ssh_password: str = ""      # SSH密码
    ssh_key_file: str = ""      # SSH密钥文件
    local_host: str = "127.0.0.1"  # 本地监听地址
    local_port: int = 0         # 本地监听端口
    remote_host: str = "127.0.0.1" # 远程目标地址
    remote_port: int = 0        # 远程目标端口
    auto_start: bool = False    # 自动启动
```

#### SSHTunnel 类
核心隧道管理类，负责：
- SSH连接建立和维护
- 端口转发设置
- 连接状态监控
- 性能指标收集

#### TunnelManager 类
隧道管理器，负责：
- 多隧道生命周期管理
- 状态变更通知
- 批量操作支持

### 端口检查模块

#### PortChecker 类
提供端口占用检测和解决方案：
```python
@staticmethod
def check_port_occupied(host: str, port: int) -> PortInfo:
    """检查端口是否被占用"""

@staticmethod
def find_available_port(host: str, start_port: int, max_attempts: int = 10) -> int:
    """查找可用端口"""

@staticmethod
def get_port_solutions(port_info: PortInfo) -> List[str]:
    """获取端口占用解决方案"""
```

### 配置管理模块 (config_manager.py)

#### ConfigManager 类
配置文件管理：
- JSON格式配置存储
- 隧道配置CRUD操作
- 配置导入导出

#### MultiTunnelManager 类
多隧道管理器扩展：
- 隧道分组管理
- 批量操作支持
- 配置持久化

### 日志系统 (logger.py)

#### Logger 类
统一的日志管理：
- 文件和控制台输出
- 日志级别控制
- 自动日志轮转
- 旧日志清理

## API文档

### SSHTunnel API

#### 构造函数
```python
def __init__(self, config: TunnelConfig, status_callback: Optional[Callable] = None):
    """
    初始化SSH隧道
    Args:
        config: 隧道配置
        status_callback: 状态变更回调函数
    """
```

#### 主要方法
```python
def start(self) -> bool:
    """启动隧道，返回是否成功"""

def stop(self):
    """停止隧道"""

def is_active(self) -> bool:
    """检查隧道是否活跃"""

def test_connection(self) -> bool:
    """测试连接"""

def get_metrics(self) -> TunnelMetrics:
    """获取性能指标"""
```

### TunnelManager API

#### 隧道管理
```python
def add_tunnel(self, config: TunnelConfig) -> bool:
    """添加隧道"""

def remove_tunnel(self, name: str) -> bool:
    """移除隧道"""

def start_tunnel(self, name: str) -> bool:
    """启动指定隧道"""

def stop_tunnel(self, name: str) -> bool:
    """停止指定隧道"""
```

#### 批量操作
```python
def start_all(self) -> int:
    """启动所有隧道，返回成功数量"""

def stop_all(self):
    """停止所有隧道"""

def test_all(self) -> Dict[str, bool]:
    """测试所有隧道"""
```

#### 状态查询
```python
def get_tunnel_status(self, name: str) -> Optional[TunnelStatus]:
    """获取隧道状态"""

def get_all_status(self) -> Dict[str, dict]:
    """获取所有隧道状态"""

def get_all_metrics(self) -> Dict[str, TunnelMetrics]:
    """获取所有隧道性能指标"""
```

### 回调函数

#### 状态变更回调
```python
def status_callback(tunnel_name: str, status: TunnelStatus, error_msg: str = ""):
    """隧道状态变更时调用"""
```

#### 性能指标回调
```python
def metrics_callback(tunnel_name: str, metrics: TunnelMetrics):
    """性能指标更新时调用"""
```

## 配置管理

### 配置文件结构
```json
{
  "tunnels": [
    {
      "name": "隧道名称",
      "ssh_host": "服务器地址",
      "ssh_port": 22,
      "ssh_username": "用户名",
      "ssh_password": "密码",
      "ssh_key_file": "密钥文件路径",
      "local_host": "127.0.0.1",
      "local_port": 8080,
      "remote_host": "127.0.0.1",
      "remote_port": 80,
      "auto_start": false
    }
  ],
  "groups": {
    "组名": {
      "name": "组名",
      "tunnels": ["隧道1", "隧道2"]
    }
  },
  "settings": {
    "auto_start": false,
    "minimize_to_tray": true,
    "check_interval": 5,
    "window_width": 800,
    "window_height": 600
  }
}
```

### 配置操作示例
```python
# 创建配置管理器
config_manager = ConfigManager("config/tunnels.json")

# 加载隧道配置
tunnels = config_manager.load_tunnels()

# 添加新隧道
new_tunnel = TunnelConfig(
    name="测试隧道",
    ssh_host="example.com",
    ssh_username="user",
    ssh_password="password",
    local_port=8080,
    remote_port=80
)
config_manager.add_tunnel(new_tunnel)

# 导出配置
config_manager.export_config("backup.json", tunnels)

# 导入配置
imported_tunnels = config_manager.import_config("backup.json")
```

## 日志系统

### 日志级别
- **DEBUG**: 调试信息
- **INFO**: 一般信息
- **WARNING**: 警告信息
- **ERROR**: 错误信息

### 日志文件管理
- 按日期自动创建日志文件
- 默认保留30天的日志
- 支持手动清理旧日志

### 日志使用示例
```python
# 获取日志实例
logger = Logger("logs")

# 记录不同级别的日志
logger.info("应用启动")
logger.warning("配置文件不存在，使用默认配置")
logger.error("SSH连接失败")

# 记录隧道操作
logger.log_tunnel_action("启动", "测试隧道")
logger.log_tunnel_error("测试隧道", "连接超时")

# 记录配置操作
logger.log_config_action("导入配置", "backup.json")
```

## 错误处理

### 常见错误类型
1. **连接错误**
   - SSH服务器不可达
   - 认证失败
   - 网络超时

2. **端口错误**
   - 端口被占用
   - 端口权限不足
   - 端口范围错误

3. **配置错误**
   - 配置文件格式错误
   - 必要参数缺失
   - 参数值无效

### 错误处理策略
```python
try:
    tunnel.start()
except Exception as e:
    # 记录错误日志
    logger.error(f"启动隧道失败: {e}")
    
    # 更新状态
    tunnel._update_status(TunnelStatus.ERROR, str(e))
    
    # 提供解决方案
    if "Address already in use" in str(e):
        solutions = PortChecker.get_port_solutions(port_info)
        show_error_dialog("端口占用", "\\n".join(solutions))
```

### 端口占用解决方案
1. **终止占用进程**
   - Windows: `taskkill /PID <pid> /F`
   - Linux/Mac: `kill -9 <pid>`

2. **更换端口**
   - 自动查找可用端口
   - 提供端口选择界面

3. **等待释放**
   - 定期检查端口状态
   - 自动重试连接

## 性能监控

### 监控指标
- **延迟**: ping延迟（毫秒）
- **带宽**: 上传/下载速度（KB/s）
- **丢包率**: 网络丢包百分比
- **连接时间**: 建立连接耗时
- **运行时间**: 隧道持续运行时间
- **数据传输**: 累计传输数据量

### 性能测试实现
```python
class NetworkTester:
    @staticmethod
    def ping(host: str, port: int = 22, count: int = 4) -> Tuple[float, float]:
        """测试延迟和丢包率"""
        
    @staticmethod
    def test_connection_speed(host: str, port: int, timeout: int = 10) -> float:
        """测试连接时间"""
        
    @staticmethod
    def test_bandwidth(host: str, port: int, test_size: int = 1024*1024) -> Tuple[float, float]:
        """测试带宽"""
```

### 监控数据更新
- 每2秒更新连接状态
- 每60秒测试性能指标
- 异常情况立即上报

## 开发指南

### 环境搭建
```bash
# 创建虚拟环境
python -m venv venv
source venv/bin/activate  # Linux/Mac
# 或 venv\\Scripts\\activate  # Windows

# 安装依赖
pip install -r requirements.txt
```

### 代码规范
- 使用PEP 8代码风格
- 类型注解使用typing模块
- 文档字符串使用Google风格
- 异常处理要具体明确

### 测试策略
```python
# 单元测试示例
import unittest
from src.ssh_tunnel import TunnelConfig, SSHTunnel

class TestSSHTunnel(unittest.TestCase):
    def setUp(self):
        self.config = TunnelConfig(
            name="test",
            ssh_host="localhost",
            ssh_username="user",
            local_port=8080,
            remote_port=80
        )
        self.tunnel = SSHTunnel(self.config)
    
    def test_config_validation(self):
        """测试配置验证"""
        with self.assertRaises(ValueError):
            TunnelConfig(name="", ssh_host="localhost")
    
    def test_port_check(self):
        """测试端口检查"""
        port_info = PortChecker.check_port_occupied("127.0.0.1", 8080)
        self.assertIsInstance(port_info, PortInfo)

if __name__ == "__main__":
    unittest.main()
```

### 调试技巧
1. **启用调试日志**
   ```python
   logger = Logger("logs", logging.DEBUG)
   ```

2. **使用IDE调试器**
   - 设置断点
   - 监视变量
   - 单步执行

3. **性能分析**
   ```python
   import cProfile
   cProfile.run('main()', 'profile_output')
   ```

## 部署说明

### 打包发布
```bash
# 使用PyInstaller打包
pip install pyinstaller
pyinstaller --windowed --onefile main.py

# 或使用cx_Freeze
pip install cx_Freeze
python setup.py build
```

### 安装包制作
```bash
# Windows (使用NSIS)
makensis installer.nsi

# macOS (使用create-dmg)
create-dmg SSH隧道管理器.app

# Linux (使用AppImage)
python -m appimage main.py
```

### 系统服务配置
```ini
# systemd服务配置 /etc/systemd/system/sshproxy.service
[Unit]
Description=SSH隧道管理器
After=network.target

[Service]
Type=simple
User=youruser
WorkingDirectory=/path/to/sshproxy
ExecStart=/path/to/sshproxy/venv/bin/python main.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

### 常见问题解决

1. **依赖安装失败**
   ```bash
   # 更新pip
   pip install --upgrade pip
   
   # 使用国内镜像
   pip install -i https://pypi.tuna.tsinghua.edu.cn/simple -r requirements.txt
   ```

2. **SSH连接失败**
   - 检查网络连通性
   - 验证认证信息
   - 确认SSH服务状态

3. **GUI启动问题**
   - 检查PyQt5安装
   - 确认显示环境
   - 查看错误日志

## 版本历史

### v1.0.0 (当前版本)
- 基础SSH隧道管理功能
- 图形用户界面
- 配置管理
- 日志系统
- 端口占用检测
- 性能监控

### 计划功能
- [ ] 系统托盘集成
- [ ] 自动重连机制
- [ ] 更多认证方式支持
- [ ] 流量统计图表
- [ ] 多语言支持

## 贡献指南

1. Fork项目仓库
2. 创建功能分支
3. 提交代码变更
4. 推送到分支
5. 创建Pull Request

## 许可证

本项目采用MIT许可证，详见LICENSE文件。

## 联系方式

- 项目主页: https://github.com/yourusername/sshproxy
- 问题反馈: https://github.com/yourusername/sshproxy/issues
- 邮箱: your.email@example.com