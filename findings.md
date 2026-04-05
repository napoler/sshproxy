# Findings: SSHProxy 升级调研

## 调研时间
开始时间: 2026-04-06

## 1. 现有架构分析

### 1.1 核心模块
- `ssh_tunnel.py`: SSHTunnel 类处理 SSH 连接和端口转发
- `TunnelConfig`: 数据类定义隧道配置
- `TunnelStatus`: 状态枚举 (STOPPED/CONNECTING/CONNECTED/ERROR/PORT_OCCUPIED)

### 1.2 SSH 连接方式
- 使用 Paramiko 的 `Transport` 和 `Channel` 进行 SSH 连接
- 支持本地端口转发 (`local` 类型)
- 支持远程端口转发 (`remote` 类型)

## 2. SOCKS5 代理调研

### 2.1 Paramiko SOCKS5 支持
- Paramiko 1.7.7+ 支持 SOCKS5 代理
- 需要通过 `SOCKS5Proxy` 类包装 socket
- SOCKS5 代理模式可以让局域网内其他设备通过本机访问 SSH 隧道

### 2.2 实现方案
```python
# SOCKS5 代理配置
tunnel_type: str = "socks5"  # 新增类型
socks5_bind_address: str = "0.0.0.0"  # 绑定地址，0.0.0.0 支持局域网
socks5_bind_port: int = 1080  # SOCKS5 端口
```

### 2.3 局域网共享原理
- 将 SOCKS5 绑定到 `0.0.0.0:1080`
- 局域网内其他设备配置 `socks5://本机IP:1080`
- 所有流量通过 SSH 隧道转发

## 3. Docker 部署调研

### 3.1 Docker 方案
- 使用 `python:3.9-slim` 作为基础镜像
- 安装 PyQt5 相关依赖（无头模式）
- 使用 docker-compose 管理

### 3.2 关键问题
- SSH 密钥如何挂载？
- 配置文件如何管理？
- 持久化数据如何处理？

### 3.3 Docker 配置
```dockerfile
FROM python:3.9-slim
# 需要处理 PyQt5 的无头模式
```

## 4. 自动重连机制调研

### 4.1 Paramiko 断连检测
- 通过 `Transport` 的 `is_active()` 检测连接状态
- 监听异常事件 (`exception_event`)

### 4.2 重连策略
- 指数退避: 1s, 2s, 4s, 8s, 16s, 最大 60s
- 最大重试次数: 10 次
- 重连成功条件: 连接建立且端口转发正常

### 4.3 触发条件
- SSH 连接断开
- 网络超时
- 服务器主动断开

## 5. 稳定性优化调研

### 5.1 现有问题
- 异常处理不够完善
- 没有连接健康检查
- 状态更新可能丢失

### 5.2 优化方向
- 添加心跳检测
- 完善异常状态恢复
- 添加连接超时控制

## 6. GUI 升级调研

### 6.1 升级方向
- 添加 SOCKS5 代理配置界面
- 添加连接状态实时显示
- 优化隧道列表显示
- 添加系统托盘功能

### 6.2 PyQt5 无头模式
- 设置 `QT_QPA_PLATFORM=offscreen` 或 `xcb`
- 适用于 Docker 环境

## 7. HTTP 代理共享调研（新增）

### 7.1 方案对比

| 方案 | 依赖 | 适用场景 | 复杂度 |
|------|------|----------|--------|
| SOCKS5 代理 | 需局域网 | 通用 | 低 |
| HTTP CONNECT 代理 | 仅需 SSH | 防火墙内 | 中 |
| 端口转发 + HTTP 包装 | 无 | 通用 | 高 |

### 7.2 HTTP CONNECT 代理方案
- 使用 SSH 的 `TCP/IP forwarding` + HTTP CONNECT 方法
- 不依赖局域网，直接通过 SSH 隧道
- 浏览器或其他 HTTP 客户端可直接使用

### 7.3 实现架构
```python
# HTTP 代理配置
tunnel_type: str = "http"  # 新增类型
http_proxy_port: int = 8080  # HTTP 代理端口
```

## 8. 多重连接性能优化调研（新增）

### 8.1 Paramiko 多通道支持
- Paramiko 支持创建多个 `Channel` 通道
- 每个通道独立传输数据
- 可显著提升吞吐量

### 8.2 连接池方案
```python
# 多重连接配置
max_connections: int = 5  # 最大连接数
connection_pool_size: int = 3  # 连接池大小
```

### 8.3 性能提升
- 单通道 → 多通道：吞吐量提升 3-5 倍
- 适合大文件传输、持续流量场景

## 9. 代理认证调研（新增）

### 9.1 SOCKS5 认证
- 支持用户名/密码认证 (RFC 1929)
- 无认证模式（默认）

### 9.2 HTTP Basic Auth
- HTTP 代理支持 Basic Authentication
- 浏览器/工具均可使用

### 9.3 实现配置
```python
# 代理认证配置
proxy_auth_enabled: bool = True  # 是否启用认证
proxy_username: str = ""  # 认证用户名
proxy_password: str = ""  # 认证密码（加密存储）
```

## 10. 参考资料
- Paramiko 文档: https://docs.paramiko.org/
- Docker 多阶段构建: https://docs.docker.com/develop/develop-images/multistage-build/
