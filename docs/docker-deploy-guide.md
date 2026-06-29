# Docker 部署指南

## 快速开始

```bash
# 1. 构建并启动
docker compose up -d --build

# 2. 查看日志
docker compose logs -f

# 3. 访问 Web 管理界面
# http://localhost:8081
# 默认账号: admin / sshproxy_default_change_me

# 4. 停止
docker compose down
```

## 端口说明

| 端口 | 用途 | 说明 |
|------|------|------|
| 1080 | SOCKS5 代理 | 容器内外一致 |
| 9080 | HTTP 代理 | 映射到容器内 8080 端口 |
| 8081 | Web 管理界面 | 用于隧道管理 |

## SSH 目标地址配置

Docker 容器内 `127.0.0.1` 指向容器自身，而非宿主机。有两种方式连接宿主机的 SSH 服务：

### 方式 1：使用 host.docker.internal（推荐）

修改 `config/tunnels.json` 中的 `ssh_host`：

```json
{
  "tunnels": [{
    "name": "我的隧道",
    "ssh_host": "host.docker.internal",
    "ssh_port": 22,
    ...
  }]
}
```

### 方式 2：使用 Docker 桥接网关

如果 `host.docker.internal` 不可用，使用宿主机 IP：

```json
{
  "tunnels": [{
    "name": "我的隧道",
    "ssh_host": "172.20.0.1",
    ...
  }]
}
```

### 方式 3：使用 host 网络模式

在 `docker-compose.yml` 中将网络改为 `network_mode: host`：

```yaml
services:
  sshproxy:
    network_mode: host
```

这样容器内 `127.0.0.1` 就直接指向宿主机。

## 环境变量

| 变量 | 默认值 | 说明 |
|------|--------|------|
| SSHPROXY_WEB_USERNAME | admin | Web 管理界面用户名 |
| SSHPROXY_WEB_PASSWORD | sshproxy_default_change_me | Web 管理界面密码（**必须修改！**） |
| SSHPROXY_FERNET_KEY | (空) | Fernet 加密密钥 |
| SSHPROXY_ALLOWED_CLIENTS | (空) | 允许的客户端 IP/CIDR |
| SSHPROXY_CORS_ORIGINS | (空) | CORS 允许的域名 |
| LOG_LEVEL | DEBUG | 日志级别 |

### 生成 Fernet 密钥

```bash
python3 -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

## 配置文件持久化

- `./config` 挂载到 `/app/config` — 隧道配置持久化
- `~/.ssh` 挂载到 `/root/.ssh:ro` — SSH 密钥只读挂载
- `sshproxy_data` Docker volume — 额外数据持久化

## 安全建议

1. **修改默认密码**：`SSHPROXY_WEB_PASSWORD` 必须修改为强密码
2. **配置 Fernet 密钥**：生产环境必须设置 `SSHPROXY_FERNET_KEY`
3. **启用 IP 访问控制**：设置 `SSHPROXY_ALLOWED_CLIENTS` 限制访问来源
4. **使用 HTTPS**：生产环境建议通过 Nginx 反向代理启用 TLS
5. **SSH 密钥认证**：优先使用密钥而非密码

## 故障排查

### 隧道启动失败

检查日志：
```bash
docker logs sshproxy
```

常见原因：
- SSH 目标地址不正确（见上方 SSH 目标地址配置）
- SSH 密钥权限问题（容器内挂载为只读）
- 防火墙阻止了 SSH 连接

### Web 管理界面无法访问

1. 确认端口映射正确：`docker compose ps`
2. 检查容器状态：`docker compose logs`
3. 确认防火墙允许 8081 端口

### 端口冲突

修改 `docker-compose.yml` 中的端口映射：
```yaml
ports:
  - "新端口:8081"  # Web 管理界面
  - "新端口:8080"  # HTTP 代理
```
