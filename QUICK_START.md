# SSH隧道管理器 - 快速启动指南

## 一键启动脚本

本项目提供了完整的一键启动脚本，支持虚拟环境管理、依赖检查和应用启动。

### Linux/macOS 用户

使用 `start.sh` 脚本：

```bash
# 基本启动
./start.sh

# 调试模式启动
./start.sh --debug

# 自动启动所有隧道
./start.sh --auto-start

# 查看帮助信息
./start.sh --help
```

### Windows 用户

使用 `start.bat` 脚本：

```cmd
# 基本启动
start.bat

# 调试模式启动
start.bat --debug

# 自动启动所有隧道
start.bat --auto-start

# 查看帮助信息
start.bat --help
```

## 脚本功能特性

### 🔧 环境检查
- **Python版本检查**：确保Python 3.7+已安装
- **项目文件验证**：检查必要文件是否存在
- **显示环境检测**：验证GUI显示环境

### 🐍 虚拟环境管理
- **自动创建**：如果不存在则自动创建虚拟环境
- **智能激活**：自动激活虚拟环境
- **依赖隔离**：确保项目依赖独立安装

### 📦 依赖管理
- **自动安装**：根据requirements.txt安装依赖
- **版本检查**：验证所有依赖是否正确安装
- **智能更新**：检测并更新过时的依赖包

### 🗂️ 目录结构
- **自动创建**：创建config、logs、data等必要目录
- **配置初始化**：生成默认配置文件
- **权限设置**：设置合适的文件权限

### 🚀 启动选项
- **正常模式**：标准启动应用
- **调试模式**：启用详细日志输出
- **自动启动**：启动时自动运行所有标记的隧道

## 使用示例

### 首次运行
```bash
# Linux/macOS
./start.sh

# Windows
start.bat
```

脚本会自动：
1. 检查Python环境
2. 创建虚拟环境
3. 安装依赖包
4. 创建配置文件
5. 启动应用

### 开发调试
```bash
# 启用调试模式
./start.sh --debug
```

调试模式会：
- 显示详细日志
- 启用调试级别日志
- 输出更多运行信息

### 生产环境
```bash
# 自动启动隧道
./start.sh --auto-start
```

## 故障排除

### 常见问题

#### 1. Python版本过低
```
[ERROR] Python版本过低: 3.6，需要 3.7 或更高版本
```
**解决方案**：安装Python 3.7或更高版本

#### 2. 虚拟环境创建失败
```
[ERROR] 虚拟环境创建失败
```
**解决方案**：
- 确保有足够的磁盘空间
- 检查Python安装是否完整
- 尝试手动创建：`python3 -m venv venv`

#### 3. 依赖安装失败
```
[ERROR] 依赖包安装失败
```
**解决方案**：
- 检查网络连接
- 更新pip：`pip install --upgrade pip`
- 使用国内镜像：`pip install -i https://pypi.tuna.tsinghua.edu.cn/simple -r requirements.txt`

#### 4. GUI无法显示
```
[WARNING] 未检测到DISPLAY环境变量
```
**解决方案**（Linux）：
- 本地运行：确保已启动图形界面
- SSH连接：使用X11转发：`ssh -X user@host`

#### 5. 权限问题
```
[ERROR] 权限不足
```
**解决方案**：
```bash
# Linux/macOS
chmod +x start.sh

# Windows
# 以管理员身份运行命令提示符
```

### 手动启动步骤

如果一键脚本出现问题，可以手动执行以下步骤：

```bash
# 1. 创建虚拟环境
python3 -m venv venv

# 2. 激活虚拟环境
source venv/bin/activate  # Linux/macOS
# 或
venv\Scripts\activate.bat  # Windows

# 3. 升级pip
pip install --upgrade pip

# 4. 安装依赖
pip install -r requirements.txt

# 5. 创建目录
mkdir -p config logs data

# 6. 启动应用
python main.py
```

## 高级配置

### 环境变量
脚本会自动设置以下环境变量：
- `PYTHONPATH`：Python模块搜索路径
- `SSHPROXY_CONFIG_DIR`：配置文件目录
- `SSHPROXY_LOG_DIR`：日志文件目录

### 自定义配置
可以通过修改以下文件来自定义配置：
- `config/tunnels.json`：隧道配置
- `requirements.txt`：依赖包列表
- `main.py`：主程序参数

## 性能优化

### 启动速度优化
- 使用SSD存储
- 确保有足够内存
- 关闭不必要的后台程序

### 依赖安装优化
```bash
# 使用国内镜像加速
pip install -i https://pypi.tuna.tsinghua.edu.cn/simple -r requirements.txt

# 或者配置永久镜像
pip config set global.index-url https://pypi.tuna.tsinghua.edu.cn/simple
```

## 安全注意事项

1. **虚拟环境隔离**：始终使用虚拟环境运行
2. **权限控制**：不要以root用户运行（除非必要）
3. **网络安全**：在防火墙环境中注意端口开放
4. **配置安全**：妥善保管SSH密钥和密码

## 技术支持

如果遇到问题，请按以下步骤排查：

1. 查看脚本输出的错误信息
2. 检查logs目录下的日志文件
3. 尝试手动启动步骤
4. 提交Issue到项目仓库

---

**SSH隧道管理器** - 让隧道管理变得简单高效！