# SSH隧道管理器 API参考文档

## 目录
1. [核心类](#核心类)
2. [数据结构](#数据结构)
3. [枚举类型](#枚举类型)
4. [工具类](#工具类)
5. [回调函数](#回调函数)
6. [异常处理](#异常处理)
7. [配置格式](#配置格式)

## 核心类

### SSHTunnel

SSH隧道核心类，负责建立和管理SSH连接。

#### 构造函数
```python
def __init__(self, config: TunnelConfig, status_callback: Optional[Callable] = None):
    """
    初始化SSH隧道
    
    参数:
        config: 隧道配置对象
        status_callback: 状态变更回调函数
    """
```

#### 方法

##### start()
```python
def start(self) -> bool:
    """
    启动SSH隧道
    
    返回:
        bool: 启动是否成功
        
    异常:
        ValueError: 配置参数无效
        ConnectionError: 网络连接失败
        AuthenticationError: 认证失败
    """
```

##### stop()
```python
def stop(self):
    """
    停止SSH隧道
    清理所有连接和资源
    """
```

##### is_active()
```python
def is_active(self) -> bool:
    """
    检查隧道是否处于活跃状态
    
    返回:
        bool: 隧道是否活跃
    """
```

##### test_connection()
```python
def test_connection(self) -> bool:
    """
    测试SSH连接
    
    返回:
        bool: 连接测试是否成功
    """
```

##### get_metrics()
```python
def get_metrics(self) -> TunnelMetrics:
    """
    获取隧道性能指标
    
    返回:
        TunnelMetrics: 性能指标对象
    """
```

##### get_port_info()
```python
def get_port_info(self) -> Optional[PortInfo]:
    """
    获取端口占用信息
    
    返回:
        PortInfo: 端口信息对象，如果没有检测过则返回None
    """
```

##### find_available_port()
```python
def find_available_port(self) -> int:
    """
    查找可用端口
    
    返回:
        int: 可用端口号，0表示没有找到
    """
```

### TunnelManager

隧道管理器，负责管理多个SSH隧道。

#### 构造函数
```python
def __init__(self):
    """
    初始化隧道管理器
    """
```

#### 隧道管理方法

##### add_tunnel()
```python
def add_tunnel(self, config: TunnelConfig) -> bool:
    """
    添加隧道
    
    参数:
        config: 隧道配置
        
    返回:
        bool: 添加是否成功
        
    异常:
        ValueError: 隧道名称已存在
    """
```

##### remove_tunnel()
```python
def remove_tunnel(self, name: str) -> bool:
    """
    移除隧道
    
    参数:
        name: 隧道名称
        
    返回:
        bool: 移除是否成功
    """
```

##### get_tunnel()
```python
def get_tunnel(self, name: str) -> Optional[SSHTunnel]:
    """
    获取隧道对象
    
    参数:
        name: 隧道名称
        
    返回:
        SSHTunnel: 隧道对象，不存在则返回None
    """
```

#### 控制方法

##### start_tunnel()
```python
def start_tunnel(self, name: str) -> bool:
    """
    启动指定隧道
    
    参数:
        name: 隧道名称
        
    返回:
        bool: 启动是否成功
    """
```

##### stop_tunnel()
```python
def stop_tunnel(self, name: str) -> bool:
    """
    停止指定隧道
    
    参数:
        name: 隧道名称
        
    返回:
        bool: 停止是否成功
    """
```

##### test_tunnel()
```python
def test_tunnel(self, name: str) -> bool:
    """
    测试指定隧道连接
    
    参数:
        name: 隧道名称
        
    返回:
        bool: 测试是否成功
    """
```

##### start_all()
```python
def start_all(self) -> int:
    """
    启动所有隧道
    
    返回:
        int: 成功启动的隧道数量
    """
```

##### stop_all()
```python
def stop_all(self):
    """
    停止所有隧道
    """
```

##### test_all()
```python
def test_all(self) -> Dict[str, bool]:
    """
    测试所有隧道连接
    
    返回:
        Dict[str, bool]: 隧道名称到测试结果的映射
    """
```

#### 状态查询方法

##### get_tunnel_status()
```python
def get_tunnel_status(self, name: str) -> Optional[TunnelStatus]:
    """
    获取隧道状态
    
    参数:
        name: 隧道名称
        
    返回:
        TunnelStatus: 隧道状态，不存在则返回None
    """
```

##### get_all_status()
```python
def get_all_status(self) -> Dict[str, dict]:
    """
    获取所有隧道状态
    
    返回:
        Dict[str, dict]: 隧道名称到状态信息的映射
    """
```

##### get_all_metrics()
```python
def get_all_metrics(self) -> Dict[str, TunnelMetrics]:
    """
    获取所有隧道性能指标
    
    返回:
        Dict[str, TunnelMetrics]: 隧道名称到性能指标的映射
    """
```

#### 回调管理

##### add_status_callback()
```python
def add_status_callback(self, callback: Callable):
    """
    添加状态变更回调函数
    
    参数:
        callback: 回调函数
    """
```

##### remove_status_callback()
```python
def remove_status_callback(self, callback: Callable):
    """
    移除状态变更回调函数
    
    参数:
        callback: 回调函数
    """
```

##### add_metrics_callback()
```python
def add_metrics_callback(self, callback: Callable):
    """
    添加性能指标回调函数
    
    参数:
        callback: 回调函数
    """
```

#### 端口管理

##### check_port_occupied()
```python
def check_port_occupied(self, host: str, port: int) -> PortInfo:
    """
    检查端口是否被占用
    
    参数:
        host: 主机地址
        port: 端口号
        
    返回:
        PortInfo: 端口占用信息
    """
```

##### find_available_port()
```python
def find_available_port(self, host: str, start_port: int) -> int:
    """
    查找可用端口
    
    参数:
        host: 主机地址
        start_port: 起始端口号
        
    返回:
        int: 可用端口号，0表示没有找到
    """
```

### MultiTunnelManager

多隧道管理器，扩展基础隧道管理器功能。

#### 构造函数
```python
def __init__(self):
    """
    初始化多隧道管理器
    """
```

#### 组管理方法

##### create_group()
```python
def create_group(self, name: str) -> bool:
    """
    创建隧道组
    
    参数:
        name: 组名称
        
    返回:
        bool: 创建是否成功
    """
```

##### delete_group()
```python
def delete_group(self, name: str) -> bool:
    """
    删除隧道组
    
    参数:
        name: 组名称
        
    返回:
        bool: 删除是否成功
    """
```

##### add_tunnel_to_group()
```python
def add_tunnel_to_group(self, tunnel_name: str, group_name: str) -> bool:
    """
    添加隧道到组
    
    参数:
        tunnel_name: 隧道名称
        group_name: 组名称
        
    返回:
        bool: 添加是否成功
    """
```

##### remove_tunnel_from_group()
```python
def remove_tunnel_from_group(self, tunnel_name: str, group_name: str) -> bool:
    """
    从组中移除隧道
    
    参数:
        tunnel_name: 隧道名称
        group_name: 组名称
        
    返回:
        bool: 移除是否成功
    """
```

##### start_group()
```python
def start_group(self, group_name: str) -> int:
    """
    启动组内所有隧道
    
    参数:
        group_name: 组名称
        
    返回:
        int: 成功启动的隧道数量
    """
```

##### stop_group()
```python
def stop_group(self, group_name: str) -> int:
    """
    停止组内所有隧道
    
    参数:
        group_name: 组名称
        
    返回:
        int: 成功停止的隧道数量
    """
```

## 数据结构

### TunnelConfig

隧道配置数据类。

```python
@dataclass
class TunnelConfig:
    name: str                    # 隧道名称
    ssh_host: str               # SSH主机地址
    ssh_port: int = 22          # SSH端口
    ssh_username: str = ""      # SSH用户名
    ssh_password: str = ""      # SSH密码
    ssh_key_file: str = ""      # SSH密钥文件
    local_host: str = "127.0.0.1"  # 本地主机地址
    local_port: int = 0         # 本地端口
    remote_host: str = "127.0.0.1" # 远程主机地址
    remote_port: int = 0        # 远程端口
    auto_start: bool = False    # 自动启动
```

### TunnelMetrics

隧道性能指标数据类。

```python
@dataclass
class TunnelMetrics:
    name: str                    # 隧道名称
    latency: float = 0.0        # 延迟（毫秒）
    upload_speed: float = 0.0    # 上传速度（KB/s）
    download_speed: float = 0.0  # 下载速度（KB/s）
    connection_time: float = 0.0 # 连接时间（毫秒）
    last_test_time: float = 0.0  # 最后测试时间
    packet_loss: float = 0.0     # 丢包率（百分比）
    uptime: float = 0.0          # 运行时间（秒）
    data_transferred: int = 0    # 传输数据量（字节）
```

### PortInfo

端口占用信息数据类。

```python
@dataclass
class PortInfo:
    port: int                   # 端口号
    is_occupied: bool = False   # 是否被占用
    process_name: str = ""      # 占用进程名称
    process_id: int = 0         # 占用进程ID
    process_cmdline: str = ""   # 进程命令行
```

### TunnelGroup

隧道组数据类。

```python
class TunnelGroup:
    def __init__(self, name: str):
        self.name = name                    # 组名称
        self.tunnels: List[str] = []        # 隧道名称列表
    
    def add_tunnel(self, tunnel_name: str):
        """添加隧道到组"""
        
    def remove_tunnel(self, tunnel_name: str):
        """从组中移除隧道"""
        
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
```

## 枚举类型

### TunnelStatus

隧道状态枚举。

```python
class TunnelStatus(Enum):
    STOPPED = "已停止"           # 隧道已停止
    CONNECTING = "连接中"        # 正在连接
    CONNECTED = "已连接"         # 连接成功
    ERROR = "错误"              # 发生错误
    PORT_OCCUPIED = "端口占用"   # 端口被占用
```

## 工具类

### PortChecker

端口检查工具类。

```python
class PortChecker:
    @staticmethod
    def check_port_occupied(host: str, port: int) -> PortInfo:
        """
        检查端口是否被占用
        
        参数:
            host: 主机地址
            port: 端口号
            
        返回:
            PortInfo: 端口占用信息
        """
    
    @staticmethod
    def find_available_port(host: str, start_port: int, max_attempts: int = 10) -> int:
        """
        查找可用端口
        
        参数:
            host: 主机地址
            start_port: 起始端口
            max_attempts: 最大尝试次数
            
        返回:
            int: 可用端口号，0表示没有找到
        """
    
    @staticmethod
    def get_port_solutions(port_info: PortInfo) -> List[str]:
        """
        获取端口占用解决方案
        
        参数:
            port_info: 端口信息
            
        返回:
            List[str]: 解决方案列表
        """
```

### NetworkTester

网络测试工具类。

```python
class NetworkTester:
    @staticmethod
    def ping(host: str, port: int = 22, count: int = 4) -> Tuple[float, float]:
        """
        测试延迟和丢包率
        
        参数:
            host: 主机地址
            port: 端口号
            count: ping次数
            
        返回:
            Tuple[float, float]: (平均延迟毫秒, 丢包率百分比)
        """
    
    @staticmethod
    def test_connection_speed(host: str, port: int, timeout: int = 10) -> float:
        """
        测试连接时间
        
        参数:
            host: 主机地址
            port: 端口号
            timeout: 超时时间
            
        返回:
            float: 连接时间（毫秒）
        """
    
    @staticmethod
    def test_bandwidth(host: str, port: int, test_size: int = 1024*1024) -> Tuple[float, float]:
        """
        测试带宽
        
        参数:
            host: 主机地址
            port: 端口号
            test_size: 测试数据大小
            
        返回:
            Tuple[float, float]: (上传速度KB/s, 下载速度KB/s)
        """
```

## 回调函数

### 状态变更回调

```python
def status_callback(tunnel_name: str, status: TunnelStatus, error_msg: str = ""):
    """
    隧道状态变更回调函数
    
    参数:
        tunnel_name: 隧道名称
        status: 新状态
        error_msg: 错误信息（如果有）
    """
```

### 性能指标回调

```python
def metrics_callback(tunnel_name: str, metrics: TunnelMetrics):
    """
    性能指标更新回调函数
    
    参数:
        tunnel_name: 隧道名称
        metrics: 性能指标对象
    """
```

## 异常处理

### 常见异常类型

```python
class TunnelError(Exception):
    """隧道基础异常"""
    pass

class ConfigError(TunnelError):
    """配置错误"""
    pass

class ConnectionError(TunnelError):
    """连接错误"""
    pass

class AuthenticationError(TunnelError):
    """认证错误"""
    pass

class PortError(TunnelError):
    """端口错误"""
    pass
```

### 异常处理示例

```python
try:
    tunnel.start()
except ConfigError as e:
    logger.error(f"配置错误: {e}")
except ConnectionError as e:
    logger.error(f"连接错误: {e}")
except AuthenticationError as e:
    logger.error(f"认证错误: {e}")
except PortError as e:
    logger.error(f"端口错误: {e}")
except Exception as e:
    logger.error(f"未知错误: {e}")
```

## 配置格式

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

### 配置验证

配置文件必须满足以下要求：
- `tunnels`数组中的每个隧道必须有唯一的`name`
- `ssh_host`不能为空
- 端口号必须在1-65535范围内
- 至少提供`ssh_password`或`ssh_key_file`中的一个

## 使用示例

### 基本使用

```python
from src.ssh_tunnel import TunnelConfig, TunnelManager

# 创建隧道配置
config = TunnelConfig(
    name="测试隧道",
    ssh_host="example.com",
    ssh_username="user",
    ssh_password="password",
    local_port=8080,
    remote_port=80
)

# 创建管理器
manager = TunnelManager()

# 添加隧道
manager.add_tunnel(config)

# 启动隧道
if manager.start_tunnel("测试隧道"):
    print("隧道启动成功")
else:
    print("隧道启动失败")

# 获取状态
status = manager.get_tunnel_status("测试隧道")
print(f"隧道状态: {status}")

# 停止隧道
manager.stop_tunnel("测试隧道")
```

### 回调使用

```python
def on_status_change(tunnel_name, status, error_msg):
    print(f"隧道 {tunnel_name} 状态变更为: {status.value}")
    if error_msg:
        print(f"错误信息: {error_msg}")

def on_metrics_update(tunnel_name, metrics):
    print(f"隧道 {tunnel_name} 延迟: {metrics.latency}ms")

# 添加回调
manager.add_status_callback(on_status_change)
manager.add_metrics_callback(on_metrics_update)
```

### 组管理

```python
from src.config_manager import MultiTunnelManager

# 创建多隧道管理器
manager = MultiTunnelManager()

# 创建组
manager.create_group("生产环境")

# 添加隧道到组
manager.add_tunnel_to_group("测试隧道", "生产环境")

# 启动组
success_count = manager.start_group("生产环境")
print(f"成功启动 {success_count} 个隧道")
```

## 版本兼容性

- Python 3.7+
- PyQt5 5.15+
- Paramiko 2.9+
- psutil 5.8+

## 许可证

MIT License