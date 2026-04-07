# SSHProxy 部署使用指南

本文档详细介绍如何在服务器上部署 SSHProxy，以及如何在局域网其他设备上配置客户端使用代理服务。

---

## 1. 功能概览

### 1.1 支持的代理协议

| 协议 | 端口 | 说明 | 适用场景 |
|------|------|------|----------|
| **SOCKS5** | 1080 | 支持 TCP/UDP，绑定 0.0.0.0 | 浏览器、应用全局代理 |
| **HTTP CONNECT** | 9080 | HTTP 代理，仅 TCP | HTTP/HTTPS 流量 |
| **Web 管理界面** | 8081 | REST API + Web UI | 隧道配置管理（需认证） |

### 1.2 端口说明

部署后，代理服务监听以下端口（映射到宿主机）：

```
┌─────────────────────────────────────────────────────────────┐
│                     服务器 (192.168.x.x)                    │
│                                                             │
│   1080/tcp  ──── SOCKS5 代理入口                           │
│   9080/tcp  ──── HTTP CONNECT 代理入口                      │
│   8081/tcp  ──── Web 管理界面 (http://IP:8081)             │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

---

## 2. Docker 部署（推荐）

### 2.1 快速启动

```bash
# 1. 克隆项目
git clone https://github.com/napoler/sshproxy.git
cd sshproxy

# 2. 启动服务
docker compose up -d

# 3. 查看状态
docker compose ps

# 4. 查看日志
docker compose logs -f
```

首次启动会自动创建示例配置文件 `config/tunnels.json`。

### 2.2 访问 Web 管理界面

1. 浏览器打开：`http://<服务器IP>:8081`
2. 输入认证信息（默认环境变量未设置则需配置）
3. 添加 SSH 隧道配置

### 2.3 环境变量配置

| 环境变量 | 默认值 | 说明 |
|----------|--------|------|
| `SSHPROXY_WEB_USERNAME` | admin | Web 管理界面用户名 |
| `SSHPROXY_WEB_PASSWORD` | (空) | Web 管理界面密码 |
| `SSHPROXY_FERNET_KEY` | (自动生成) | 密码加密密钥 |
| `LOG_LEVEL` | INFO | 日志级别 |

**安全建议**：首次部署务必设置用户名密码：

```bash
# 设置认证信息后启动
SSHPROXY_WEB_USERNAME=admin SSHPROXY_WEB_PASSWORD=your_password docker compose up -d
```

### 2.4 数据持久化

```yaml
volumes:
  # 配置文件（隧道配置、密码等）
  - ./config:/app/config

  # SSH 密钥（只读挂载）
  - ~/.ssh:/root/.ssh:ro

  # 持久化数据
  - sshproxy_data:/app/data
```

---

## 3. 本地部署

### 3.1 环境要求

- Python 3.7+
- PyQt5 支持（GUI 模式）
- SSH 客户端（系统自带）

### 3.2 安装依赖

```bash
# 克隆项目
git clone https://github.com/napoler/sshproxy.git
cd sshproxy

# 创建虚拟环境（推荐）
python -m venv venv
source venv/bin/activate  # Linux/macOS
# venv\Scripts\activate   # Windows

# 安装依赖
pip install -r requirements.txt
```

### 3.3 启动方式

```bash
# GUI 模式
python main.py

# 无头模式（自动启动隧道）
python main.py --no-gui --auto-start

# 指定配置文件
python main.py --config /path/to/tunnels.json
```

---

## 4. 代理客户端配置

### 4.1 Windows 系统代理

**设置 → 网络和 Internet → 代理 → 手动代理服务器**

| 配置项 | 值 |
|--------|-----|
| 地址 | `192.168.x.x`（服务器 IP） |
| 端口 | `9080`（HTTP 代理） |

### 4.2 macOS 系统代理

**系统偏好设置 → 网络 → 高级 → 代理**

勾选以下选项：
- Web 代理 (HTTP)：`192.168.x.x:9080`
- 安全 Web 代理 (HTTPS)：`192.168.x.x:9080`

### 4.3 Linux 系统代理

**桌面环境**（ GNOME 为例）：
- 设置 → 网络 → 网络代理 → 手动
- HTTP 代理：`192.168.x.x:9080`
- HTTPS 代理：`192.168.x.x:9080`

**命令行临时使用**：
```bash
# 仅当前会话
export http_proxy="http://192.168.x.x:9080"
export https_proxy="http://192.168.x.x:9080"

# 测试代理
curl -I http://www.baidu.com
```

### 4.4 浏览器配置

#### Chrome/Edge（推荐：SwitchyOmega 扩展）

1. 安装 SwitchyOmega 扩展
2. 新建代理配置：
   - 协议：SOCKS5
   - 服务器：`192.168.x.x`
   - 端口：`1080`
3. 保存并选择该配置

#### Firefox 浏览器

1. 设置 → 常规 → 网络设置 → 手动代理配置
2. SOCKS Host：`192.168.x.x`
3. 端口：`1080`
4. 选择 "SOCKS v5"

---

## 5. 局域网访问验证

### 5.1 获取服务器 IP

在服务器上执行：

```bash
# Linux
hostname -I | awk '{print $1}'

# macOS
ipconfig getifaddr en0

# Docker 容器内
docker exec sshproxy hostname -I
```

假设获取到：`192.168.123.36`

### 5.2 测试代理连通性

在局域网其他设备上执行：

```bash
# 测试 HTTP 代理
curl -I --proxy http://192.168.123.36:9080 http://www.baidu.com

# 测试 SOCKS5 代理
curl -I --proxy socks5://192.168.123.36:1080 http://www.baidu.com

# 测试 Web 管理界面
curl -u admin:password http://192.168.123.36:8081/api/tunnels
```

### 5.3 浏览器验证

1. 配置浏览器代理为 `192.168.123.36:1080`（SOCKS5）
2. 访问 https://www.baidu.com
3. 观察是否通过 SSH 隧道转发

---

## 6. 安全配置

### 6.1 Web 管理界面认证

Web 管理界面默认**无需认证即可访问**，生产环境务必配置：

```bash
# 使用环境变量
SSHPROXY_WEB_USERNAME=admin SSHPROXY_WEB_PASSWORD=StrongPass123 docker compose up -d
```

或创建 `.env` 文件：

```bash
# .env 文件
SSHPROXY_WEB_USERNAME=admin
SSHPROXY_WEB_PASSWORD=StrongPass123
```

### 6.2 代理认证

在 `config/tunnels.json` 中为代理启用认证：

```json
{
  "tunnels": [{
    "name": "我的隧道",
    "socks5_auth_enabled": true,
    "socks5_username": "proxy_user",
    "socks5_password": "proxy_pass",
    "http_auth_enabled": true,
    "http_username": "proxy_user",
    "http_password": "proxy_pass"
  }]
}
```

客户端连接时需要输入用户名密码。

### 6.3 防火墙设置

确保服务器防火墙允许以下端口的入站连接：

```bash
# Ubuntu/Debian (ufw)
ufw allow 1080/tcp  # SOCKS5
ufw allow 9080/tcp  # HTTP CONNECT
ufw allow 8081/tcp  # Web UI

# CentOS/RHEL (firewalld)
firewall-cmd --permanent --add-port=1080/tcp
firewall-cmd --permanent --add-port=9080/tcp
firewall-cmd --permanent --add-port=8081/tcp
firewall-cmd --reload
```

### 6.4 宿主机防火墙（Docker 场景）

如果使用 Docker，确保 iptables 规则允许端口映射：

```bash
# 检查 Docker 端口映射
docker port sshproxy

# 确认端口已绑定到 0.0.0.0
netstat -tlnp | grep -E '1080|9080|8081'
```

---

## 7. 常见问题

### 7.1 连接失败排查

| 问题 | 可能原因 | 解决方案 |
|------|----------|----------|
| SOCKS5 连接超时 | 防火墙阻止/服务未运行 | 检查防火墙/确认容器运行中 |
| HTTP 代理返回 407 | 需要认证/认证信息错误 | 检查 tunnels.json 配置 |
| Web UI 无法访问 | 端口未映射/认证被拒绝 | 检查 docker-compose 端口映射 |
| 隧道连接失败 | SSH 密钥错误/服务器不可达 | 检查 SSH 配置和网络连通性 |

### 7.2 端口占用处理

```bash
# 查找占用端口的进程
# Linux
ss -tlnp | grep :1080

# macOS
lsof -i :1080

# Windows
netstat -ano | findstr :1080
```

### 7.3 认证问题

**Web 管理界面无法登录**：
1. 确认设置了 `SSHPROXY_WEB_USERNAME` 和 `SSHPROXY_WEB_PASSWORD` 环境变量
2. 重启容器：`docker compose restart`

**代理认证失败**：
1. 检查 tunnels.json 中的 `socks5_username/password` 是否正确
2. 确认客户端输入的认证信息匹配

### 7.4 Docker 容器问题

```bash
# 查看容器状态
docker compose ps

# 查看详细日志
docker compose logs -f sshproxy

# 重启服务
docker compose restart

# 完全重建
docker compose down && docker compose up -d
```

---

## 8. 快速参考卡

```
┌─────────────────────────────────────────────────────────────┐
│              SSHProxy 局域网部署快速参考                     │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  服务器IP: 192.168.123.36                                  │
│                                                             │
│  代理配置:                                                  │
│  ├─ SOCKS5:   192.168.123.36:1080                        │
│  └─ HTTP:     192.168.123.36:9080                         │
│                                                             │
│  管理界面:                                                  │
│  └─ URL:      http://192.168.123.36:8081                  │
│  └─ 认证:     SSHPROXY_WEB_USERNAME/PASSWORD              │
│                                                             │
│  部署命令:                                                  │
│  └─ 启动:     docker compose up -d                         │
│  └─ 停止:     docker compose down                           │
│  └─ 日志:     docker compose logs -f                        │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```
