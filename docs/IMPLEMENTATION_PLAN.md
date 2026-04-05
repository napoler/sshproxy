# Implementation Plan: SSHProxy 全面升级

## 技术架构总览

```
┌─────────────────────────────────────────────────────────────────┐
│                        SSHProxy 架构                              │
├─────────────────────────────────────────────────────────────────┤
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────────┐   │
│  │   GUI       │  │  TunnelMgr  │  │   Config Manager       │   │
│  │  (PyQt5)    │  │             │  │                        │   │
│  └─────────────┘  └─────────────┘  └─────────────────────────┘   │
│         │                │                      │                │
│         └────────────────┼──────────────────────┘                │
│                          ▼                                       │
│  ┌─────────────────────────────────────────────────────────────┐│
│  │                    SSHTunnel                                 ││
│  │  ┌────────────┐  ┌────────────┐  ┌────────────────────┐   ││
│  │  │ SOCKS5Proxy│  │ HTTP Proxy  │  │ Connection Pool    │   ││
│  │  │ Server     │  │ Server     │  │ (多重连接)         │   ││
│  │  └────────────┘  └────────────┘  └────────────────────┘   ││
│  │  ┌────────────┐  ┌────────────┐  ┌────────────────────┐   ││
│  │  │ Auth       │  │ AutoReconnect│ │ Health Check      │   ││
│  │  │ Manager    │  │             │  │                   │   ││
│  │  └────────────┘  └────────────┘  └────────────────────┘   ││
│  └─────────────────────────────────────────────────────────────┘│
│                          │                                       │
│                          ▼                                       │
│  ┌─────────────────────────────────────────────────────────────┐│
│  │              Paramiko SSH Transport                         ││
│  └─────────────────────────────────────────────────────────────┘│
└─────────────────────────────────────────────────────────────────┘
```

## 1. SOCKS5 代理增强

### 1.1 现有 SOCKS5Server 改进
- 添加认证支持 (RFC 1929)
- 添加连接池支持

### 1.2 新增配置字段
```python
@dataclass
class TunnelConfig:
    # ... existing fields ...
    socks5_auth_enabled: bool = False
    socks5_username: str = ""
    socks5_password: str = ""
```

## 2. HTTP CONNECT 代理服务器

### 2.1 类设计
```python
class HTTPProxyServer:
    """HTTP CONNECT 代理服务器（不依赖局域网）"""

    def __init__(self, local_address: str, local_port: int,
                 ssh_transport: paramiko.Transport,
                 auth_enabled: bool = False,
                 username: str = "", password: str = ""):
        self.local_address = local_address
        self.local_port = local_port
        self.ssh_transport = ssh_transport
        self.auth_enabled = auth_enabled
        self.username = username
        self.password = password
        self.server_socket = None
        self.stop_event = threading.Event()

    def start(self):
        """启动 HTTP 代理服务器"""

    def _handle_client(self, client_socket, client_address):
        """处理客户端连接"""

    def _authenticate(self, username: str, password: str) -> bool:
        """验证用户凭据"""
```

### 2.2 HTTP CONNECT 流程
```
1. 客户端 → 代理服务器: CONNECT target:port HTTP/1.1
2. 代理服务器 → 客户端: HTTP/1.1 200 Connection Established
3. 代理服务器 → SSH: open_channel('direct-tcpip', ...)
4. 数据双向转发
```

## 3. 多重连接池

### 3.1 ConnectionPool 类
```python
class ConnectionPool:
    """SSH 通道连接池"""

    def __init__(self, ssh_transport: paramiko.Transport,
                 max_connections: int = 5):
        self.ssh_transport = ssh_transport
        self.max_connections = max_connections
        self.pool: List[paramiko.Channel] = []
        self.lock = threading.Lock()
        self.active_count = 0

    def acquire(self) -> Optional[paramiko.Channel]:
        """获取连接"""

    def release(self, channel: paramiko.Channel):
        """释放连接回池"""

    def close_all(self):
        """关闭所有连接"""
```

### 3.2 性能提升
- 单通道 → 5 通道并发
- 吞吐量提升 3-5x

## 4. 代理认证

### 4.1 SOCKS5 认证 (RFC 1929)
```python
def _socks5_auth_handshake(self, client_socket) -> bool:
    """SOCKS5 用户名密码认证"""
    # 客户端: VER(1) + CMD(1) + USER_LEN(1) + USERNAME + PASS_LEN(1) + PASSWORD
    # 服务端: VER(1) + STATUS(1)  (0x00=成功, 0x01=失败)
```

### 4.2 HTTP Basic Auth
```python
def _http_basic_auth(self, auth_header: str) -> bool:
    """HTTP Basic Authentication 验证"""
    import base64
    encoded = auth_header.replace('Basic ', '')
    decoded = base64.b64decode(encoded).decode()
    username, password = decoded.split(':', 1)
    return username == self.username and password == self.password
```

## 5. 自动重连机制

### 5.1 ReconnectManager 类
```python
class ReconnectManager:
    """自动重连管理器"""

    def __init__(self, tunnel: SSHTunnel,
                 max_retries: int = 10,
                 base_delay: float = 1.0,
                 max_delay: float = 60.0):
        self.tunnel = tunnel
        self.max_retries = max_retries
        self.base_delay = base_delay
        self.max_delay = max_delay
        self.current_delay = base_delay
        self.retry_count = 0
        self.stop_event = threading.Event()

    def should_reconnect(self) -> bool:
        """检查是否应该重连"""
        return self.retry_count < self.max_retries

    def wait_before_reconnect(self):
        """指数退避等待"""
        time.sleep(self.current_delay)
        self.current_delay = min(self.current_delay * 2, self.max_delay)

    def reset(self):
        """重置重连状态"""
        self.retry_count = 0
        self.current_delay = self.base_delay
```

### 5.2 重连流程
```
连接断开 → 检测 → 指数退避等待 → 重连成功 → 重置
                        ↓
              达到最大重试 → 放弃
```

## 6. Docker 部署

### 6.1 Dockerfile
```dockerfile
FROM python:3.9-slim

# 安装系统依赖
RUN apt-get update && apt-get install -y --no-install-recommends \
    libxcb-xinerama0 libxkbcommon-x11-0 libglib2.0-0 \
    libffi-dev libcairo2 libpango-1.0-0 libgdk-pixbuf2.0-0 \
    libatk1.0-0 libxcursor1 libxcomposite1 libxdamage1 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .

# 无头模式
ENV QT_QPA_PLATFORM=offscreen

CMD ["python", "main.py", "--no-gui"]
```

### 6.2 docker-compose.yml
```yaml
version: '3.8'
services:
  sshproxy:
    build: .
    ports:
      - "1080:1080"   # SOCKS5
      - "8080:8080"   # HTTP Proxy
    volumes:
      - ./config:/app/config
      - ~/.ssh:/root/.ssh:ro
    environment:
      - QT_QPA_PLATFORM=offscreen
    restart: unless-stopped
```

## 7. 稳定性优化

### 7.1 健康检查
```python
class HealthCheck:
    """连接健康检查"""

    @staticmethod
    def is_tunnel_healthy(tunnel: SSHTunnel) -> bool:
        """检查隧道是否健康"""
        if not tunnel.is_active():
            return False
        # 发送心跳检测
        return tunnel.send_heartbeat()

    @staticmethod
    def periodic_check(tunnel: SSHTunnel, interval: int = 30):
        """定期健康检查"""
```

### 7.2 异常恢复
- 捕获 SSH 断开异常
- 自动重连
- 状态恢复

## 8. GUI 升级

### 8.1 新增 UI 组件
- 代理类型选择 (SOCKS5 / HTTP / 传统端口转发)
- 认证配置面板
- 连接池状态显示
- 多重连接开关

### 8.2 系统托盘
- 最小化到托盘
- 托盘菜单快速操作
- 状态通知

## 文件变更清单

| 文件 | 操作 | 说明 |
|------|------|------|
| src/ssh_tunnel.py | 修改 | 添加 HTTPProxyServer, ConnectionPool, ReconnectManager |
| src/tunnel_config.py | 修改 | 扩展 TunnelConfig 字段 |
| src/gui/main_window.py | 修改 | 添加新的 UI 组件 |
| Dockerfile | 新建 | Docker 镜像构建 |
| docker-compose.yml | 新建 | 容器编排 |
| requirements.txt | 修改 | 添加依赖 |

## 实现顺序

1. **第一迭代**: HTTP CONNECT 代理服务器
2. **第二迭代**: SOCKS5 认证支持
3. **第三迭代**: 多重连接池
4. **第四迭代**: 自动重连机制
5. **第五迭代**: 健康检查和稳定性
6. **第六迭代**: Docker 部署
7. **后续迭代**: GUI 升级和测试
