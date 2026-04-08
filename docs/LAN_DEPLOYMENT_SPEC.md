# SSHProxy 局域网部署规范

## 1. 背景与目标

### 核心目标
将 SSHProxy 优化为支持局域网多设备接入、安全可控的代理服务部署方案。

### 当前状态 ✅
- Docker 容器化部署已完成
- ✅ 已改用 bridge 网络模式（docker-compose.yml）
- ✅ Web 管理界面已添加 HTTP Basic 认证（web_manager.py）
- ✅ 代理服务支持 IP 访问控制（SSHPROXY_ALLOWED_CLIENTS）

### 目标状态
- 支持局域网设备通过 SOCKS5/HTTP CONNECT 代理接入
- Web 管理界面添加 HTTP Basic 认证
- 配置文件支持局域网访问控制（IP 白名单）
- 提供 Nginx 反向代理配置示例（HTTPS + 认证）

---

## 2. 功能需求

### 2.1 代理服务（核心）

| 端口 | 协议 | 用途 | 认证 |
|------|------|------|------|
| 1080 | SOCKS5 | 代理入口 | 可选用户名/密码 |
| 9080→8080 | HTTP CONNECT | HTTP 代理（映射9080到容器内8080） | 可选用户名/密码 |
| 8081 | HTTP REST API | Web 管理界面 | **必须** HTTP Basic |

### 2.2 Web 管理界面认证

**需求**：HTTP Basic 认证保护管理界面
- 通过环境变量配置用户名密码
- `SSHPROXY_WEB_USERNAME` / `SSHPROXY_WEB_PASSWORD`
- 默认拒绝访问，需显式配置

### 2.3 代理访问控制

**需求**：基于 IP 的访问控制
- `SSHPROXY_ALLOWED_CLIENTS`：允许访问的 IP 列表，逗号分隔
- 默认仅允许 `127.0.0.1` 和 `::1`
- 支持 CIDR 格式（如 `192.168.1.0/24`）

### 2.4 Nginx 反向代理配置

**需求**：提供生产环境 HTTPS + 认证配置
- HTTPS 终止
- HTTP Basic 认证
- WebSocket 支持（管理界面可能使用）

---

## 3. 技术方案

### 3.1 Web 管理界面认证

使用 Flask-HTTPAuth 实现 HTTP Basic 认证：

```python
from flask_httpauth import HTTPBasicAuth
auth = HTTPBasicAuth()

@auth.verify_password
def verify_password(username, password):
    expected_user = os.environ.get('SSHPROXY_WEB_USERNAME', '')
    expected_pass = os.environ.get('SSHPROXY_WEB_PASSWORD', '')
    return username == expected_user and password == expected_pass
```

### 3.2 代理访问控制

在 SOCKS5Server 和 HTTPProxyServer 中添加连接拦截：

```python
def _is_allowed_ip(client_ip: str) -> bool:
    allowed = os.environ.get('SSHPROXY_ALLOWED_CLIENTS', '127.0.0.1,::1')
    # 支持 CIDR 解析
    for net in allowed.split(','):
        if '/' in net:
            if ip_in_cidr(client_ip, net):
                return True
        elif client_ip == net.strip():
            return True
    return False
```

### 3.3 Docker 网络优化

**当前问题**：`network_mode: host` 绕过 Docker 网络隔离

**推荐方案**：使用 bridge 网络 + 端口映射

```yaml
services:
  sshproxy:
    network_mode: bridge  # 替换 host
    ports:
      - "1080:1080"   # SOCKS5
      - "9080:8080"  # HTTP CONNECT（映射宿主机9080到容器内8080）
      - "8081:8081"   # Web UI
```

### 3.4 Nginx 配置

```nginx
server {
    listen 443 ssl;
    server_name sshproxy.lan;

    ssl_certificate /path/to/cert.pem;
    ssl_certificate_key /path/to/key.pem;

    # HTTP Basic 认证（可选双重认证）
    auth_basic "SSHProxy Management";
    auth_basic_user_file /etc/nginx/.htpasswd;

    location / {
        proxy_pass http://127.0.0.1:8081;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;

        # WebSocket 支持
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
    }
}
```

---

## 4. 环境变量清单

| 变量 | 默认值 | 说明 |
|------|--------|------|
| `SSHPROXY_WEB_USERNAME` | (无) | Web 管理界面用户名，必填 |
| `SSHPROXY_WEB_PASSWORD` | (无) | Web 管理界面密码，必填 |
| `SSHPROXY_ALLOWED_CLIENTS` | `127.0.0.1,::1` | 允许的客户端 IP/CIDR |
| `SSHPROXY_CORS_ORIGINS` | (同源) | CORS 白名单 |
| `SSHPROXY_KNOWN_HOSTS` | (无) | SSH known_hosts 文件路径 |
| `SSHPROXY_FERNET_KEY` | (自动生成) | 密码加密密钥 |

---

## 5. 部署拓扑

```
┌─────────────────────────────────────────────────────────────┐
│                     局域网                                  │
│                                                             │
│   ┌─────────┐   ┌─────────┐   ┌─────────┐                  │
│   │  PC 1   │   │  PC 2   │   │ 手机    │  ...           │
│   └────┬────┘   └────┬────┘   └────┬────┘                  │
│        │              │              │                       │
│        └──────────────┼──────────────┘                       │
│                       │                                      │
│                       ▼                                      │
│              ┌────────────────┐                              │
│              │  SSHProxy      │                              │
│              │  ┌──────────┐  │                              │
│              │  │ SOCKS5   │  │ :1080                       │
│              │  ├──────────┤  │                              │
│              │  │ HTTP代理  │  │ :8080                       │
│              │  ├──────────┤  │                              │
│              │  │ Web UI   │  │ :8081 (需认证)              │
│              │  └──────────┘  │                              │
│              └───────┬────────┘                              │
│                      │                                      │
│                      │ 可选：Nginx 反向代理                 │
│                      ▼                                      │
│              ┌────────────────┐                              │
│              │   Nginx        │  :443 (HTTPS)               │
│              │   + HTTPS      │                              │
│              │   + 认证       │                              │
│              └────────────────┘                              │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

---

## 6. 文件变更清单

| 文件 | 变更类型 | 说明 |
|------|----------|------|
| `src/web_manager.py` | 修改 | 添加 HTTP Basic 认证 |
| `src/ssh_tunnel.py` | 修改 | 添加 IP 访问控制 |
| `docker-compose.yml` | 修改 | 改用 bridge 网络 |
| `docker-compose.example.yml` | 新增 | 保留 host 模式示例 |
| `docs/nginx-sshproxy.conf` | 新增 | Nginx 反向代理配置 |
| `docs/LAN_DEPLOYMENT.md` | 新增 | 局域网部署指南 |

---

## 7. 安全考量

| 风险 | 缓解措施 |
|------|----------|
| 代理被未授权使用 | IP 白名单 + 用户认证 |
| 管理界面被未授权访问 | HTTP Basic 强制认证 |
| 密码在环境变量中泄露 | 使用 Kubernetes Secrets 或 Vault |
| 中间人攻击 | Nginx HTTPS + 客户端证书 |
| 代理被用于恶意流量 | 记录访问日志 + 流量限制 |

---

## 8. 验证清单

- [ ] Web 管理界面访问需要输入用户名密码
- [ ] 未授权 IP 无法连接 SOCKS5/HTTP 代理
- [ ] 授权 IP 可以正常使用代理
- [ ] Docker bridge 模式下端口映射正常
- [ ] Nginx 反向代理配置可正常工作
