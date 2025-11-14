# SSH隧道管理器详细开发文档

## 目录
1. [项目概述](#项目概述)
2. [系统架构](#系统架构)
3. [核心模块详解](#核心模块详解)
4. [数据结构设计](#数据结构设计)
5. [接口规范](#接口规范)
6. [异常处理机制](#异常处理机制)
7. [性能优化策略](#性能优化策略)
8. [安全考虑](#安全考虑)
9. [测试框架](#测试框架)
10. [部署与运维](#部署与运维)
11. [扩展开发](#扩展开发)
12. [最佳实践](#最佳实践)

## 项目概述

### 项目背景
SSH隧道管理器旨在解决开发运维工作中需要管理多个SSH隧道连接的痛点，提供图形化界面简化隧道配置和监控。

### 核心价值
- **简化操作**：图形化界面替代命令行操作
- **集中管理**：统一管理多个隧道连接
- **实时监控**：提供连接状态和性能指标
- **智能诊断**：自动检测和解决常见问题

### 技术选型理由

| 技术栈 | 选择理由 | 替代方案 |
|--------|----------|----------|
| Python | 生态丰富，跨平台支持好 | Go, Java, C++ |
| PyQt5 | 成熟稳定，功能完整 | PySide2, Tkinter, wxPython |
| Paramiko | SSH协议标准实现 | Fabric, AsyncSSH |
| psutil | 跨平台系统信息获取 | py-cpuinfo, osquery |

## 系统架构

### 分层架构详解

```
┌─────────────────────────────────────────────────────────────────┐
│                    表示层 (Presentation Layer)                   │
│  ┌─────────────────┐ ┌─────────────────┐ ┌──────────────────┐   │
│  │ 主窗口 (MainWindow) │ │ 对话框 (Dialogs)  │ │ 状态栏 (StatusBar) │   │
│  └─────────────────┘ └─────────────────┘ └──────────────────┘   │
├─────────────────────────────────────────────────────────────────┤
│                    业务逻辑层 (Business Logic Layer)               │
│  ┌─────────────────┐ ┌─────────────────┐ ┌──────────────────┐   │
│  │ 隧道管理器       │ │ 配置管理器       │ │ 性能监控器       │   │
│  │ (TunnelManager) │ │ (ConfigManager) │ │ (PerformanceMonitor)│   │
│  └─────────────────┘ └─────────────────┘ └──────────────────┘   │
├─────────────────────────────────────────────────────────────────┤
│                    服务层 (Service Layer)                        │
│  ┌─────────────────┐ ┌─────────────────┐ ┌──────────────────┐   │
│  │ SSH隧道服务      │ │ 网络检测服务     │ │ 日志服务         │   │
│  │ (SSHTunnel)     │ │ (NetworkTester) │ │ (Logger)         │   │
│  └─────────────────┘ └─────────────────┘ └──────────────────┘   │
├─────────────────────────────────────────────────────────────────┤
│                    数据访问层 (Data Access Layer)                 │
│  ┌─────────────────┐ ┌─────────────────┐ ┌──────────────────┐   │
│  │ 配置文件访问     │ │ 日志文件访问     │ │ 临时文件管理     │   │
│  │ (ConfigFile)    │ │ (LogFile)       │ │ (TempFileManager)│   │
│  └─────────────────┘ └─────────────────┘ └──────────────────┘   │
├─────────────────────────────────────────────────────────────────┤
│                    基础设施层 (Infrastructure Layer)               │
│  ┌─────────────────┐ ┌─────────────────┐ ┌──────────────────┐   │
│  │ 系统调用         │ │ 网络通信         │ │ 文件系统         │   │
│  │ (SystemCalls)   │ │ (NetworkIO)     │ │ (FileSystem)     │   │
│  └─────────────────┘ └─────────────────┘ └──────────────────┘   │
└─────────────────────────────────────────────────────────────────┘
```

### 组件交互图

```mermaid
graph TB
    A[MainWindow] --> B[TunnelManager]
    A --> C[ConfigManager]
    A --> D[Logger]
    
    B --> E[SSHTunnel]
    B --> F[PortChecker]
    B --> G[NetworkTester]
    
    C --> H[ConfigFile]
    D --> I[LogFile]
    
    E --> J[Paramiko]
    F --> K[psutil]
    G --> L[subprocess]
    
    subgraph "核心服务"
        E
        F
        G
    end
    
    subgraph "数据存储"
        H
        I
    end
    
    subgraph "外部依赖"
        J
        K
        L
    end
```

### 设计模式应用

1. **观察者模式**：状态变更通知
2. **工厂模式**：隧道对象创建
3. **策略模式**：不同认证方式
4. **单例模式**：配置管理器
5. **模板方法模式**：连接流程

## 核心模块详解

### SSH隧道模块 (ssh_tunnel.py)

#### 类层次结构

```python
# 基础数据类
@dataclass
class TunnelConfig:
    """隧道配置数据类"""
    
@dataclass  
class PortInfo:
    """端口信息数据类"""
    
@dataclass
class TunnelMetrics:
    """隧道性能指标数据类"""

# 核心服务类
class PortChecker:
    """端口检查工具类"""
    
class NetworkTester:
    """网络测试工具类"""
    
class SSHTunnel:
    """SSH隧道实现类"""
    
class TunnelManager:
    """隧道管理器类"""
```

#### SSHTunnel生命周期

```mermaid
stateDiagram-v2
    [*] --> STOPPED
    STOPPED --> CONNECTING: start()
    CONNECTING --> CONNECTED: 连接成功
    CONNECTING --> ERROR: 连接失败
    CONNECTING --> PORT_OCCUPIED: 端口占用
    CONNECTED --> MONITORING: 启动监控
    MONITORING --> CONNECTED: 正常运行
    MONITORING --> ERROR: 连接断开
    ERROR --> STOPPED: stop()
    PORT_OCCUPIED --> STOPPED: stop()
    CONNECTED --> STOPPED: stop()
    STOPPED --> [*]
```

#### 关键方法实现详解

##### 端口占用检测
```python
@staticmethod
def check_port_occupied(host: str, port: int) -> PortInfo:
    """
    端口占用检测实现原理：
    1. 尝试建立TCP连接
    2. 查询系统进程信息
    3. 分析网络连接状态
    """
    port_info = PortInfo(port)
    
    try:
        # 第一步：测试端口连通性
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.settimeout(1)
            result = sock.connect_ex((host, port))
            port_info.is_occupied = result == 0
        
        # 第二步：如果端口被占用，查找占用进程
        if port_info.is_occupied:
            for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
                try:
                    connections = proc.connections()
                    for conn in connections:
                        if (conn.laddr.port == port and 
                            conn.status == 'LISTEN' and
                            conn.type == socket.SOCK_STREAM):
                            port_info.process_id = proc.info['pid']
                            port_info.process_name = proc.info['name']
                            port_info.process_cmdline = ' '.join(
                                proc.info['cmdline'] or []
                            )
                            break
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue
    except Exception as e:
        logger.error(f"端口检测异常: {e}")
    
    return port_info
```

##### SSH连接建立
```python
def _connect_ssh(self) -> bool:
    """
    SSH连接建立流程：
    1. 创建SSH客户端
    2. 设置主机密钥策略
    3. 准备连接参数
    4. 建立连接
    5. 获取传输通道
    6. 测试网络质量
    """
    try:
        self._update_status(TunnelStatus.CONNECTING)
        
        # 性能测试：连接时间
        start_time = time.time()
        
        # 创建SSH客户端
        self.ssh_client = paramiko.SSHClient()
        self.ssh_client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        
        # 准备连接参数
        connect_kwargs = {
            "hostname": self.config.ssh_host,
            "port": self.config.ssh_port,
            "username": self.config.ssh_username,
            "timeout": 10,
            "allow_agent": False,  # 禁用SSH代理
            "look_for_keys": False  # 禁用自动密钥查找
        }
        
        # 认证方式选择
        if self.config.ssh_key_file:
            connect_kwargs["key_filename"] = self.config.ssh_key_file
        elif self.config.ssh_password:
            connect_kwargs["password"] = self.config.ssh_password
        else:
            raise ValueError("必须提供SSH密码或密钥文件")
        
        # 建立连接
        self.ssh_client.connect(**connect_kwargs)
        
        # 获取传输通道
        self.transport = self.ssh_client.get_transport()
        if not self.transport:
            raise Exception("无法获取SSH传输通道")
        
        # 记录连接时间
        connection_time = (time.time() - start_time) * 1000
        self.metrics.connection_time = connection_time
        
        # 网络质量测试
        self._test_network_quality()
        
        return True
        
    except Exception as e:
        self._update_status(TunnelStatus.ERROR, str(e))
        return False
```

### 配置管理模块 (config_manager.py)

#### 配置文件结构设计

```json
{
  "version": "1.0",
  "created_at": "2024-01-01T00:00:00Z",
  "updated_at": "2024-01-01T12:00:00Z",
  "tunnels": [
    {
      "id": "uuid-string",
      "name": "隧道名称",
      "description": "隧道描述",
      "ssh_host": "example.com",
      "ssh_port": 22,
      "ssh_username": "user",
      "auth_type": "password|key",
      "ssh_password": "encrypted-password",
      "ssh_key_file": "/path/to/key",
      "local_host": "127.0.0.1",
      "local_port": 8080,
      "remote_host": "127.0.0.1",
      "remote_port": 80,
      "auto_start": false,
      "tags": ["development", "database"],
      "created_at": "2024-01-01T00:00:00Z",
      "updated_at": "2024-01-01T12:00:00Z"
    }
  ],
  "groups": {
    "group-id": {
      "id": "group-id",
      "name": "组名称",
      "description": "组描述", 
      "tunnels": ["tunnel-id-1", "tunnel-id-2"],
      "auto_start": false,
      "created_at": "2024-01-01T00:00:00Z"
    }
  },
  "settings": {
    "auto_start": false,
    "minimize_to_tray": true,
    "check_interval": 5,
    "log_level": "INFO",
    "max_log_files": 30,
    "window_geometry": {
      "width": 1000,
      "height": 700,
      "x": 100,
      "y": 100
    },
    "theme": "light|dark|auto"
  }
}
```

#### 配置验证机制

```python
class ConfigValidator:
    """配置验证器"""
    
    @staticmethod
    def validate_tunnel_config(config: dict) -> List[str]:
        """验证隧道配置，返回错误列表"""
        errors = []
        
        # 必填字段验证
        required_fields = ['name', 'ssh_host', 'local_port', 'remote_port']
        for field in required_fields:
            if not config.get(field):
                errors.append(f"缺少必填字段: {field}")
        
        # 端口范围验证
        local_port = config.get('local_port', 0)
        if not (1 <= local_port <= 65535):
            errors.append("本地端口必须在1-65535范围内")
        
        remote_port = config.get('remote_port', 0)
        if not (1 <= remote_port <= 65535):
            errors.append("远程端口必须在1-65535范围内")
        
        # SSH端口验证
        ssh_port = config.get('ssh_port', 22)
        if not (1 <= ssh_port <= 65535):
            errors.append("SSH端口必须在1-65535范围内")
        
        # 认证信息验证
        auth_type = config.get('auth_type', 'password')
        if auth_type == 'password' and not config.get('ssh_password'):
            errors.append("密码认证需要提供密码")
        elif auth_type == 'key' and not config.get('ssh_key_file'):
            errors.append("密钥认证需要提供密钥文件路径")
        
        # 主机地址格式验证
        ssh_host = config.get('ssh_host', '')
        if not ConfigValidator._is_valid_host(ssh_host):
            errors.append("SSH主机地址格式无效")
        
        return errors
    
    @staticmethod
    def _is_valid_host(host: str) -> bool:
        """验证主机地址格式"""
        import re
        # IP地址或域名格式验证
        ip_pattern = r'^(?:(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\.){3}(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)$'
        domain_pattern = r'^(?:[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?(?:\.[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?)*)$'
        
        return bool(re.match(ip_pattern, host) or re.match(domain_pattern, host))
```

### 日志系统模块 (logger.py)

#### 日志架构设计

```python
class LogFormatter(logging.Formatter):
    """自定义日志格式化器"""
    
    def format(self, record):
        # 添加颜色支持（控制台输出）
        if hasattr(record, 'console_output') and record.console_output:
            color_map = {
                'DEBUG': '\033[36m',    # 青色
                'INFO': '\033[32m',     # 绿色
                'WARNING': '\033[33m',  # 黄色
                'ERROR': '\033[31m',    # 红色
                'CRITICAL': '\033[35m', # 紫色
            }
            reset = '\033[0m'
            color = color_map.get(record.levelname, '')
            record.levelname = f"{color}{record.levelname}{reset}"
        
        return super().format(record)

class Logger:
    """增强的日志管理器"""
    
    def __init__(self, log_dir: str = "logs", log_level: int = logging.INFO):
        self.log_dir = log_dir
        self.log_level = log_level
        self._ensure_log_dir()
        self._setup_loggers()
    
    def _setup_loggers(self):
        """设置多个日志记录器"""
        # 主日志记录器
        self.main_logger = self._create_logger(
            'sshproxy.main',
            'sshproxy_main.log',
            "主要操作日志"
        )
        
        # 隧道专用日志记录器
        self.tunnel_logger = self._create_logger(
            'sshproxy.tunnel',
            'sshproxy_tunnel.log', 
            "隧道操作日志"
        )
        
        # 性能监控日志记录器
        self.performance_logger = self._create_logger(
            'sshproxy.performance',
            'sshproxy_performance.log',
            "性能监控日志"
        )
        
        # 错误日志记录器
        self.error_logger = self._create_logger(
            'sshproxy.error',
            'sshproxy_error.log',
            "错误日志",
            level=logging.ERROR
        )
```

## 数据结构设计

### 隧道状态模型

```python
@dataclass
class TunnelState:
    """隧道完整状态信息"""
    # 基本信息
    tunnel_id: str
    name: str
    status: TunnelStatus
    
    # 连接信息
    ssh_host: str
    ssh_port: int
    local_address: str
    remote_address: str
    
    # 性能指标
    metrics: TunnelMetrics
    
    # 错误信息
    last_error: str = ""
    error_count: int = 0
    last_error_time: float = 0.0
    
    # 时间戳
    created_at: float = 0.0
    started_at: float = 0.0
    last_activity: float = 0.0
    
    # 连接统计
    total_connections: int = 0
    failed_connections: int = 0
    connection_uptime: float = 0.0
    
    def get_success_rate(self) -> float:
        """计算连接成功率"""
        total = self.total_connections
        if total == 0:
            return 0.0
        return ((total - self.failed_connections) / total) * 100
    
    def get_uptime_percentage(self) -> float:
        """计算正常运行时间百分比"""
        if self.created_at == 0:
            return 0.0
        
        total_time = time.time() - self.created_at
        if total_time == 0:
            return 0.0
            
        return (self.connection_uptime / total_time) * 100
```

### 配置数据模型

```python
from dataclasses import field, dataclass
from typing import Dict, List, Optional
from enum import Enum
import uuid
from datetime import datetime

class AuthType(Enum):
    PASSWORD = "password"
    KEY = "key"
    AGENT = "agent"

@dataclass
class TunnelConfig:
    # 基本标识
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    description: str = ""
    tags: List[str] = field(default_factory=list)
    
    # SSH连接配置
    ssh_host: str = ""
    ssh_port: int = 22
    ssh_username: str = ""
    auth_type: AuthType = AuthType.PASSWORD
    ssh_password: str = ""
    ssh_key_file: str = ""
    ssh_key_passphrase: str = ""
    
    # 端口转发配置
    local_host: str = "127.0.0.1"
    local_port: int = 0
    remote_host: str = "127.0.0.1"
    remote_port: int = 0
    
    # 高级选项
    auto_start: bool = False
    compression: bool = False
    keep_alive: bool = True
    keep_alive_interval: int = 60
    
    # 超时设置
    connection_timeout: int = 10
    command_timeout: int = 30
    
    # 重连设置
    auto_reconnect: bool = True
    max_reconnect_attempts: int = 3
    reconnect_delay: int = 5
    
    # 元数据
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    created_by: str = ""
    
    def __post_init__(self):
        """数据验证和后处理"""
        if not self.name:
            raise ValueError("隧道名称不能为空")
        
        if not self.ssh_host:
            raise ValueError("SSH主机地址不能为空")
        
        if not (1 <= self.local_port <= 65535):
            raise ValueError("本地端口必须在1-65535范围内")
        
        if not (1 <= self.remote_port <= 65535):
            raise ValueError("远程端口必须在1-65535范围内")
        
        if not (1 <= self.ssh_port <= 65535):
            raise ValueError("SSH端口必须在1-65535范围内")
    
    def to_dict(self) -> dict:
        """转换为字典格式"""
        return {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'tags': self.tags,
            'ssh_host': self.ssh_host,
            'ssh_port': self.ssh_port,
            'ssh_username': self.ssh_username,
            'auth_type': self.auth_type.value,
            'ssh_password': self._encrypt_sensitive_data(self.ssh_password),
            'ssh_key_file': self.ssh_key_file,
            'ssh_key_passphrase': self._encrypt_sensitive_data(self.ssh_key_passphrase),
            'local_host': self.local_host,
            'local_port': self.local_port,
            'remote_host': self.remote_host,
            'remote_port': self.remote_port,
            'auto_start': self.auto_start,
            'compression': self.compression,
            'keep_alive': self.keep_alive,
            'keep_alive_interval': self.keep_alive_interval,
            'connection_timeout': self.connection_timeout,
            'command_timeout': self.command_timeout,
            'auto_reconnect': self.auto_reconnect,
            'max_reconnect_attempts': self.max_reconnect_attempts,
            'reconnect_delay': self.reconnect_delay,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat(),
            'created_by': self.created_by
        }
    
    @classmethod
    def from_dict(cls, data: dict) -> 'TunnelConfig':
        """从字典创建配置对象"""
        # 解密敏感数据
        data['ssh_password'] = cls._decrypt_sensitive_data(data.get('ssh_password', ''))
        data['ssh_key_passphrase'] = cls._decrypt_sensitive_data(data.get('ssh_key_passphrase', ''))
        
        # 转换认证类型
        if 'auth_type' in data:
            data['auth_type'] = AuthType(data['auth_type'])
        
        # 转换时间
        if 'created_at' in data:
            data['created_at'] = datetime.fromisoformat(data['created_at'])
        if 'updated_at' in data:
            data['updated_at'] = datetime.fromisoformat(data['updated_at'])
        
        return cls(**data)
    
    @staticmethod
    def _encrypt_sensitive_data(data: str) -> str:
        """加密敏感数据（示例实现）"""
        # 实际项目中应使用更安全的加密方式
        import base64
        return base64.b64encode(data.encode()).decode()
    
    @staticmethod
    def _decrypt_sensitive_data(data: str) -> str:
        """解密敏感数据"""
        import base64
        try:
            return base64.b64decode(data.encode()).decode()
        except:
            return ""
```

## 接口规范

### 隧道管理接口

```python
from abc import ABC, abstractmethod
from typing import Protocol

class TunnelManagerInterface(Protocol):
    """隧道管理器接口协议"""
    
    def add_tunnel(self, config: TunnelConfig) -> bool:
        """添加隧道"""
        ...
    
    def remove_tunnel(self, tunnel_id: str) -> bool:
        """移除隧道"""
        ...
    
    def start_tunnel(self, tunnel_id: str) -> bool:
        """启动隧道"""
        ...
    
    def stop_tunnel(self, tunnel_id: str) -> bool:
        """停止隧道"""
        ...
    
    def get_tunnel_status(self, tunnel_id: str) -> Optional[TunnelState]:
        """获取隧道状态"""
        ...
    
    def list_tunnels(self) -> List[TunnelState]:
        """列出所有隧道状态"""
        ...

class ConfigManagerInterface(ABC):
    """配置管理器抽象基类"""
    
    @abstractmethod
    def load_config(self) -> dict:
        """加载配置"""
        pass
    
    @abstractmethod
    def save_config(self, config: dict) -> bool:
        """保存配置"""
        pass
    
    @abstractmethod
    def validate_config(self, config: dict) -> List[str]:
        """验证配置"""
        pass
```

### 事件系统接口

```python
from typing import Callable, Any
from enum import Enum

class EventType(Enum):
    TUNNEL_ADDED = "tunnel_added"
    TUNNEL_REMOVED = "tunnel_removed"
    TUNNEL_STARTED = "tunnel_started"
    TUNNEL_STOPPED = "tunnel_stopped"
    TUNNEL_ERROR = "tunnel_error"
    CONFIG_CHANGED = "config_changed"
    PERFORMANCE_UPDATE = "performance_update"

class Event:
    """事件对象"""
    
    def __init__(self, event_type: EventType, source: str, data: Any = None):
        self.event_type = event_type
        self.source = source
        self.data = data
        self.timestamp = time.time()

class EventListener(Protocol):
    """事件监听器协议"""
    
    def handle_event(self, event: Event) -> None:
        """处理事件"""
        ...

class EventBus:
    """事件总线"""
    
    def __init__(self):
        self._listeners: Dict[EventType, List[EventListener]] = {}
    
    def subscribe(self, event_type: EventType, listener: EventListener):
        """订阅事件"""
        if event_type not in self._listeners:
            self._listeners[event_type] = []
        self._listeners[event_type].append(listener)
    
    def unsubscribe(self, event_type: EventType, listener: EventListener):
        """取消订阅"""
        if event_type in self._listeners:
            try:
                self._listeners[event_type].remove(listener)
            except ValueError:
                pass
    
    def publish(self, event: Event):
        """发布事件"""
        listeners = self._listeners.get(event.event_type, [])
        for listener in listeners:
            try:
                listener.handle_event(event)
            except Exception as e:
                logger.error(f"事件处理错误: {e}")
```

## 异常处理机制

### 异常层次结构

```python
class SSHProxyException(Exception):
    """SSH隧道管理器基础异常"""
    def __init__(self, message: str, error_code: str = None):
        super().__init__(message)
        self.error_code = error_code
        self.timestamp = time.time()

class ConfigurationException(SSHProxyException):
    """配置相关异常"""
    pass

class ConnectionException(SSHProxyException):
    """连接相关异常"""
    pass

class PortOccupiedException(ConnectionException):
    """端口占用异常"""
    def __init__(self, port: int, process_info: dict = None):
        super().__init__(f"端口 {port} 被占用")
        self.port = port
        self.process_info = process_info or {}

class AuthenticationException(ConnectionException):
    """认证异常"""
    pass

class NetworkException(SSHProxyException):
    """网络相关异常"""
    pass

class ValidationException(SSHProxyException):
    """验证异常"""
    def __init__(self, message: str, field: str = None):
        super().__init__(message)
        self.field = field
```

### 异常处理策略

```python
class ExceptionHandler:
    """统一异常处理器"""
    
    def __init__(self, logger: Logger):
        self.logger = logger
        self.error_handlers = {
            ConfigurationException: self._handle_config_error,
            ConnectionException: self._handle_connection_error,
            PortOccupiedException: self._handle_port_occupied,
            AuthenticationException: self._handle_auth_error,
            NetworkException: self._handle_network_error,
            ValidationException: self._handle_validation_error
        }
    
    def handle_exception(self, exception: Exception, context: dict = None):
        """处理异常"""
        exception_type = type(exception)
        handler = self.error_handlers.get(exception_type, self._handle_generic_error)
        
        try:
            handler(exception, context or {})
        except Exception as e:
            self.logger.error(f"异常处理器错误: {e}")
            self._handle_generic_error(exception, context)
    
    def _handle_port_occupied(self, exception: PortOccupiedException, context: dict):
        """处理端口占用异常"""
        self.logger.warning(f"端口占用: {exception.port}")
        
        if exception.process_info:
            self.logger.info(f"占用进程: {exception.process_info}")
        
        # 生成解决方案
        solutions = PortChecker.get_port_solutions(
            PortInfo(exception.port, True, 
                    exception.process_info.get('name', ''),
                    exception.process_info.get('pid', 0),
                    exception.process_info.get('cmdline', ''))
        )
        
        # 发送事件通知
        event = Event(
            EventType.TUNNEL_ERROR,
            context.get('tunnel_name', 'unknown'),
            {
                'error': str(exception),
                'solutions': solutions,
                'port': exception.port
            }
        )
        
        event_bus.publish(event)
```

## 性能优化策略

### 连接池管理

```python
class ConnectionPool:
    """SSH连接池"""
    
    def __init__(self, max_connections: int = 10):
        self.max_connections = max_connections
        self._available_connections: List[paramiko.Transport] = []
        self._used_connections: Dict[str, paramiko.Transport] = {}
        self._connection_lock = threading.Lock()
    
    def get_connection(self, config: TunnelConfig) -> paramiko.Transport:
        """获取连接"""
        with self._connection_lock:
            # 查找现有连接
            connection_key = f"{config.ssh_host}:{config.ssh_port}:{config.ssh_username}"
            
            if connection_key in self._used_connections:
                return self._used_connections[connection_key]
            
            # 从可用连接中获取
            for i, conn in enumerate(self._available_connections):
                if self._is_connection_valid(conn, config):
                    self._available_connections.pop(i)
                    self._used_connections[connection_key] = conn
                    return conn
            
            # 创建新连接
            new_conn = self._create_connection(config)
            if new_conn:
                self._used_connections[connection_key] = new_conn
                return new_conn
            
            raise ConnectionException("无法创建SSH连接")
    
    def release_connection(self, config: TunnelConfig):
        """释放连接"""
        with self._connection_lock:
            connection_key = f"{config.ssh_host}:{config.ssh_port}:{config.ssh_username}"
            
            if connection_key in self._used_connections:
                conn = self._used_connections.pop(connection_key)
                
                if self._is_connection_healthy(conn):
                    self._available_connections.append(conn)
                else:
                    conn.close()
    
    def _is_connection_valid(self, conn: paramiko.Transport, config: TunnelConfig) -> bool:
        """验证连接是否有效"""
        if not conn.is_active():
            return False
        
        # 检查连接参数是否匹配
        return (conn.getpeername()[0] == config.ssh_host and
                conn.getpeername()[1] == config.ssh_port)
    
    def _is_connection_healthy(self, conn: paramiko.Transport) -> bool:
        """检查连接健康状态"""
        try:
            return conn.is_active() and conn.is_authenticated()
        except:
            return False
```

### 缓存机制

```python
from functools import lru_cache
import time
from typing import Dict, Any

class CacheManager:
    """缓存管理器"""
    
    def __init__(self, ttl: int = 300):  # 默认5分钟过期
        self.ttl = ttl
        self._cache: Dict[str, Dict[str, Any]] = {}
        self._lock = threading.RLock()
    
    def get(self, key: str) -> Any:
        """获取缓存值"""
        with self._lock:
            if key in self._cache:
                item = self._cache[key]
                if time.time() - item['timestamp'] < self.ttl:
                    return item['value']
                else:
                    del self._cache[key]
            return None
    
    def set(self, key: str, value: Any):
        """设置缓存值"""
        with self._lock:
            self._cache[key] = {
                'value': value,
                'timestamp': time.time()
            }
    
    def clear(self):
        """清空缓存"""
        with self._lock:
            self._cache.clear()
    
    def cleanup_expired(self):
        """清理过期缓存"""
        with self._lock:
            current_time = time.time()
            expired_keys = [
                key for key, item in self._cache.items()
                if current_time - item['timestamp'] >= self.ttl
            ]
            for key in expired_keys:
                del self._cache[key]

# 使用示例
cache = CacheManager(ttl=60)  # 1分钟过期

@lru_cache(maxsize=128)
def get_host_info(host: str) -> dict:
    """获取主机信息（带缓存）"""
    # 实际的主机信息获取逻辑
    return {"host": host, "info": "some info"}
```

### 异步操作优化

```python
import asyncio
from concurrent.futures import ThreadPoolExecutor

class AsyncTunnelManager:
    """异步隧道管理器"""
    
    def __init__(self, max_workers: int = 4):
        self.executor = ThreadPoolExecutor(max_workers=max_workers)
        self.loop = asyncio.get_event_loop()
    
    async def start_tunnel_async(self, config: TunnelConfig) -> bool:
        """异步启动隧道"""
        try:
            # 在线程池中执行同步操作
            result = await self.loop.run_in_executor(
                self.executor,
                self._start_tunnel_sync,
                config
            )
            return result
        except Exception as e:
            logger.error(f"异步启动隧道失败: {e}")
            return False
    
    def _start_tunnel_sync(self, config: TunnelConfig) -> bool:
        """同步启动隧道（在线程池中执行）"""
        # 原有的同步启动逻辑
        tunnel = SSHTunnel(config)
        return tunnel.start()
    
    async def start_multiple_tunnels(self, configs: List[TunnelConfig]) -> Dict[str, bool]:
        """并发启动多个隧道"""
        tasks = [
            self.start_tunnel_async(config) 
            for config in configs
        ]
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        return {
            config.name: (result if not isinstance(result, Exception) else False)
            for config, result in zip(configs, results)
        }
    
    async def monitor_tunnels(self, tunnels: List[SSHTunnel]):
        """异步监控隧道状态"""
        while True:
            try:
                # 并发检查所有隧道状态
                tasks = [
                    self.loop.run_in_executor(
                        self.executor,
                        tunnel.is_active
                    )
                    for tunnel in tunnels
                ]
                
                statuses = await asyncio.gather(*tasks)
                
                # 处理状态变更
                for tunnel, is_active in zip(tunnels, statuses):
                    if not is_active and tunnel.status == TunnelStatus.CONNECTED:
                        # 触发重连逻辑
                        await self._handle_tunnel_disconnection(tunnel)
                
                # 等待下次检查
                await asyncio.sleep(5)
                
            except Exception as e:
                logger.error(f"监控循环错误: {e}")
                await asyncio.sleep(5)
```

## 安全考虑

### 敏感信息保护

```python
import cryptography.fernet
from cryptography.fernet import Fernet
import keyring
import os

class SecurityManager:
    """安全管理器"""
    
    def __init__(self):
        self.key = self._get_or_create_encryption_key()
        self.cipher = Fernet(self.key)
    
    def _get_or_create_encryption_key(self) -> bytes:
        """获取或创建加密密钥"""
        # 使用系统密钥环存储密钥
        service_name = "sshproxy"
        key_name = "encryption_key"
        
        key = keyring.get_password(service_name, key_name)
        if key is None:
            key = Fernet.generate_key().decode()
            keyring.set_password(service_name, key_name, key)
        
        return key.encode()
    
    def encrypt_password(self, password: str) -> str:
        """加密密码"""
        if not password:
            return ""
        
        encrypted = self.cipher.encrypt(password.encode())
        return encrypted.decode()
    
    def decrypt_password(self, encrypted_password: str) -> str:
        """解密密码"""
        if not encrypted_password:
            return ""
        
        try:
            decrypted = self.cipher.decrypt(encrypted_password.encode())
            return decrypted.decode()
        except Exception:
            return ""
    
    def secure_delete_file(self, file_path: str):
        """安全删除文件"""
        try:
            # 多次覆写文件内容
            file_size = os.path.getsize(file_path)
            with open(file_path, 'wb') as f:
                for _ in range(3):  # 覆写3次
                    f.write(os.urandom(file_size))
                    f.flush()
                    os.fsync(f.fileno())
            
            # 删除文件
            os.remove(file_path)
        except Exception as e:
            logger.error(f"安全删除文件失败: {e}")
```

### 权限控制

```python
import stat
import pwd
import grp

class PermissionManager:
    """权限管理器"""
    
    @staticmethod
    def set_secure_file_permissions(file_path: str):
        """设置安全的文件权限"""
        try:
            # 设置文件权限为仅所有者可读写 (600)
            os.chmod(file_path, stat.S_IRUSR | stat.S_IWUSR)
            
            # 检查文件所有者
            file_stat = os.stat(file_path)
            current_uid = os.getuid()
            
            if file_stat.st_uid != current_uid:
                # 尝试更改文件所有者
                os.chown(file_path, current_uid, -1)
                
        except Exception as e:
            logger.warning(f"设置文件权限失败: {e}")
    
    @staticmethod
    def check_config_file_security(config_path: str) -> List[str]:
        """检查配置文件安全性"""
        issues = []
        
        try:
            file_stat = os.stat(config_path)
            
            # 检查文件权限
            mode = file_stat.st_mode
            if mode & (stat.S_IRGRP | stat.S_IWGRP | stat.S_IROTH | stat.S_IWOTH):
                issues.append("配置文件权限过于宽松，建议设置为600")
            
            # 检查文件所有者
            current_uid = os.getuid()
            if file_stat.st_uid != current_uid:
                issues.append("配置文件所有者不是当前用户")
            
        except Exception as e:
            issues.append(f"无法检查配置文件权限: {e}")
        
        return issues
```

## 测试框架

### 单元测试

```python
import unittest
from unittest.mock import Mock, patch, MagicMock
import tempfile
import os

class TestSSHTunnel(unittest.TestCase):
    """SSH隧道单元测试"""
    
    def setUp(self):
        """测试前准备"""
        self.config = TunnelConfig(
            name="test_tunnel",
            ssh_host="localhost",
            ssh_username="testuser",
            ssh_password="testpass",
            local_port=8080,
            remote_port=80
        )
        self.tunnel = SSHTunnel(self.config)
    
    def tearDown(self):
        """测试后清理"""
        if self.tunnel:
            self.tunnel.stop()
    
    def test_config_validation(self):
        """测试配置验证"""
        # 测试无效配置
        with self.assertRaises(ValueError):
            TunnelConfig(name="", ssh_host="localhost")
        
        with self.assertRaises(ValueError):
            TunnelConfig(name="test", ssh_host="localhost", local_port=70000)
    
    @patch('paramiko.SSHClient')
    def test_ssh_connection_success(self, mock_ssh_client):
        """测试SSH连接成功"""
        # 模拟成功连接
        mock_client = Mock()
        mock_transport = Mock()
        mock_client.get_transport.return_value = mock_transport
        mock_ssh_client.return_value = mock_client
        
        result = self.tunnel._connect_ssh()
        self.assertTrue(result)
        self.assertEqual(self.tunnel.status, TunnelStatus.CONNECTED)
    
    @patch('paramiko.SSHClient')
    def test_ssh_connection_failure(self, mock_ssh_client):
        """测试SSH连接失败"""
        # 模拟连接失败
        mock_ssh_client.side_effect = Exception("Connection failed")
        
        result = self.tunnel._connect_ssh()
        self.assertFalse(result)
        self.assertEqual(self.tunnel.status, TunnelStatus.ERROR)
    
    def test_port_occupied_detection(self):
        """测试端口占用检测"""
        # 测试未占用端口
        port_info = PortChecker.check_port_occupied("127.0.0.1", 65432)
        self.assertIsInstance(port_info, PortInfo)
        self.assertFalse(port_info.is_occupied)
        
        # 测试占用端口解决方案
        if port_info.is_occupied:
            solutions = PortChecker.get_port_solutions(port_info)
            self.assertIsInstance(solutions, list)
            self.assertGreater(len(solutions), 0)

class TestConfigManager(unittest.TestCase):
    """配置管理器测试"""
    
    def setUp(self):
        """测试前准备"""
        self.temp_dir = tempfile.mkdtemp()
        self.config_file = os.path.join(self.temp_dir, "test_config.json")
        self.config_manager = ConfigManager(self.config_file)
    
    def tearDown(self):
        """测试后清理"""
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def test_save_and_load_config(self):
        """测试配置保存和加载"""
        # 创建测试配置
        test_config = {
            "tunnels": [
                {
                    "name": "test_tunnel",
                    "ssh_host": "localhost",
                    "ssh_port": 22,
                    "ssh_username": "testuser",
                    "local_port": 8080,
                    "remote_port": 80
                }
            ],
            "settings": {
                "auto_start": False,
                "check_interval": 5
            }
        }
        
        # 保存配置
        result = self.config_manager.save_config(test_config)
        self.assertTrue(result)
        
        # 加载配置
        loaded_config = self.config_manager.load_config()
        self.assertEqual(loaded_config["tunnels"][0]["name"], "test_tunnel")
        self.assertEqual(loaded_config["settings"]["check_interval"], 5)
    
    def test_config_validation(self):
        """测试配置验证"""
        # 测试无效配置
        invalid_config = {
            "tunnels": [
                {
                    "name": "",  # 无效：空名称
                    "ssh_host": "localhost",
                    "local_port": 8080,
                    "remote_port": 80
                }
            ]
        }
        
        validator = ConfigValidator()
        errors = validator.validate_tunnel_config(invalid_config["tunnels"][0])
        self.assertGreater(len(errors), 0)
        self.assertTrue(any("缺少必填字段" in error for error in errors))

class TestPerformance(unittest.TestCase):
    """性能测试"""
    
    def test_concurrent_tunnel_operations(self):
        """测试并发隧道操作"""
        import threading
        import time
        
        results = []
        
        def create_tunnel(index):
            config = TunnelConfig(
                name=f"test_tunnel_{index}",
                ssh_host="localhost",
                ssh_username="testuser",
                local_port=8080 + index,
                remote_port=80
            )
            tunnel = SSHTunnel(config)
            results.append(tunnel)
        
        # 创建多个线程
        threads = []
        start_time = time.time()
        
        for i in range(10):
            thread = threading.Thread(target=create_tunnel, args=(i,))
            threads.append(thread)
            thread.start()
        
        # 等待所有线程完成
        for thread in threads:
            thread.join()
        
        end_time = time.time()
        
        # 验证结果
        self.assertEqual(len(results), 10)
        self.assertLess(end_time - start_time, 5.0)  # 应在5秒内完成
        
        # 清理
        for tunnel in results:
            tunnel.stop()

if __name__ == '__main__':
    # 创建测试套件
    test_suite = unittest.TestSuite()
    
    # 添加测试用例
    test_suite.addTest(unittest.makeSuite(TestSSHTunnel))
    test_suite.addTest(unittest.makeSuite(TestConfigManager))
    test_suite.addTest(unittest.makeSuite(TestPerformance))
    
    # 运行测试
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(test_suite)
    
    # 输出测试结果
    if result.wasSuccessful():
        print("所有测试通过")
    else:
        print(f"测试失败: {len(result.failures)} 个失败, {len(result.errors)} 个错误")
```

### 集成测试

```python
import pytest
import time
from threading import Event

class TestTunnelIntegration:
    """隧道集成测试"""
    
    @pytest.fixture
    def tunnel_manager(self):
        """测试夹具：隧道管理器"""
        manager = TunnelManager()
        yield manager
        manager.stop_all()
    
    @pytest.fixture
    def sample_config(self):
        """测试夹具：示例配置"""
        return TunnelConfig(
            name="integration_test",
            ssh_host="localhost",
            ssh_username="testuser",
            ssh_password="testpass",
            local_port=8080,
            remote_port=80
        )
    
    def test_tunnel_lifecycle(self, tunnel_manager, sample_config):
        """测试隧道完整生命周期"""
        # 添加隧道
        assert tunnel_manager.add_tunnel(sample_config)
        
        # 启动隧道
        assert tunnel_manager.start_tunnel(sample_config.name)
        
        # 等待连接建立
        time.sleep(2)
        
        # 检查状态
        status = tunnel_manager.get_tunnel_status(sample_config.name)
        assert status == TunnelStatus.CONNECTED
        
        # 停止隧道
        assert tunnel_manager.stop_tunnel(sample_config.name)
        
        # 检查状态
        status = tunnel_manager.get_tunnel_status(sample_config.name)
        assert status == TunnelStatus.STOPPED
    
    def test_multiple_tunnels(self, tunnel_manager):
        """测试多隧道管理"""
        configs = []
        
        # 创建多个隧道配置
        for i in range(5):
            config = TunnelConfig(
                name=f"test_tunnel_{i}",
                ssh_host="localhost",
                ssh_username="testuser",
                ssh_password="testpass",
                local_port=8080 + i,
                remote_port= 80
            )
            configs.append(config)
            tunnel_manager.add_tunnel(config)
        
        # 启动所有隧道
        success_count = tunnel_manager.start_all()
        assert success_count == len(configs)
        
        # 等待连接建立
        time.sleep(3)
        
        # 检查所有隧道状态
        for config in configs:
            status = tunnel_manager.get_tunnel_status(config.name)
            assert status == TunnelStatus.CONNECTED
        
        # 停止所有隧道
        tunnel_manager.stop_all()
        
        # 检查所有隧道状态
        for config in configs:
            status = tunnel_manager.get_tunnel_status(config.name)
            assert status == TunnelStatus.STOPPED

# 性能基准测试
class TestPerformanceBenchmarks:
    """性能基准测试"""
    
    def test_tunnel_creation_performance(self):
        """测试隧道创建性能"""
        import time
        
        start_time = time.time()
        
        for i in range(100):
            config = TunnelConfig(
                name=f"perf_test_{i}",
                ssh_host="localhost",
                ssh_username="testuser",
                local_port=8080 + i,
                remote_port=80
            )
            tunnel = SSHTunnel(config)
        
        end_time = time.time()
        creation_time = end_time - start_time
        
        # 验证性能：100个隧道创建应在1秒内完成
        assert creation_time < 1.0
        print(f"创建100个隧道耗时: {creation_time:.3f}秒")
    
    def test_port_check_performance(self):
        """测试端口检查性能"""
        import time
        
        start_time = time.time()
        
        for port in range(1, 1000):
            PortChecker.check_port_occupied("127.0.0.1", port)
        
        end_time = time.time()
        check_time = end_time - start_time
        
        # 验证性能：检查1000个端口应在5秒内完成
        assert check_time < 5.0
        print(f"检查1000个端口耗时: {check_time:.3f}秒")
```

## 部署与运维

### Docker部署

```dockerfile
# Dockerfile
FROM python:3.9-slim

# 设置工作目录
WORKDIR /app

# 安装系统依赖
RUN apt-get update && apt-get install -y \
    gcc \
    libffi-dev \
    libssl-dev \
    && rm -rf /var/lib/apt/lists/*

# 复制依赖文件
COPY requirements.txt .

# 安装Python依赖
RUN pip install --no-cache-dir -r requirements.txt

# 复制应用代码
COPY . .

# 创建非root用户
RUN useradd -m -u 1000 sshproxy && \
    chown -R sshproxy:sshproxy /app

USER sshproxy

# 暴露端口（如果需要Web界面）
EXPOSE 8080

# 设置环境变量
ENV PYTHONPATH=/app
ENV SSHPROXY_CONFIG_DIR=/app/config

# 启动命令
CMD ["python", "main.py"]
```

```yaml
# docker-compose.yml
version: '3.8'

services:
  sshproxy:
    build: .
    container_name: sshproxy
    restart: unless-stopped
    ports:
      - "8080:8080"  # 如果有Web界面
    volumes:
      - ./config:/app/config
      - ./logs:/app/logs
      - ./data:/app/data
    environment:
      - PYTHONUNBUFFERED=1
      - SSHPROXY_LOG_LEVEL=INFO
    networks:
      - sshproxy-network

networks:
  sshproxy-network:
    driver: bridge
```

### 系统服务配置

```ini
# sshproxy.service
[Unit]
Description=SSH Tunnel Manager
Documentation=https://github.com/yourusername/sshproxy
After=network.target
Wants=network.target

[Service]
Type=simple
User=sshproxy
Group=sshproxy
WorkingDirectory=/opt/sshproxy
Environment=PYTHONPATH=/opt/sshproxy
ExecStart=/opt/sshproxy/venv/bin/python main.py
ExecReload=/bin/kill -HUP $MAINPID
Restart=always
RestartSec=10
StandardOutput=journal
StandardError=journal
SyslogIdentifier=sshproxy

# 安全设置
NoNewPrivileges=true
PrivateTmp=true
ProtectSystem=strict
ProtectHome=true
ReadWritePaths=/opt/sshproxy/config /opt/sshproxy/logs

[Install]
WantedBy=multi-user.target
```

### 监控配置

```yaml
# prometheus.yml
global:
  scrape_interval: 15s

scrape_configs:
  - job_name: 'sshproxy'
    static_configs:
      - targets: ['localhost:8080']
    metrics_path: /metrics
    scrape_interval: 30s
```

```python
# metrics.py
from prometheus_client import Counter, Histogram, Gauge, start_http_server
import time

# 定义指标
tunnel_operations = Counter(
    'sshproxy_tunnel_operations_total',
    'Total tunnel operations',
    ['operation', 'tunnel_name', 'status']
)

tunnel_uptime = Gauge(
    'sshproxy_tunnel_uptime_seconds',
    'Tunnel uptime in seconds',
    ['tunnel_name']
)

connection_duration = Histogram(
    'sshproxy_connection_duration_seconds',
    'Connection establishment duration',
    ['tunnel_name']
)

active_tunnels = Gauge(
    'sshproxy_active_tunnels',
    'Number of active tunnels'
)

class MetricsCollector:
    """指标收集器"""
    
    def __init__(self, tunnel_manager: TunnelManager):
        self.tunnel_manager = tunnel_manager
        self.start_metrics_server()
    
    def start_metrics_server(self, port: int = 8080):
        """启动指标服务器"""
        start_http_server(port)
    
    def record_tunnel_operation(self, operation: str, tunnel_name: str, status: str):
        """记录隧道操作"""
        tunnel_operations.labels(
            operation=operation,
            tunnel_name=tunnel_name,
            status=status
        ).inc()
    
    def update_tunnel_uptime(self, tunnel_name: str, uptime: float):
        """更新隧道运行时间"""
        tunnel_uptime.labels(tunnel_name=tunnel_name).set(uptime)
    
    def record_connection_duration(self, tunnel_name: str, duration: float):
        """记录连接持续时间"""
        connection_duration.labels(tunnel_name=tunnel_name).observe(duration)
    
    def update_active_tunnels(self, count: int):
        """更新活跃隧道数量"""
        active_tunnels.set(count)
```

## 扩展开发

### 插件系统

```python
from abc import ABC, abstractmethod
import importlib
import inspect
from typing import Dict, List, Type

class Plugin(ABC):
    """插件基类"""
    
    @property
    @abstractmethod
    def name(self) -> str:
        """插件名称"""
        pass
    
    @property
    @abstractmethod
    def version(self) -> str:
        """插件版本"""
        pass
    
    @abstractmethod
    def initialize(self, app_context: dict):
        """初始化插件"""
        pass
    
    @abstractmethod
    def cleanup(self):
        """清理插件资源"""
        pass

class PluginManager:
    """插件管理器"""
    
    def __init__(self):
        self.plugins: Dict[str, Plugin] = {}
        self.plugin_paths: List[str] = []
    
    def add_plugin_path(self, path: str):
        """添加插件搜索路径"""
        self.plugin_paths.append(path)
    
    def load_plugins(self):
        """加载所有插件"""
        for plugin_path in self.plugin_paths:
            self._load_plugins_from_path(plugin_path)
    
    def _load_plugins_from_path(self, path: str):
        """从路径加载插件"""
        import os
        import sys
        
        if path not in sys.path:
            sys.path.insert(0, path)
        
        for filename in os.listdir(path):
            if filename.endswith('.py') and not filename.startswith('_'):
                module_name = filename[:-3]
                try:
                    module = importlib.import_module(module_name)
                    self._load_plugin_classes(module)
                except Exception as e:
                    print(f"加载插件模块 {module_name} 失败: {e}")
    
    def _load_plugin_classes(self, module):
        """从模块加载插件类"""
        for name, obj in inspect.getmembers(module, inspect.isclass):
            if (issubclass(obj, Plugin) and 
                obj != Plugin and 
                not inspect.isabstract(obj)):
                
                try:
                    plugin_instance = obj()
                    self.register_plugin(plugin_instance)
                except Exception as e:
                    print(f"实例化插件 {name} 失败: {e}")
    
    def register_plugin(self, plugin: Plugin):
        """注册插件"""
        if plugin.name in self.plugins:
            print(f"插件 {plugin.name} 已存在，跳过注册")
            return
        
        self.plugins[plugin.name] = plugin
        print(f"注册插件: {plugin.name} v{plugin.version}")
    
    def initialize_plugins(self, app_context: dict):
        """初始化所有插件"""
        for plugin in self.plugins.values():
            try:
                plugin.initialize(app_context)
                print(f"初始化插件: {plugin.name}")
            except Exception as e:
                print(f"初始化插件 {plugin.name} 失败: {e}")
    
    def cleanup_plugins(self):
        """清理所有插件"""
        for plugin in self.plugins.values():
            try:
                plugin.cleanup()
                print(f"清理插件: {plugin.name}")
            except Exception as e:
                print(f"清理插件 {plugin.name} 失败: {e}")

# 示例插件
class NotificationPlugin(Plugin):
    """通知插件示例"""
    
    @property
    def name(self) -> str:
        return "notification"
    
    @property
    def version(self) -> str:
        return "1.0.0"
    
    def initialize(self, app_context: dict):
        """初始化通知插件"""
        self.tunnel_manager = app_context.get('tunnel_manager')
        if self.tunnel_manager:
            self.tunnel_manager.add_status_callback(self.on_tunnel_status_change)
    
    def cleanup(self):
        """清理通知插件"""
        if self.tunnel_manager:
            self.tunnel_manager.remove_status_callback(self.on_tunnel_status_change)
    
    def on_tunnel_status_change(self, tunnel_name: str, status: TunnelStatus, error_msg: str = ""):
        """隧道状态变更回调"""
        if status == TunnelStatus.ERROR:
            self.send_notification(f"隧道 {tunnel_name} 发生错误: {error_msg}")
        elif status == TunnelStatus.CONNECTED:
            self.send_notification(f"隧道 {tunnel_name} 连接成功")
    
    def send_notification(self, message: str):
        """发送通知"""
        # 实现具体的通知逻辑（邮件、短信、桌面通知等）
        print(f"通知: {message}")
```

### API扩展

```python
from flask import Flask, request, jsonify
from flask_restful import Api, Resource
import functools

def require_auth(f):
    """认证装饰器"""
    @functools.wraps(f)
    def decorated_function(*args, **kwargs):
        auth = request.authorization
        if not auth or not self._check_auth(auth.username, auth.password):
            return jsonify({"error": "认证失败"}), 401
        return f(*args, **kwargs)
    return decorated_function

class TunnelAPI(Resource):
    """隧道API资源"""
    
    def __init__(self):
        self.tunnel_manager = get_tunnel_manager()
    
    @require_auth
    def get(self):
        """获取所有隧道"""
        tunnels = self.tunnel_manager.get_all_status()
        return jsonify(tunnels)
    
    @require_auth
    def post(self):
        """创建新隧道"""
        data = request.get_json()
        
        try:
            config = TunnelConfig(**data)
            success = self.tunnel_manager.add_tunnel(config)
            
            if success:
                return jsonify({"message": "隧道创建成功"}), 201
            else:
                return jsonify({"error": "隧道创建失败"}), 400
                
        except Exception as e:
            return jsonify({"error": str(e)}), 400

class TunnelDetailAPI(Resource):
    """隧道详情API"""
    
    def __init__(self):
        self.tunnel_manager = get_tunnel_manager()
    
    @require_auth
    def get(self, tunnel_name):
        """获取隧道详情"""
        status = self.tunnel_manager.get_tunnel_status(tunnel_name)
        metrics = self.tunnel_manager.get_tunnel_metrics(tunnel_name)
        
        if status is None:
            return jsonify({"error": "隧道不存在"}), 404
        
        return jsonify({
            "status": status.value,
            "metrics": metrics.__dict__ if metrics else None
        })
    
    @require_auth
    def put(self, tunnel_name):
        """更新隧道配置"""
        data = request.get_json()
        
        try:
            # 实现隧道更新逻辑
            return jsonify({"message": "隧道更新成功"})
        except Exception as e:
            return jsonify({"error": str(e)}), 400
    
    @require_auth
    def delete(self, tunnel_name):
        """删除隧道"""
        success = self.tunnel_manager.remove_tunnel(tunnel_name)
        
        if success:
            return jsonify({"message": "隧道删除成功"})
        else:
            return jsonify({"error": "隧道删除失败"}), 400

def create_api_app(tunnel_manager: TunnelManager) -> Flask:
    """创建API应用"""
    app = Flask(__name__)
    api = Api(app)
    
    # 设置全局隧道管理器
    app.config['TUNNEL_MANAGER'] = tunnel_manager
    
    # 注册API资源
    api.add_resource(TunnelAPI, '/api/tunnels')
    api.add_resource(TunnelDetailAPI, '/api/tunnels/<string:tunnel_name>')
    
    # 添加健康检查端点
    @app.route('/health')
    def health_check():
        return jsonify({"status": "healthy"})
    
    # 添加指标端点
    @app.route('/metrics')
    def metrics():
        # 返回Prometheus格式的指标
        return get_metrics_text()
    
    return app

def get_tunnel_manager() -> TunnelManager:
    """获取全局隧道管理器"""
    from flask import current_app
    return current_app.config['TUNNEL_MANAGER']
```

## 最佳实践

### 代码质量

1. **类型注解**：所有公共接口都应有类型注解
2. **文档字符串**：使用Google风格的文档字符串
3. **错误处理**：具体的异常处理和有意义的错误消息
4. **日志记录**：适当的日志级别和结构化日志
5. **单元测试**：保持高测试覆盖率（>80%）

### 性能优化

1. **连接复用**：使用连接池减少连接开销
2. **缓存策略**：合理使用缓存减少重复计算
3. **异步操作**：I/O密集型操作使用异步处理
4. **资源管理**：及时释放不需要的资源
5. **监控指标**：建立完善的性能监控体系

### 安全实践

1. **敏感信息**：加密存储密码和密钥
2. **权限控制**：最小权限原则
3. **输入验证**：严格验证所有输入
4. **安全通信**：使用加密通信协议
5. **审计日志**：记录重要操作日志

### 运维建议

1. **容器化部署**：使用Docker简化部署
2. **服务管理**：使用systemd管理服务
3. **监控告警**：建立完善的监控体系
4. **备份策略**：定期备份配置和数据
5. **版本管理**：使用语义化版本控制

这个详细的开发文档涵盖了SSH隧道管理器项目的各个方面，为开发者提供了完整的技术指导和最佳实践建议。