# SSH隧道管理器 - Debian/Ubuntu 安装包

## 📦 包信息

- **包名**: sshproxy
- **版本**: 1.0.0
- **架构**: all (适用于所有架构)
- **大小**: 106.5 KB
- **依赖**: python3 (>= 3.7), python3-pyqt5, python3-paramiko, python3-psutil, python3-cryptography

## 🚀 快速安装

### 方法1: 使用安装脚本（推荐）

```bash
# 下载并运行安装脚本
chmod +x install_and_test.sh
./install_and_test.sh
```

### 方法2: 手动安装

```bash
# 安装deb包
sudo dpkg -i sshproxy_1.0.0_all.deb

# 如果有依赖问题，运行以下命令
sudo apt-get install -f
```

## 📋 系统要求

- Ubuntu 18.04+ / Debian 10+
- Python 3.7+
- 图形桌面环境（用于GUI）

## 🛠️ 安装后配置

### 配置文件位置
- **主配置**: `/etc/sshproxy/tunnels.json`
- **日志目录**: `/var/log/sshproxy/`

### 默认配置
安装后会创建默认配置文件：
```json
{
  "tunnels": [],
  "settings": {
    "auto_start": false,
    "minimize_to_tray": true,
    "check_interval": 5
  }
}
```

## 🎯 使用方法

### 启动应用

1. **命令行启动**:
   ```bash
   sshproxy
   ```

2. **图形界面启动**:
   - 在应用菜单中查找 "SSH隧道管理器"
   - 或使用桌面快捷方式

### 基本功能

- ✅ **SSH隧道管理**: 创建、编辑、删除SSH隧道
- ✅ **SOCKS5代理**: 支持SOCKS5代理服务器
- ✅ **网络测试**: 连通性测试、延迟监测
- ✅ **端口管理**: 自动检测端口占用
- ✅ **配置管理**: 导入/导出配置

## 🔧 高级配置

### 环境变量
可以通过环境变量自定义行为：
```bash
export SSHPROXY_CONFIG_DIR="/custom/config/path"
export SSHPROXY_LOG_DIR="/custom/log/path"
sshproxy
```

### 命令行参数
```bash
sshproxy --help           # 显示帮助
sshproxy --debug          # 启用调试模式
sshproxy --no-gui         # 无GUI模式
sshproxy --auto-start     # 自动启动隧道
```

## 🗑️ 卸载

### 保留配置文件
```bash
sudo dpkg -r sshproxy
```

### 完全删除
```bash
sudo dpkg -P sshproxy
```

## 📁 文件结构

安装后的文件位置：

```
/usr/bin/sshproxy                    # 启动脚本
/usr/bin/sshproxy_app.py             # 主程序
/usr/bin/src/                        # 源代码
/usr/share/applications/sshproxy.desktop  # 桌面文件
/usr/share/icons/hicolor/256x256/apps/sshproxy.svg  # 图标
/usr/share/doc/sshproxy/             # 文档
/etc/sshproxy/                       # 配置目录
/var/log/sshproxy/                   # 日志目录
```

## 🐛 故障排除

### 常见问题

1. **依赖问题**:
   ```bash
   sudo apt-get install -f
   ```

2. **权限问题**:
   ```bash
   sudo chown -R $USER:$USER /etc/sshproxy
   sudo chown -R $USER:$USER /var/log/sshproxy
   ```

3. **显示问题**:
   ```bash
   export QT_OPENGL="software"
   sshproxy
   ```

4. **无法启动**:
   ```bash
   # 检查日志
   tail -f /var/log/sshproxy/sshproxy_*.log
   
   # 调试模式
   sshproxy --debug
   ```

### 日志分析

日志文件位置：`/var/log/sshproxy/sshproxy_YYYYMMDD.log`

常见日志级别：
- `INFO`: 正常操作信息
- `WARNING`: 警告信息
- `ERROR`: 错误信息
- `DEBUG`: 调试信息（需要--debug参数）

## 📞 支持

- **项目主页**: https://github.com/napoler/sshproxy
- **问题报告**: 在GitHub Issues中提交
- **文档**: 查看应用内置帮助系统

## 📄 许可证

MIT License - 详见 `/usr/share/doc/sshproxy/copyright`