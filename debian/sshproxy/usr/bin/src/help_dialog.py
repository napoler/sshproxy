#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
帮助对话框模块
提供完整的软件帮助文档和功能说明
"""

from PyQt5.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QTextEdit, 
                            QPushButton, QLabel, QTreeWidget, QTreeWidgetItem,
                            QSplitter, QWidget, QScrollArea)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont


class HelpDialog(QDialog):
    """帮助对话框"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("SSH隧道管理器 - 帮助文档")
        self.setMinimumSize(900, 700)
        self.resize(1000, 800)
        self.init_ui()
        
    def init_ui(self):
        """初始化用户界面"""
        layout = QVBoxLayout()
        
        # 创建分割器
        splitter = QSplitter(Qt.Horizontal)
        
        # 左侧目录树
        self.tree_widget = QTreeWidget()
        self.tree_widget.setHeaderLabel("帮助目录")
        self.tree_widget.setMaximumWidth(250)
        self.tree_widget.itemClicked.connect(self.on_tree_item_clicked)
        
        # 右侧内容显示
        self.content_widget = QTextEdit()
        self.content_widget.setReadOnly(True)
        self.content_widget.setFont(QFont("Microsoft YaHei", 10))
        
        # 添加到分割器
        splitter.addWidget(self.tree_widget)
        splitter.addWidget(self.content_widget)
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)
        
        # 按钮区域
        button_layout = QHBoxLayout()
        
        self.home_btn = QPushButton("首页")
        self.home_btn.clicked.connect(self.show_home)
        
        self.back_btn = QPushButton("后退")
        self.back_btn.clicked.connect(self.go_back)
        
        self.forward_btn = QPushButton("前进")
        self.forward_btn.clicked.connect(self.go_forward)
        
        self.close_btn = QPushButton("关闭")
        self.close_btn.clicked.connect(self.accept)
        
        button_layout.addWidget(self.home_btn)
        button_layout.addWidget(self.back_btn)
        button_layout.addWidget(self.forward_btn)
        button_layout.addStretch()
        button_layout.addWidget(self.close_btn)
        
        # 添加到主布局
        layout.addWidget(splitter)
        layout.addLayout(button_layout)
        
        self.setLayout(layout)
        
        # 初始化内容
        self.init_help_content()
        self.navigation_history = []
        self.current_index = -1
        
        # 显示首页
        self.show_home()
    
    def init_help_content(self):
        """初始化帮助内容"""
        # 创建目录结构
        root_item = QTreeWidgetItem(self.tree_widget, ["SSH隧道管理器帮助"])
        root_item.setExpanded(True)
        
        # 快速开始
        quick_start = QTreeWidgetItem(root_item, ["快速开始"])
        quick_start.addChild(QTreeWidgetItem(["安装说明"]))
        quick_start.addChild(QTreeWidgetItem(["第一次使用"]))
        quick_start.addChild(QTreeWidgetItem(["基本操作"]))
        
        # 功能介绍
        features = QTreeWidgetItem(root_item, ["功能介绍"])
        features.addChild(QTreeWidgetItem(["隧道管理"]))
        features.addChild(QTreeWidgetItem(["SOCKS5代理"]))
        features.addChild(QTreeWidgetItem(["端口检测"]))
        features.addChild(QTreeWidgetItem(["配置管理"]))
        
        # 使用指南
        guide = QTreeWidgetItem(root_item, ["使用指南"])
        guide.addChild(QTreeWidgetItem(["创建隧道"]))
        guide.addChild(QTreeWidgetItem(["管理隧道"]))
        guide.addChild(QTreeWidgetItem(["使用说明"]))
        guide.addChild(QTreeWidgetItem(["故障排除"]))
        
        # 高级功能
        advanced = QTreeWidgetItem(root_item, ["高级功能"])
        advanced.addChild(QTreeWidgetItem(["批量操作"]))
        advanced.addChild(QTreeWidgetItem(["配置导入导出"]))
        advanced.addChild(QTreeWidgetItem(["日志管理"]))
        advanced.addChild(QTreeWidgetItem(["性能优化"]))
        
        # 技术参考
        reference = QTreeWidgetItem(root_item, ["技术参考"])
        reference.addChild(QTreeWidgetItem(["配置文件格式"]))
        reference.addChild(QTreeWidgetItem(["命令行参数"]))
        reference.addChild(QTreeWidgetItem(["API文档"]))
        reference.addChild(QTreeWidgetItem(["常见问题"]))
        
        # 关于
        about = QTreeWidgetItem(root_item, ["关于"])
        about.addChild(QTreeWidgetItem(["版本信息"]))
        about.addChild(QTreeWidgetItem(["许可证"]))
        about.addChild(QTreeWidgetItem(["技术支持"]))
    
    def on_tree_item_clicked(self, item, column):
        """处理树项目点击事件"""
        item_text = item.text(0)
        
        # 记录导航历史
        if self.current_index < len(self.navigation_history) - 1:
            self.navigation_history = self.navigation_history[:self.current_index + 1]
        self.navigation_history.append(item_text)
        self.current_index = len(self.navigation_history) - 1
        
        # 显示对应内容
        self.show_content(item_text)
        
        # 更新按钮状态
        self.update_navigation_buttons()
    
    def show_content(self, title):
        """显示指定标题的内容"""
        content = self.get_content_by_title(title)
        self.content_widget.setHtml(content)
    
    def get_content_by_title(self, title):
        """根据标题获取内容"""
        content_map = {
            "SSH隧道管理器帮助": self.get_home_content(),
            "安装说明": self.get_install_content(),
            "第一次使用": self.get_first_use_content(),
            "基本操作": self.get_basic_operations_content(),
            "隧道管理": self.get_tunnel_management_content(),
            "SOCKS5代理": self.get_socks5_content(),
            "端口检测": self.get_port_detection_content(),
            "配置管理": self.get_config_management_content(),
            "创建隧道": self.get_create_tunnel_content(),
            "管理隧道": self.get_manage_tunnel_content(),
            "使用说明": self.get_usage_guide_content(),
            "故障排除": self.get_troubleshooting_content(),
            "批量操作": self.get_batch_operations_content(),
            "配置导入导出": self.get_import_export_content(),
            "日志管理": self.get_log_management_content(),
            "性能优化": self.get_performance_content(),
            "配置文件格式": self.get_config_format_content(),
            "命令行参数": self.get_cli_params_content(),
            "API文档": self.get_api_content(),
            "常见问题": self.get_faq_content(),
            "版本信息": self.get_version_info_content(),
            "许可证": self.get_license_content(),
            "技术支持": self.get_support_content()
        }
        
        return content_map.get(title, self.get_default_content())
    
    def get_home_content(self):
        """获取首页内容"""
        return """
        <h1>SSH隧道管理器</h1>
        <h2>欢迎使用SSH隧道管理器！</h2>
        
        <p>SSH隧道管理器是一个基于Python和PyQt5开发的图形化SSH端口转发管理工具，提供直观的界面来管理SSH隧道连接。</p>
        
        <h3>主要特性</h3>
        <ul>
            <li>🚀 <strong>图形化管理界面</strong> - 直观的PyQt5 GUI界面，操作简单</li>
            <li>🌐 <strong>多隧道管理</strong> - 支持同时管理多个SSH隧道连接</li>
            <li>📊 <strong>实时状态监控</strong> - 实时显示隧道连接状态和性能指标</li>
            <li>🔍 <strong>端口占用检测</strong> - 自动检测端口占用并提供解决方案</li>
            <li>💾 <strong>配置导入导出</strong> - 支持配置文件的备份和迁移</li>
            <li>📝 <strong>日志系统</strong> - 完整的日志记录和查看功能</li>
            <li>🌍 <strong>SOCKS5代理</strong> - 支持创建SOCKS5代理服务器</li>
        </ul>
        
        <h3>快速导航</h3>
        <p>点击左侧目录树查看详细的功能说明和使用指南。</p>
        
        <h3>获取帮助</h3>
        <p>如果您在使用过程中遇到问题，可以查看"故障排除"部分或联系技术支持。</p>
        """
    
    def get_install_content(self):
        """获取安装说明内容"""
        return """
        <h1>安装说明</h1>
        
        <h2>系统要求</h2>
        <ul>
            <li>Python 3.6 或更高版本</li>
            <li>Windows / macOS / Linux 操作系统</li>
            <li>网络连接（用于安装依赖）</li>
        </ul>
        
        <h2>安装步骤</h2>
        
        <h3>1. 下载项目</h3>
        <pre><code>git clone https://github.com/napoler/sshproxy.git
cd sshproxy</code></pre>
        
        <h3>2. 创建虚拟环境（推荐）</h3>
        <pre><code>python -m venv venv

# Windows
venv\\Scripts\\activate

# Linux/macOS
source venv/bin/activate</code></pre>
        
        <h3>3. 安装依赖</h3>
        <pre><code>pip install -r requirements.txt</code></pre>
        
        <h3>4. 运行应用</h3>
        <pre><code>python main.py</code></pre>
        
        <h2>使用启动脚本（推荐）</h2>
        
        <h3>Windows</h3>
        <pre><code>start.bat</code></pre>
        
        <h3>Linux/macOS</h3>
        <pre><code>chmod +x start.sh
./start.sh</code></pre>
        
        <p>启动脚本会自动：</p>
        <ul>
            <li>检查Python环境</li>
            <li>创建虚拟环境（如果不存在）</li>
            <li>安装/更新依赖包</li>
            <li>启动应用程序</li>
        </ul>
        """
    
    def get_first_use_content(self):
        """获取第一次使用内容"""
        return """
        <h1>第一次使用</h1>
        
        <h2>启动应用</h2>
        <p>首次启动SSH隧道管理器后，您会看到主界面，包含以下主要区域：</p>
        <ul>
            <li><strong>工具栏</strong> - 包含添加、编辑、删除、启动、停止隧道的按钮</li>
            <li><strong>隧道列表</strong> - 显示所有配置的隧道及其状态</li>
            <li><strong>标签页</strong> - 隧道管理、日志查看、设置</li>
            <li><strong>状态栏</strong> - 显示应用状态和操作提示</li>
        </ul>
        
        <h2>创建第一个隧道</h2>
        
        <h3>1. 点击"添加隧道"按钮</h3>
        <p>在工具栏中点击"添加隧道"按钮，打开隧道配置对话框。</p>
        
        <h3>2. 填写基本信息</h3>
        <ul>
            <li><strong>隧道名称</strong> - 为隧道起一个有意义的名字</li>
            <li><strong>SSH主机</strong> - 目标服务器的IP地址或域名</li>
            <li><strong>SSH端口</strong> - SSH服务端口（默认22）</li>
            <li><strong>用户名</strong> - SSH登录用户名</li>
            <li><strong>密码或密钥文件</strong> - 选择一种认证方式</li>
        </ul>
        
        <h3>3. 配置端口转发</h3>
        <ul>
            <li><strong>隧道类型</strong> - 选择"本地端口转发"或"SOCKS5代理"</li>
            <li><strong>本地端口</strong> - 本地监听端口号</li>
            <li><strong>远程地址</strong> - 目标服务地址（仅本地端口转发）</li>
        </ul>
        
        <h3>4. 保存并启动</h3>
        <p>点击"确定"保存配置，然后点击"启动隧道"按钮开始连接。</p>
        
        <h2>验证连接</h2>
        <p>隧道启动后，状态会显示为"已连接"，您可以通过以下方式验证：</p>
        <ul>
            <li>查看隧道状态指示器</li>
            <li>点击"使用说明"查看连接方法</li>
            <li>检查应用程序是否能访问远程服务</li>
        </ul>
        """
    
    def get_basic_operations_content(self):
        """获取基本操作内容"""
        return """
        <h1>基本操作</h1>
        
        <h2>隧道管理</h2>
        
        <h3>启动隧道</h3>
        <ul>
            <li>选择要启动的隧道</li>
            <li>点击"启动隧道"按钮</li>
            <li>或使用隧道行内的"启动"按钮</li>
        </ul>
        
        <h3>停止隧道</h3>
        <ul>
            <li>选择要停止的隧道</li>
            <li>点击"停止隧道"按钮</li>
            <li>或使用隧道行内的"停止"按钮</li>
        </ul>
        
        <h3>编辑隧道</h3>
        <ul>
            <li>选择要编辑的隧道</li>
            <li>点击"编辑隧道"按钮</li>
            <li>修改配置后点击"确定"</li>
        </ul>
        
        <h3>删除隧道</h3>
        <ul>
            <li>选择要删除的隧道</li>
            <li>点击"删除隧道"按钮</li>
            <li>确认删除操作</li>
        </ul>
        
        <h2>批量操作</h2>
        
        <h3>启动所有隧道</h3>
        <p>点击"启动所有"按钮可以一键启动所有配置的隧道。</p>
        
        <h3>停止所有隧道</h3>
        <p>点击"停止所有"按钮可以一键停止所有运行的隧道。</p>
        
        <h2>查看使用说明</h2>
        <p>每个隧道都有详细的使用说明，包括：</p>
        <ul>
            <li>连接地址和端口</li>
            <li>具体的使用示例</li>
            <li>常见客户端配置</li>
            <li>故障排除指南</li>
        </ul>
        
        <p>点击隧道行内的"使用说明"按钮即可查看。</p>
        
        <h2>状态监控</h2>
        <p>应用会自动监控隧道状态，实时更新显示：</p>
        <ul>
            <li><strong>已停止</strong> - 隧道未启动</li>
            <li><strong>连接中</strong> - 正在建立连接</li>
            <li><strong>已连接</strong> - 连接成功，可以正常使用</li>
            <li><strong>错误</strong> - 连接失败，查看错误信息</li>
            <li><strong>端口占用</strong> - 本地端口被占用，提供解决方案</li>
        </ul>
        """
    
    def get_tunnel_management_content(self):
        """获取隧道管理内容"""
        return """
        <h1>隧道管理</h1>
        
        <h2>隧道类型</h2>
        
        <h3>本地端口转发</h3>
        <p>将远程服务的端口转发到本地，实现安全的远程访问。</p>
        <ul>
            <li><strong>适用场景</strong>：访问远程数据库、Web服务、API等</li>
            <li><strong>优势</strong>：配置简单，性能优秀</li>
            <li><strong>限制</strong>：一个隧道只能转发一个服务端口</li>
        </ul>
        
        <h3>SOCKS5代理</h3>
        <p>创建本地SOCKS5代理服务器，将所有TCP流量通过SSH隧道转发。</p>
        <ul>
            <li><strong>适用场景</strong>：全局代理、浏览器代理、应用程序代理</li>
            <li><strong>优势</strong>：一个代理处理所有流量，配置灵活</li>
            <li><strong>限制</strong>：不支持UDP流量</li>
        </ul>
        
        <h2>隧道配置</h2>
        
        <h3>基本配置</h3>
        <ul>
            <li><strong>隧道名称</strong>：唯一标识，便于管理</li>
            <li><strong>SSH主机</strong>：目标服务器地址</li>
            <li><strong>SSH端口</strong>：SSH服务端口（通常为22）</li>
            <li><strong>认证方式</strong>：密码或密钥文件</li>
        </ul>
        
        <h3>高级配置</h3>
        <ul>
            <li><strong>本地绑定地址</strong>：默认为127.0.0.1</li>
            <li><strong>端口选择</strong>：避免使用系统保留端口</li>
            <li><strong>连接超时</strong>：设置连接超时时间</li>
            <li><strong>自动重连</strong>：连接断开时自动重连</li>
        </ul>
        
        <h2>隧道状态</h2>
        
        <h3>状态说明</h3>
        <ul>
            <li><strong>已停止</strong>：隧道未运行，可以启动</li>
            <li><strong>连接中</strong>：正在建立SSH连接</li>
            <li><strong>已连接</strong>：连接成功，可以正常使用</li>
            <li><strong>错误</strong>：连接失败，查看错误信息</li>
            <li><strong>端口占用</strong>：本地端口被占用</li>
        </ul>
        
        <h3>状态监控</h3>
        <p>应用会定期检查隧道状态，自动更新显示：</p>
        <ul>
            <li>默认检查间隔：5秒</li>
            <li>可在设置中调整检查间隔</li>
            <li>支持实时状态通知</li>
        </ul>
        
        <h2>隧道分组</h2>
        <p>支持将隧道分组管理，便于批量操作：</p>
        <ul>
            <li>创建业务相关的隧道组</li>
            <li>批量启动/停止组内隧道</li>
            <li>查看组内隧道状态</li>
        </ul>
        """
    
    def get_socks5_content(self):
        """获取SOCKS5代理内容"""
        return """
        <h1>SOCKS5代理</h1>
        
        <h2>什么是SOCKS5代理？</h2>
        <p>SOCKS5是一种网络代理协议，允许客户端通过代理服务器与目标服务器建立连接。SSH隧道管理器可以在本地创建SOCKS5代理服务器，所有流量通过SSH隧道安全转发。</p>
        
        <h2>SOCKS5代理优势</h2>
        <ul>
            <li><strong>全局代理</strong>：一个代理处理所有应用程序流量</li>
            <li><strong>协议透明</strong>：支持HTTP、HTTPS、FTP等多种协议</li>
            <li><strong>安全加密</strong>：所有流量通过SSH隧道加密</li>
            <li><strong>配置灵活</strong>：支持系统级和应用级代理设置</li>
        </ul>
        
        <h2>创建SOCKS5代理隧道</h2>
        
        <h3>1. 添加隧道</h3>
        <ul>
            <li>点击"添加隧道"按钮</li>
            <li>选择隧道类型为"SOCKS5代理"</li>
        </ul>
        
        <h3>2. 配置参数</h3>
        <ul>
            <li><strong>本地端口</strong>：SOCKS5代理监听端口（如1080）</li>
            <li><strong>绑定地址</strong>：代理绑定地址（默认127.0.0.1）</li>
            <li><strong>SSH连接</strong>：配置SSH服务器连接信息</li>
        </ul>
        
        <h3>3. 启动代理</h3>
        <ul>
            <li>点击"确定"保存配置</li>
            <li>点击"启动隧道"开始代理服务</li>
            <li>状态显示为"已连接"表示代理就绪</li>
        </ul>
        
        <h2>系统代理设置</h2>
        
        <h3>Windows</h3>
        <ol>
            <li>打开"设置" → "网络和Internet" → "代理"</li>
            <li>选择"使用代理服务器"</li>
            <li>地址：127.0.0.1</li>
            <li>端口：1080（或您配置的端口）</li>
            <li>点击"保存"</li>
        </ol>
        
        <h3>macOS</h3>
        <ol>
            <li>打开"系统偏好设置" → "网络"</li>
            <li>选择当前网络连接 → "高级" → "代理"</li>
            <li>勾选"SOCKS代理"</li>
            <li>SOCKS代理服务器：127.0.0.1</li>
            <li>端口：1080</li>
            <li>点击"好"</li>
        </ol>
        
        <h3>Linux</h3>
        <pre><code>export http_proxy=socks5://127.0.0.1:1080
export https_proxy=socks5://127.0.0.1:1080
export all_proxy=socks5://127.0.0.1:1080</code></pre>
        
        <h2>应用程序代理配置</h2>
        
        <h3>浏览器</h3>
        <ul>
            <li><strong>Chrome/Edge</strong>：启动参数 <code>--proxy-server=socks5://127.0.0.1:1080</code></li>
            <li><strong>Firefox</strong>：设置 → 网络设置 → 手动代理配置 → SOCKS5</li>
        </ul>
        
        <h3>开发工具</h3>
        <ul>
            <li><strong>Git</strong>：<code>git config --global http.proxy socks5://127.0.0.1:1080</code></li>
            <li><strong>curl</strong>：<code>curl --socks5 127.0.0.1:1080 http://example.com</code></li>
            <li><strong>SSH</strong>：<code>ssh -o ProxyCommand="nc -X 5 -x 127.0.0.1:1080 %h %p" user@target</code></li>
        </ul>
        
        <h2>注意事项</h2>
        <ul>
            <li>SOCKS5代理只支持TCP流量，不支持UDP</li>
            <li>确保防火墙允许本地端口连接</li>
            <li>代理服务器本身不提供认证，安全由SSH隧道保证</li>
            <li>使用完毕后及时停止代理以释放资源</li>
        </ul>
        """
    
    def get_port_detection_content(self):
        """获取端口检测内容"""
        return """
        <h1>端口检测</h1>
        
        <h2>端口占用检测</h2>
        <p>SSH隧道管理器具有智能端口检测功能，可以：</p>
        <ul>
            <li>自动检测本地端口是否被占用</li>
            <li>识别占用端口的进程信息</li>
            <li>提供多种解决方案</li>
            <li>自动查找可用端口</li>
        </ul>
        
        <h2>检测时机</h2>
        <ul>
            <li><strong>创建隧道时</strong>：检查配置的本地端口</li>
            <li><strong>启动隧道时</strong>：再次验证端口可用性</li>
            <li><strong>端口变更时</strong>：实时检查新端口状态</li>
        </ul>
        
        <h2>端口信息</h2>
        <p>当检测到端口占用时，会显示以下信息：</p>
        <ul>
            <li><strong>端口号</strong>：被占用的端口号</li>
            <li><strong>进程名称</strong>：占用端口的进程名</li>
            <li><strong>进程ID</strong>：占用端口的进程ID</li>
            <li><strong>命令行</strong>：进程启动命令</li>
        </ul>
        
        <h2>解决方案</h2>
        
        <h3>1. 更换端口</h3>
        <p>自动查找可用端口并更新配置：</p>
        <ul>
            <li>从当前端口开始向上查找</li>
            <li>找到第一个可用端口</li>
            <li>自动更新隧道配置</li>
            <li>重新启动隧道</li>
        </ul>
        
        <h3>2. 终止进程</h3>
        <p>强制终止占用端口的进程：</p>
        <ul>
            <li>显示进程详细信息</li>
            <li>用户确认后终止进程</li>
            <li>支持Windows和Linux系统</li>
            <li>自动清理资源</li>
        </ul>
        
        <h3>3. 重试连接</h3>
        <p>等待端口释放后重试：</p>
        <ul>
            <li>等待进程自然结束</li>
            <li>定期检查端口状态</li>
            <li>端口可用时自动连接</li>
        </ul>
        
        <h2>手动端口检查</h3>
        
        <h3>使用"检查端口"按钮</h3>
        <ul>
            <li>在隧道编辑对话框中点击"检查端口"</li>
            <li>实时显示端口状态</li>
            <li>提供端口使用建议</li>
        </ul>
        
        <h3>命令行检查</h3>
        <pre><code># Windows
netstat -ano | findstr :端口号

# Linux/macOS
netstat -tulpn | grep :端口号
lsof -i :端口号</code></pre>
        
        <h2>常见端口问题</h2>
        
        <h3>系统保留端口</h3>
        <ul>
            <li>避免使用1-1024的保留端口</li>
            <li>某些系统服务占用特定端口</li>
            <li>建议使用8000-65535范围</li>
        </ul>
        
        <h3>应用程序冲突</h3>
        <ul>
            <li>多个隧道使用相同端口</li>
            <li>其他应用程序占用端口</li>
            <li>服务重启后端口未释放</li>
        </ul>
        
        <h3>防火墙影响</h3>
        <ul>
            <li>防火墙阻止端口访问</li>
            <li>安全软件限制端口使用</li>
            <li>网络策略影响端口可用性</li>
        </ul>
        
        <h2>最佳实践</h2>
        <ul>
            <li>使用约定俗成的端口号（如1080用于SOCKS5）</li>
            <li>为不同服务使用不同端口范围</li>
            <li>定期检查端口使用情况</li>
            <li>及时清理不需要的进程</li>
        </ul>
        """
    
    def get_config_management_content(self):
        """获取配置管理内容"""
        return """
        <h1>配置管理</h1>
        
        <h2>配置文件</h2>
        <p>SSH隧道管理器使用JSON格式的配置文件存储所有设置：</p>
        <ul>
            <li><strong>位置</strong>：config/tunnels.json</li>
            <li><strong>格式</strong>：JSON</li>
            <li><strong>编码</strong>：UTF-8</li>
            <li><strong>备份</strong>：自动创建配置备份</li>
        </ul>
        
        <h2>配置结构</h2>
        <pre><code>{
  "tunnels": [
    {
      "name": "隧道名称",
      "ssh_host": "服务器地址",
      "ssh_port": 22,
      "ssh_username": "用户名",
      "ssh_password": "密码",
      "ssh_key_file": "密钥文件",
      "local_host": "127.0.0.1",
      "local_port": 本地端口,
      "remote_host": "远程主机",
      "remote_port": 远程端口,
      "tunnel_type": "隧道类型",
      "socks5_bind_address": "绑定地址"
    }
  ],
  "settings": {
    "auto_start": false,
    "minimize_to_tray": true,
    "check_interval": 5
  }
}</code></pre>
        
        <h2>配置导入导出</h2>
        
        <h3>导出配置</h3>
        <ul>
            <li>进入"设置"标签页</li>
            <li>点击"导出配置"按钮</li>
            <li>选择要导出的隧道</li>
            <li>选择保存位置</li>
            <li>确认导出</li>
        </ul>
        
        <h3>导入配置</h3>
        <ul>
            <li>进入"设置"标签页</li>
            <li>点击"导入配置"按钮</li>
            <li>选择配置文件</li>
            <li>预览配置内容</li>
            <li>确认导入</li>
        </ul>
        
        <h2>应用设置</h2>
        
        <h3>基本设置</h3>
        <ul>
            <li><strong>自动启动</strong>：应用启动时自动启动隧道</li>
            <li><strong>最小化到托盘</strong>：关闭窗口时最小化到系统托盘</li>
            <li><strong>检查间隔</strong>：状态检查的时间间隔</li>
        </ul>
        
        <h3>高级设置</h3>
        <ul>
            <li><strong>连接超时</strong>：SSH连接超时时间</li>
            <li><strong>重连次数</strong>：连接失败时的重连次数</li>
            <li><strong>日志级别</strong>：日志记录详细程度</li>
            <li><strong>性能优化</strong>：启用性能优化选项</li>
        </ul>
        
        <h2>配置备份</h2>
        
        <h3>自动备份</h3>
        <ul>
            <li>配置修改时自动创建备份</li>
            <li>保留最近5个版本</li>
            <li>备份文件存储在config/backup/目录</li>
        </ul>
        
        <h3>手动备份</h3>
        <ul>
            <li>使用导出功能创建备份</li>
            <li>复制配置文件到安全位置</li>
            <li>定期备份重要配置</li>
        </ul>
        
        <h2>配置恢复</h2>
        
        <h3>从备份恢复</h3>
        <ul>
            <li>关闭应用程序</li>
            <li>复制备份文件到config目录</li>
            <li>重命名为tunnels.json</li>
            <li>重新启动应用</li>
        </ul>
        
        <h3>部分恢复</h3>
        <ul>
            <li>使用导入功能选择配置文件</li>
            <li>选择要恢复的隧道</li>
            <li>确认导入操作</li>
        </ul>
        
        <h2>配置验证</h2>
        
        <h3>语法检查</h3>
        <ul>
            <li>JSON格式验证</li>
            <li>必需字段检查</li>
            <li>数据类型验证</li>
            <li>值范围检查</li>
        </ul>
        
        <h3>逻辑验证</h3>
        <ul>
            <li>端口冲突检查</li>
            <li>主机地址验证</li>
            <li>认证信息完整性</li>
            <li>配置一致性检查</li>
        </ul>
        
        <h2>故障排除</h2>
        
        <h3>配置文件损坏</h3>
        <ul>
            <li>使用备份文件恢复</li>
            <li>重新创建配置</li>
            <li>检查文件权限</li>
        </ul>
        
        <h3>配置不生效</h3>
        <ul>
            <li>检查配置格式</li>
            <li>验证字段名称</li>
            <li>确认数据类型</li>
            <li>重启应用程序</li>
        </ul>
        """
    
    def get_create_tunnel_content(self):
        """获取创建隧道内容"""
        return """
        <h1>创建隧道</h1>
        
        <h2>创建向导</h2>
        <p>按照以下步骤创建新的SSH隧道：</p>
        
        <h3>步骤1：启动创建</h3>
        <ul>
            <li>点击工具栏中的"添加隧道"按钮</li>
            <li>或使用右键菜单选择"添加隧道"</li>
            <li>打开隧道配置对话框</li>
        </ul>
        
        <h3>步骤2：基本信息</h3>
        <ul>
            <li><strong>隧道名称</strong>：输入有意义的名称，便于识别</li>
            <li><strong>SSH主机</strong>：输入目标服务器IP或域名</li>
            <li><strong>SSH端口</strong>：输入SSH服务端口（默认22）</li>
            <li><strong>用户名</strong>：输入SSH登录用户名</li>
        </ul>
        
        <h3>步骤3：认证配置</h3>
        <p>选择一种认证方式：</p>
        <ul>
            <li><strong>密码认证</strong>：输入SSH登录密码</li>
            <li><strong>密钥认证</strong>：选择SSH私钥文件</li>
            <li>注意：密码和密钥必须提供其中一种</li>
        </ul>
        
        <h3>步骤4：隧道类型</h3>
        <p>选择隧道类型：</p>
        <ul>
            <li><strong>本地端口转发</strong>：转发单个服务端口</li>
            <li><strong>SOCKS5代理</strong>：创建代理服务器</li>
        </ul>
        
        <h3>步骤5：端口配置</h3>
        <ul>
            <li><strong>本地主机</strong>：本地监听地址（默认127.0.0.1）</li>
            <li><strong>本地端口</strong>：本地监听端口号</li>
            <li><strong>远程主机</strong>：目标服务地址（仅本地转发）</li>
            <li><strong>远程端口</strong>：目标服务端口（仅本地转发）</li>
        </ul>
        
        <h3>步骤6：测试连接</h3>
        <ul>
            <li>点击"测试连接"按钮</li>
            <li>验证SSH连接是否正常</li>
            <li>查看连接性能指标</li>
            <li>确认配置正确性</li>
        </ul>
        
        <h3>步骤7：保存配置</h3>
        <ul>
            <li>点击"确定"保存隧道配置</li>
            <li>配置自动保存到配置文件</li>
            <li>隧道出现在隧道列表中</li>
        </ul>
        
        <h2>配置示例</h2>
        
        <h3>MySQL数据库隧道</h3>
        <pre><code>隧道名称: 开发数据库
SSH主机: 192.168.1.100
SSH端口: 22
用户名: root
密码: [MySQL服务器密码]
隧道类型: 本地端口转发
本地端口: 3306
远程主机: 127.0.0.1
远程端口: 3306</code></pre>
        
        <h3>Web服务隧道</h3>
        <pre><code>隧道名称: 测试环境
SSH主机: server.example.com
SSH端口: 22
用户名: deploy
密钥文件: /home/user/.ssh/id_rsa
隧道类型: 本地端口转发
本地端口: 8080
远程主机: 192.168.1.200
远程端口: 80</code></pre>
        
        <h3>SOCKS5代理隧道</h3>
        <pre><code>隧道名称: 全局代理
SSH主机: proxy.server.com
SSH端口: 22
用户名: proxy
密码: [代理服务器密码]
隧道类型: SOCKS5代理
本地端口: 1080
绑定地址: 127.0.0.1</code></pre>
        
        <h2>高级选项</h2>
        
        <h3>连接设置</h3>
        <ul>
            <li><strong>连接超时</strong>：设置连接超时时间</li>
            <li><strong>保持连接</strong>：启用TCP Keepalive</li>
            <li><strong>压缩传输</strong>：启用数据压缩</li>
        </ul>
        
        <h3>安全设置</h3>
        <ul>
            <li><strong>主机密钥验证</strong>：严格验证服务器密钥</li>
            <li><strong>加密算法</strong>：选择加密算法</li>
            <li><strong>认证方式</strong>：优先使用密钥认证</li>
        </ul>
        
        <h2>常见问题</h2>
        
        <h3>连接失败</h3>
        <ul>
            <li>检查服务器地址和端口</li>
            <li>验证用户名和密码/密钥</li>
            <li>确认网络连接正常</li>
            <li>检查防火墙设置</li>
        </ul>
        
        <h3>端口冲突</h3>
        <ul>
            <li>使用"检查端口"功能</li>
            <li>更换为其他端口</li>
            <li>终止占用进程</li>
        </ul>
        
        <h3>认证失败</h3>
        <ul>
            <li>确认密钥文件路径正确</li>
            <li>检查密钥文件权限</li>
            <li>验证密码是否正确</li>
            <li>确认SSH服务器配置</li>
        </ul>
        """
    
    def get_manage_tunnel_content(self):
        """获取管理隧道内容"""
        return """
        <h1>管理隧道</h1>
        
        <h2>隧道列表</h2>
        <p>隧道列表显示所有配置的隧道及其当前状态：</p>
        <ul>
            <li><strong>名称</strong>：隧道的唯一标识名称</li>
            <li><strong>SSH主机</strong>：SSH服务器地址</li>
            <li><strong>本地地址</strong>：本地监听地址和端口</li>
            <li><strong>远程地址</strong>：远程目标地址和端口</li>
            <li><strong>状态</strong>：当前连接状态</li>
            <li><strong>错误信息</strong>：详细的错误描述</li>
            <li><strong>操作</strong>：启动/停止按钮和使用说明</li>
        </ul>
        
        <h2>隧道状态</h2>
        
        <h3>状态类型</h3>
        <ul>
            <li><strong>已停止</strong>：隧道未运行，可以启动</li>
            <li><strong>连接中</strong>：正在建立SSH连接</li>
            <li><strong>已连接</strong>：连接成功，可以正常使用</li>
            <li><strong>错误</strong>：连接失败，查看错误信息</li>
            <li><strong>端口占用</strong>：本地端口被占用</li>
        </ul>
        
        <h3>状态监控</h3>
        <ul>
            <li>自动定期检查隧道状态</li>
            <li>实时更新状态显示</li>
            <li>状态变化时发送通知</li>
            <li>记录状态变化日志</li>
        </ul>
        
        <h2>隧道操作</h2>
        
        <h3>启动隧道</h3>
        <ul>
            <li>选择要启动的隧道</li>
            <li>点击"启动隧道"按钮</li>
            <li>或使用隧道行内的"启动"按钮</li>
            <li>等待连接建立完成</li>
        </ul>
        
        <h3>停止隧道</h3>
        <ul>
            <li>选择要停止的隧道</li>
            <li>点击"停止隧道"按钮</li>
            <li>或使用隧道行内的"停止"按钮</li>
            <li>确认停止操作</li>
        </ul>
        
        <h3>编辑隧道</h3>
        <ul>
            <li>选择要编辑的隧道</li>
            <li>点击"编辑隧道"按钮</li>
            <li>修改配置参数</li>
            <li>点击"确定"保存更改</li>
        </ul>
        
        <h3>删除隧道</h3>
        <ul>
            <li>选择要删除的隧道</li>
            <li>点击"删除隧道"按钮</li>
            <li>确认删除操作</li>
            <li>隧道配置被永久删除</li>
        </ul>
        
        <h2>批量操作</h2>
        
        <h3>启动所有隧道</h3>
        <ul>
            <li>点击"启动所有"按钮</li>
            <li>系统依次启动所有隧道</li>
            <li>显示启动进度和结果</li>
            <li>统计成功启动数量</li>
        </ul>
        
        <h3>停止所有隧道</h3>
        <ul>
            <li>点击"停止所有"按钮</li>
            <li>同时停止所有运行中的隧道</li>
            <li>等待所有连接正常关闭</li>
            <li>释放所有资源</li>
        </ul>
        
        <h2>隧道分组</h2>
        
        <h3>创建分组</h3>
        <ul>
            <li>右键点击隧道选择"添加到分组"</li>
            <li>输入分组名称</li>
            <li>隧道被添加到指定分组</li>
        </ul>
        
        <h3>分组操作</h3>
        <ul>
            <li>批量启动分组内隧道</li>
            <li>批量停止分组内隧道</li>
            <li>查看分组状态统计</li>
            <li>管理分组内隧道</li>
        </ul>
        
        <h2>使用说明</h2>
        
        <h3>查看使用说明</h3>
        <ul>
            <li>点击隧道行内的"使用说明"按钮</li>
            <li>查看详细的连接信息</li>
            <li>获取使用示例和配置指南</li>
            <li>复制连接信息到剪贴板</li>
        </ul>
        
        <h3>说明内容</h3>
        <ul>
            <li><strong>基本信息</strong>：隧道配置概览</li>
            <li><strong>连接方式</strong>：本地连接地址</li>
            <li><strong>使用示例</strong>：具体的使用命令</li>
            <li><strong>客户端配置</strong>：图形界面工具设置</li>
            <li><strong>注意事项</strong>：重要提醒</li>
            <li><strong>故障排除</strong>：常见问题解决</li>
        </ul>
        
        <h2>性能监控</h2>
        
        <h3>连接指标</h3>
        <ul>
            <li><strong>连接时间</strong>：建立连接所需时间</li>
            <li><strong>延迟</strong>：网络延迟时间</li>
            <li><strong>带宽</strong>：可用带宽大小</li>
            <li><strong>丢包率</strong>：网络丢包率</li>
        </ul>
        
        <h3>资源使用</h3>
        <ul>
            <li><strong>CPU使用率</strong>：隧道进程CPU占用</li>
            <li><strong>内存使用</strong>：隧道进程内存占用</li>
            <li><strong>网络流量</strong>：数据传输量统计</li>
            <li><strong>连接数</strong>：活跃连接数量</li>
        </ul>
        
        <h2>故障处理</h2>
        
        <h3>自动重连</h3>
        <ul>
            <li>连接断开时自动重连</li>
            <li>可配置重连次数和间隔</li>
            <li>重连失败时通知用户</li>
            <li>记录重连日志</li>
        </ul>
        
        <h3>错误处理</h3>
        <ul>
            <li>捕获并记录所有错误</li>
            <li>提供详细的错误信息</li>
            <li>给出解决建议</li>
            <li>支持错误报告</li>
        </ul>
        """
    
    def get_usage_guide_content(self):
        """获取使用指南内容"""
        return """
        <h1>使用指南</h1>
        
        <h2>快速入门</h2>
        <p>本指南将帮助您快速掌握SSH隧道管理器的使用方法。</p>
        
        <h2>基本概念</h2>
        
        <h3>什么是SSH隧道？</h3>
        <p>SSH隧道是通过SSH协议建立的加密通道，可以将本地网络流量安全地转发到远程服务器。</p>
        
        <h3>为什么使用SSH隧道？</h3>
        <ul>
            <li><strong>安全传输</strong>：所有数据通过SSH加密</li>
            <li><strong>绕过防火墙</strong>：访问受限网络资源</li>
            <li><strong>远程访问</strong>：安全访问内网服务</li>
            <li><strong>数据保护</strong>：在不安全网络中保护数据</li>
        </ul>
        
        <h2>常见使用场景</h2>
        
        <h3>1. 访问远程数据库</h3>
        <p>通过SSH隧道安全连接到远程数据库：</p>
        <ul>
            <li>本地端口：3306</li>
            <li>远程主机：127.0.0.1</li>
            <li>远程端口：3306</li>
            <li>使用MySQL客户端直接连接localhost:3306</li>
        </ul>
        
        <h3>2. 访问Web服务</h3>
        <p>访问位于内网的Web应用：</p>
        <ul>
            <li>本地端口：8080</li>
            <li>远程主机：192.168.1.100</li>
            <li>远程端口：80</li>
            <li>浏览器访问http://localhost:8080</li>
        </ul>
        
        <h3>3. 全局代理</h3>
        <p>使用SOCKS5代理实现全局网络代理：</p>
        <ul>
            <li>本地端口：1080</li>
            <li>隧道类型：SOCKS5代理</li>
            <li>系统代理设置为127.0.0.1:1080</li>
            <li>所有网络流量通过SSH隧道</li>
        </ul>
        
        <h3>4. 开发调试</h3>
        <p>连接到开发或测试环境：</p>
        <ul>
            <li>多个服务端口转发</li>
            <li>API接口调试</li>
            <li>微服务访问</li>
            <li>日志查看</li>
        </ul>
        
        <h2>操作流程</h2>
        
        <h3>首次使用流程</h3>
        <ol>
            <li>启动SSH隧道管理器</li>
            <li>点击"添加隧道"按钮</li>
            <li>填写SSH连接信息</li>
            <li>配置端口转发设置</li>
            <li>测试连接</li>
            <li>保存配置</li>
            <li>启动隧道</li>
            <li>查看使用说明</li>
        </ol>
        
        <h3>日常使用流程</h3>
        <ol>
            <li>启动应用</li>
            <li>选择需要的隧道</li>
            <li>点击启动按钮</li>
            <li>等待连接建立</li>
            <li>使用目标服务</li>
            <li>使用完毕后停止隧道</li>
        </ol>
        
        <h2>最佳实践</h2>
        
        <h3>命名规范</h3>
        <ul>
            <li>使用有意义的隧道名称</li>
            <li>包含环境信息（如：开发、测试、生产）</li>
            <li>包含服务类型（如：数据库、Web、API）</li>
            <li>示例：dev-mysql、test-web、prod-api</li>
        </ul>
        
        <h3>端口管理</h3>
        <ul>
            <li>为不同服务使用不同端口范围</li>
            <li>避免使用系统保留端口</li>
            <li>记录端口使用情况</li>
            <li>定期检查端口占用</li>
        </ul>
        
        <h3>安全管理</h3>
        <ul>
            <li>优先使用密钥认证</li>
            <li>定期更换密码</li>
            <li>限制SSH用户权限</li>
            <li>监控连接日志</li>
        </ul>
        
        <h3>性能优化</h3>
        <ul>
            <li>合理设置检查间隔</li>
            <li>及时关闭不需要的隧道</li>
            <li>使用压缩传输大文件</li>
            <li>监控资源使用情况</li>
        </ul>
        
        <h2>高级技巧</h2>
        
        <h3>多隧道管理</h3>
        <ul>
            <li>使用隧道分组管理相关隧道</li>
            <li>批量启动/停止同组隧道</li>
            <li>设置隧道启动顺序</li>
            <li>创建隧道启动配置文件</li>
        </ul>
        
        <h3>配置同步</h3>
        <ul>
            <li>导出配置文件备份</li>
            <li>在不同设备间同步配置</li>
            <li>使用版本控制管理配置</li>
            <li>定期备份重要配置</li>
        </ul>
        
        <h3>自动化使用</h3>
        <ul>
            <li>使用命令行参数启动</li>
            <li>编写脚本管理隧道</li>
            <li>集成到CI/CD流程</li>
            <li>配置自动启动</li>
        </ul>
        
        <h2>故障排除</h2>
        
        <h3>连接问题</h3>
        <ul>
            <li>检查网络连接</li>
            <li>验证SSH服务状态</li>
            <li>确认防火墙设置</li>
            <li>查看错误日志</li>
        </ul>
        
        <h3>性能问题</h3>
        <ul>
            <li>检查网络延迟</li>
            <li>优化SSH配置</li>
            <li>调整压缩设置</li>
            <li>监控资源使用</li>
        </ul>
        
        <h3>配置问题</h3>
        <ul>
            <li>验证配置文件格式</li>
            <li>检查字段完整性</li>
            <li>确认数据类型正确</li>
            <li>重新加载配置</li>
        </ul>
        """
    
    def get_troubleshooting_content(self):
        """获取故障排除内容"""
        return """
        <h1>故障排除</h1>
        
        <h2>常见问题</h2>
        <p>本节列出了使用SSH隧道管理器时可能遇到的常见问题及其解决方案。</p>
        
        <h2>连接问题</h2>
        
        <h3>问题：无法连接到SSH服务器</h3>
        <p><strong>症状</strong>：隧道状态显示"错误"，错误信息提示连接失败。</p>
        
        <p><strong>可能原因</strong>：</p>
        <ul>
            <li>服务器地址或端口错误</li>
            <li>网络连接问题</li>
            <li>SSH服务未运行</li>
            <li>防火墙阻止连接</li>
        </ul>
        
        <p><strong>解决方案</strong>：</p>
        <ol>
            <li>验证服务器地址和端口是否正确</li>
            <li>使用ping命令测试网络连通性</li>
            <li>检查SSH服务是否在目标服务器上运行</li>
            <li>确认防火墙允许SSH端口（默认22）的连接</li>
            <li>尝试使用其他SSH客户端连接测试</li>
        </ol>
        
        <h3>问题：认证失败</h3>
        <p><strong>症状</strong>：连接时提示"Authentication failed"。</p>
        
        <p><strong>可能原因</strong>：</p>
        <ul>
            <li>用户名或密码错误</li>
            <li>密钥文件不正确</li>
            <li>密钥文件权限问题</li>
            <li>SSH服务器配置问题</li>
        </ul>
        
        <p><strong>解决方案</strong>：</p>
        <ol>
            <li>确认用户名拼写正确</li>
            <li>检查密码是否正确</li>
            <li>验证密钥文件路径和格式</li>
            <li>在Linux/macOS上检查密钥文件权限（应为600）</li>
            <li>联系管理员确认SSH配置</li>
        </ol>
        
        <h2>端口问题</h2>
        
        <h3>问题：本地端口被占用</h3>
        <p><strong>症状</strong>：启动隧道时提示"Port already in use"。</p>
        
        <p><strong>可能原因</strong>：</p>
        <ul>
            <li>其他应用程序正在使用该端口</li>
            <li>之前的隧道实例未正常关闭</li>
            <li>系统服务占用端口</li>
        </ul>
        
        <p><strong>解决方案</strong>：</p>
        <ol>
            <li>使用"检查端口"功能查看占用详情</li>
            <li>选择"更换端口"自动查找可用端口</li>
            <li>选择"终止进程"结束占用端口的进程</li>
            <li>手动选择其他端口号</li>
        </ol>
        
        <h3>问题：无法访问转发的服务</h3>
        <p><strong>症状</strong>：隧道显示"已连接"，但无法访问目标服务。</p>
        
        <p><strong>可能原因</strong>：</p>
        <ul>
            <li>远程服务未运行</li>
            <li>远程地址配置错误</li>
            <li>远程防火墙阻止访问</li>
            <li>服务绑定地址问题</li>
        </ul>
        
        <p><strong>解决方案</strong>：</p>
        <ol>
            <li>确认远程服务正在运行</li>
            <li>检查远程主机地址是否正确</li>
            <li>验证远程服务监听地址</li>
            <li>检查远程防火墙设置</li>
            <li>尝试在SSH服务器上直接访问服务</li>
        </ol>
        
        <h2>性能问题</h2>
        
        <h3>问题：连接速度慢</h3>
        <p><strong>症状</strong>：隧道连接建立缓慢或数据传输速度慢。</p>
        
        <p><strong>可能原因</strong>：</p>
        <ul>
            <li>网络延迟高</li>
            <li>服务器性能不足</li>
            <li>网络带宽限制</li>
            <li>SSH配置未优化</li>
        </ul>
        
        <p><strong>解决方案</strong>：</p>
        <ol>
            <li>测试网络延迟和带宽</li>
            <li>启用SSH压缩传输</li>
            <li>优化SSH服务器配置</li>
            <li>考虑使用更近的服务器</li>
        </ol>
        
        <h3>问题：资源占用高</h3>
        <p><strong>症状</strong>：应用程序CPU或内存使用率高。</p>
        
        <p><strong>可能原因</strong>：</p>
        <ul>
            <li>同时运行多个隧道</li>
            <li>大量数据传输</li>
            <li>内存泄漏</li>
            <li>检查间隔设置过短</li>
        </ul>
        
        <p><strong>解决方案</strong>：</p>
        <ol>
            <li>关闭不需要的隧道</li>
            <li>调整状态检查间隔</li>
            <li>监控资源使用情况</li>
            <li>重启应用程序</li>
        </ol>
        
        <h2>GUI问题</h2>
        
        <h3>问题：界面显示异常</h3>
        <p><strong>症状</strong>：窗口显示不正常或控件错位。</p>
        
        <p><strong>可能原因</strong>：</p>
        <ul>
            <li>显示缩放设置问题</li>
            <li>主题兼容性问题</li>
            <li>显卡驱动问题</li>
            <li>系统DPI设置</li>
        </ul>
        
        <p><strong>解决方案</strong>：</p>
        <ol>
            <li>调整系统显示缩放</li>
            <li>尝试不同的系统主题</li>
            <li>更新显卡驱动程序</li>
            <li>使用命令行模式运行</li>
        </ol>
        
        <h3>问题：应用程序崩溃</h3>
        <p><strong>症状</strong>：应用程序意外关闭或无响应。</p>
        
        <p><strong>可能原因</strong>：</p>
        <ul>
            <li>内存不足</li>
            <li>程序内部错误</li>
            <li>依赖库版本冲突</li>
            <li>系统兼容性问题</li>
        </ul>
        
        <p><strong>解决方案</strong>：</p>
        <ol>
            <li>查看错误日志</li>
            <li>重启应用程序</li>
            <li>更新依赖库版本</li>
            <li>使用命令行模式获取详细错误信息</li>
        </ol>
        
        <h2>配置问题</h2>
        
        <h3>问题：配置文件损坏</h3>
        <p><strong>症状</strong>：启动时提示配置文件错误。</p>
        
        <p><strong>可能原因</strong>：</p>
        <ul>
            <li>文件格式错误</li>
            <li>文件权限问题</li>
            <li>磁盘空间不足</li>
            <li>程序异常退出</li>
        </ul>
        
        <p><strong>解决方案</strong>：</p>
        <ol>
            <li>使用备份文件恢复</li>
            <li>删除配置文件重新创建</li>
            <li>检查文件权限</li>
            <li>确保磁盘空间充足</li>
        </ol>
        
        <h3>问题：设置不生效</h3>
        <p><strong>症状</strong>：修改设置后没有生效。</p>
        
        <p><strong>可能原因</strong>：</p>
        <ul>
            <li>未正确保存设置</li>
            <li>缓存问题</li>
            <li>配置文件锁定</li>
            <li>权限不足</li>
        </ul>
        
        <p><strong>解决方案</strong>：</p>
        <ol>
            <li>确认点击了"保存设置"按钮</li>
            <li>重启应用程序</li>
            <li>检查配置文件权限</li>
            <li>手动编辑配置文件</li>
        </ol>
        
        <h2>获取帮助</h2>
        
        <h3>查看日志</h3>
        <ul>
            <li>进入"日志查看"标签页</li>
            <li>选择相应的日志文件</li>
            <li>查看详细的错误信息和堆栈跟踪</li>
            <li>使用日志文件定位问题</li>
        </ul>
        
        <h3>联系支持</h3>
        <ul>
            <li>收集错误信息和日志</li>
            <li>描述重现问题的步骤</li>
            <li>提供系统环境信息</li>
            <li>通过GitHub或邮件联系支持</li>
        </ul>
        
        <h3>社区资源</h3>
        <ul>
            <li>查看GitHub Issues</li>
            <li>搜索相关文档</li>
            <li>参与社区讨论</li>
            <li>分享使用经验</li>
        </ul>
        """
    
    def get_batch_operations_content(self):
        """获取批量操作内容"""
        return """
        <h1>批量操作</h1>
        
        <h2>批量操作概述</h2>
        <p>批量操作功能允许您同时管理多个隧道，提高操作效率。</p>
        
        <h2>批量启动</h2>
        
        <h3>启动所有隧道</h3>
        <ul>
            <li>点击"启动所有"按钮</li>
            <li>系统依次启动所有配置的隧道</li>
            <li>显示启动进度和结果统计</li>
            <li>失败的隧道会显示错误信息</li>
        </ul>
        
        <h3>选择性启动</h3>
        <ul>
            <li>按住Ctrl键选择多个隧道</li>
            <li>右键选择"批量启动"</li>
            <li>只启动选中的隧道</li>
        </ul>
        
        <h3>分组启动</h3>
        <ul>
            <li>创建隧道分组</li>
            <li>右键选择分组</li>
            <li>点击"启动分组内所有隧道"</li>
        </ul>
        
        <h2>批量停止</h2>
        
        <h3>停止所有隧道</h3>
        <ul>
            <li>点击"停止所有"按钮</li>
            <li>同时停止所有运行中的隧道</li>
            <li>等待所有连接正常关闭</li>
            <li>释放所有系统资源</li>
        </ul>
        
        <h3>安全停止</h3>
        <ul>
            <li>先停止数据传输</li>
            <li>关闭网络连接</li>
            <li>清理临时文件</li>
            <li>更新状态显示</li>
        </ul>
        
        <h2>批量配置</h2>
        
        <h3>批量导入</h3>
        <ul>
            <li>准备配置文件</li>
            <li>使用导入功能批量添加</li>
            <li>验证配置正确性</li>
            <li>处理导入错误</li>
        </ul>
        
        <h3>批量导出</h3>
        <ul>
            <li>选择要导出的隧道</li>
            <li>设置导出选项</li>
            <li>生成配置文件</li>
            <li>保存到指定位置</li>
        </ul>
        
        <h3>批量编辑</h3>
        <ul>
            <li>选择多个隧道</li>
            <li>右键选择"批量编辑"</li>
            <li>修改共同属性</li>
            <li>应用更改到所有选中项</li>
        </ul>
        
        <h2>批量监控</h2>
        
        <h3>状态概览</h3>
        <ul>
            <li>查看所有隧道状态</li>
            <li>统计运行中/已停止数量</li>
            <li>识别问题隧道</li>
            <li>生成状态报告</li>
        </ul>
        
        <h3>性能监控</h3>
        <ul>
            <li>监控所有隧道性能</li>
            <li>识别性能瓶颈</li>
            <li>优化资源分配</li>
            <li>调整运行参数</li>
        </ul>
        
        <h2>自动化脚本</h2>
        
        <h3>启动脚本</h3>
        <pre><code># 批量启动特定隧道
python main.py --auto-start

# 启动指定配置
python main.py --config custom.json --auto-start</code></pre>
        
        <h3>管理脚本</h3>
        <pre><code># Python脚本示例
from ssh_tunnel import TunnelManager

manager = TunnelManager()
# 批量操作
tunnels = ["tunnel1", "tunnel2", "tunnel3"]
for name in tunnels:
    manager.start_tunnel(name)</code></pre>
        
        <h2>最佳实践</h2>
        
        <h3>操作规划</h3>
        <ul>
            <li>制定操作计划</li>
            <li>考虑依赖关系</li>
            <li>设置操作顺序</li>
            <li>预留处理时间</li>
        </ul>
        
        <h3>错误处理</h3>
        <ul>
            <li>记录操作日志</li>
            <li>处理失败情况</li>
            <li>提供回滚机制</li>
            <li>发送通知提醒</li>
        </ul>
        
        <h3>性能考虑</h></h2>
        <ul>
            <li>避免同时操作过多隧道</li>
            <li>监控系统资源使用</li>
            <li>优化操作间隔</li>
            <li>合理分配负载</li>
        </ul>
        """
    
    def get_import_export_content(self):
        """获取导入导出内容"""
        return """
        <h1>配置导入导出</h1>
        
        <h2>功能概述</h2>
        <p>配置导入导出功能允许您备份、恢复和共享隧道配置。</p>
        
        <h2>导出配置</h2>
        
        <h3>导出步骤</h3>
        <ol>
            <li>进入"设置"标签页</li>
            <li>点击"导出配置"按钮</li>
            <li>选择要导出的隧道</li>
            <li>选择导出选项</li>
            <li>选择保存位置</li>
            <li>确认导出</li>
        </ol>
        
        <h3>导出选项</h3>
        <ul>
            <li><strong>全部隧道</strong>：导出所有配置的隧道</li>
            <li><strong>选中的隧道</strong>：只导出选定的隧道</li>
            <li><strong>包含密码</strong>：是否包含密码信息</li>
            <li><strong>压缩文件</strong>：创建压缩的导出文件</li>
        </ul>
        
        <h3>导出文件格式</h3>
        <pre><code>{
  "tunnels": [
    {
      "name": "隧道名称",
      "ssh_host": "服务器地址",
      "ssh_port": 22,
      "ssh_username": "用户名",
      "ssh_password": "密码",
      "ssh_key_file": "密钥文件",
      "local_host": "127.0.0.1",
      "local_port": 本地端口,
      "remote_host": "远程主机",
      "remote_port": 远程端口,
      "tunnel_type": "隧道类型",
      "socks5_bind_address": "绑定地址"
    }
  ],
  "export_time": "2025-01-01T12:00:00",
  "version": "1.0"
}</code></pre>
        
        <h2>导入配置</h2>
        
        <h3>导入步骤</h3>
        <ol>
            <li>进入"设置"标签页</li>
            <li>点击"导入配置"按钮</li>
            <li>选择配置文件</li>
            <li>预览配置内容</li>
            <li>选择导入选项</li>
            <li>确认导入</li>
        </ol>
        
        <h3>导入选项</h3>
        <ul>
            <li><strong>合并配置</strong>：与现有配置合并</li>
            <li><strong>替换配置</strong>：替换现有配置</li>
            <li><strong>跳过重复</strong>：跳过同名的隧道</li>
            <li><strong>覆盖重复</strong>：覆盖同名的隧道</li>
        </ul>
        
        <h3>冲突处理</h3>
        <ul>
            <li>检测重复的隧道名称</li>
            <li>提供解决选项</li>
            <li>显示冲突详情</li>
            <li>记录处理日志</li>
        </ul>
        
        <h2>配置管理</h2>
        
        <h3>备份策略</h3>
        <ul>
            <li>定期导出配置备份</li>
            <li>保存多个备份版本</li>
            <li>使用云存储备份</li>
            <li>设置自动备份提醒</li>
        </ul>
        
        <h3>版本控制</h3>
        <ul>
            <li>使用Git管理配置文件</li>
            <li>记录配置变更历史</li>
            <li>支持配置回滚</li>
            <li>团队协作共享</li>
        </ul>
        
        <h3>环境同步</h3>
        <ul>
            <li>在不同设备间同步配置</li>
            <li>维护环境特定配置</li>
            <li>使用配置模板</li>
            <li>自动化配置部署</li>
        </ul>
        
        <h2>安全考虑</h2>
        
        <h3>敏感信息</h3>
        <ul>
            <li>密码和密钥的安全处理</li>
            <li>加密存储敏感信息</li>
            <li>限制导出文件访问权限</li>
            <li>定期更新认证信息</li>
        </ul>
        
        <h3>文件安全</h3>
        <ul>
            <li>设置文件访问权限</li>
            <li>使用安全传输方式</li>
            <li>验证文件完整性</li>
            <li>定期清理旧文件</li>
        </ul>
        
        <h2>故障排除</h2>
        
        <h3>导入失败</h3>
        <ul>
            <li>检查文件格式是否正确</li>
            <li>验证JSON语法</li>
            <li>确认字段完整性</li>
            <li>查看错误日志</li>
        </ul>
        
        <h3>导出失败</h3>
        <ul>
            <li>检查磁盘空间</li>
            <li>验证文件权限</li>
            <li>确认目录存在</li>
            <li>重试导出操作</li>
        </ul>
        
        <h3>配置冲突</h3>
        <ul>
            <li>使用合并选项</li>
            <li>手动解决冲突</li>
            <li>备份现有配置</li>
            <li>分批导入配置</li>
        </ul>
        """
    
    def get_log_management_content(self):
        """获取日志管理内容"""
        return """
        <h1>日志管理</h1>
        
        <h2>日志系统概述</h2>
        <p>SSH隧道管理器提供完整的日志记录功能，帮助您监控和调试应用。</p>
        
        <h2>日志类型</h2>
        
        <h3>应用日志</h3>
        <ul>
            <li><strong>启动日志</strong>：应用启动信息</li>
            <li><strong>操作日志</strong>：用户操作记录</li>
            <li><strong>错误日志</strong>：错误和异常信息</li>
            <li><strong>状态日志</strong>：隧道状态变化</li>
        </ul>
        
        <h3>隧道日志</h3>
        <ul>
            <li><strong>连接日志</strong>：连接建立和断开</li>
            <li><strong>传输日志</strong>：数据传输统计</li>
            <li><strong>性能日志</strong>：性能指标记录</li>
            <li><strong>错误日志</strong>：隧道相关错误</li>
        </ul>
        
        <h3>系统日志</h3>
        <ul>
            <li><strong>资源日志</strong>：系统资源使用</li>
            <li><strong>网络日志</strong>：网络连接状态</li>
            <li><strong>安全日志</strong>：安全相关事件</li>
            <li><strong>调试日志</strong>：调试信息</li>
        </ul>
        
        <h2>日志查看</h2>
        
        <h3>日志查看器</h3>
        <ul>
            <li>进入"日志查看"标签页</li>
            <li>选择日志文件</li>
            <li>查看日志内容</li>
            <li>搜索和过滤日志</li>
        </ul>
        
        <h3>日志文件</h3>
        <ul>
            <li><strong>位置</strong>：logs/目录</li>
            <li><strong>命名</strong>：sshproxy_YYYYMMDD.log</li>
            <li><strong>轮转</strong>：按日期自动轮转</li>
            <li><strong>压缩</strong>：旧日志自动压缩</li>
        </ul>
        
        <h3>实时监控</h3>
        <ul>
            <li>实时查看最新日志</li>
            <li>自动刷新日志内容</li>
            <li>高亮重要信息</li>
            <li>跟踪特定事件</li>
        </ul>
        
        <h2>日志配置</h2>
        
        <h3>日志级别</h3>
        <ul>
            <li><strong>DEBUG</strong>：详细的调试信息</li>
            <li><strong>INFO</strong>：一般信息记录</li>
            <li><strong>WARNING</strong>：警告信息</li>
            <li><strong>ERROR</strong>：错误信息</li>
            <li><strong>CRITICAL</strong>：严重错误</li>
        </ul>
        
        <h3>日志格式</h3>
        <pre><code>[2025-01-01 12:00:00] [INFO] [TUNNEL] 隧道"test"启动成功
[2025-01-01 12:00:01] [ERROR] [SSH] 连接失败: Connection refused
[2025-01-01 12:00:02] [WARNING] [PORT] 端口8080被占用</code></pre>
        
        <h3>日志设置</h3>
        <ul>
            <li><strong>日志级别</strong>：设置记录的详细程度</li>
            <li><strong>日志文件</strong>：配置日志文件位置</li>
            <li><strong>日志轮转</strong>：设置轮转大小和时间</li>
            <li><strong>日志保留</strong>：设置日志保留天数</li>
        </ul>
        
        <h2>日志分析</h2>
        
        <h3>日志搜索</h3>
        <ul>
            <li>按关键词搜索</li>
            <li>按时间范围过滤</li>
            <li>按日志级别筛选</li>
            <li>正则表达式搜索</li>
        </ul>
        
        <h3>日志统计</h3>
        <ul>
            <li>错误统计</li>
            <li>性能分析</li>
            <li>使用情况统计</li>
            <li>趋势分析</li>
        </ul>
        
        <h3>日志报告</h3>
        <ul>
            <li>生成日报</li>
            <li>生成周报</li>
            <li>生成月报</li>
            <li>自定义报告</li>
        </ul>
        
        <h2>日志维护</h2>
        
        <h3>清理日志</h3>
        <ul>
            <li>手动清理旧日志</li>
            <li>自动清理过期日志</li>
            <li>压缩归档日志</li>
            <li>删除敏感日志</li>
        </ul>
        
        <h3>日志备份</h3>
        <ul>
            <li>定期备份日志</li>
            <li>备份到外部存储</li>
            <li>备份到云端</li>
            <li>加密备份文件</li>
        </ul>
        
        <h3>日志归档</h3>
        <ul>
            <li>按月归档日志</li>
            <li>压缩归档文件</li>
            <li>建立归档索引</li>
            <li>定期清理归档</li>
        </ul>
        
        <h2>故障排除</h2>
        
        <h3>日志缺失</h3>
        <ul>
            <li>检查日志目录权限</li>
            <li>确认磁盘空间充足</li>
            <li>验证日志配置</li>
            <li>重启日志服务</li>
        </ul>
        
        <h3>日志过大</h3>
        <ul>
            <li>调整日志级别</li>
            <li>增加日志轮转频率</li>
            <li>清理旧日志文件</li>
            <li>优化日志格式</li>
        </ul>
        
        <h3>日志损坏</h3>
        <ul>
            <li>检查文件完整性</li>
            <li>修复损坏文件</li>
            <li>从备份恢复</li>
            <li>重新创建日志</li>
        </ul>
        """
    
    def get_performance_content(self):
        """获取性能优化内容"""
        return """
        <h1>性能优化</h1>
        
        <h2>性能概述</h2>
        <p>SSH隧道管理器提供了多种性能优化选项，帮助您获得最佳的使用体验。</p>
        
        <h2>连接优化</h2>
        
        <h3>连接复用</h3>
        <ul>
            <li>复用SSH连接减少握手开销</li>
            <li>保持连接池管理</li>
            <li>自动清理空闲连接</li>
            <li>优化连接建立时间</li>
        </ul>
        
        <h3>连接参数</h3>
        <ul>
            <li>调整TCP窗口大小</li>
            <li>优化TCP_NODELAY设置</li>
            <li>配置Keepalive参数</li>
            <li>设置合适的超时时间</li>
        </ul>
        
        <h3>压缩传输</h3>
        <ul>
            <li>启用SSH压缩</li>
            <li>选择压缩算法</li>
            <li>配置压缩级别</li>
            <li>监控压缩效果</li>
        </ul>
        
        <h2>资源优化</h2>
        
        <h3>内存管理</h3>
        <ul>
            <li>及时释放不需要的资源</li>
            <li>优化内存分配策略</li>
            <li>监控内存使用情况</li>
            <li>避免内存泄漏</li>
        </ul>
        
        <h3>CPU优化</h3>
        <ul>
            <li>使用多线程处理</li>
            <li>优化算法复杂度</li>
            <li>减少不必要的计算</li>
            <li>平衡负载分配</li>
        </ul>
        
        <h3>网络优化</h3>
        <ul>
            <li>使用异步I/O</li>
            <li>优化网络缓冲区</li>
            <li>减少网络往返次数</li>
            <li>批量处理数据</li>
        </ul>
        
        <h2>监控优化</h2>
        
        <h3>状态检查</h3>
        <ul>
            <li>调整检查间隔</li>
            <li>使用异步检查</li>
            <li>批量状态更新</li>
            <li>减少检查频率</li>
        </ul>
        
        <h3>日志优化</h3>
        <ul>
            <li>异步日志写入</li>
            <li>缓冲日志输出</li>
            <li>控制日志级别</li>
            <li>压缩旧日志</li>
        </ul>
        
        <h3>界面优化</h3>
        <ul>
            <li>虚拟化长列表</li>
            <li>延迟加载内容</li>
            <li>优化重绘频率</li>
            <li>使用硬件加速</li>
        </ul>
        
        <h2>系统优化</h2>
        
        <h3>操作系统</h3>
        <ul>
            <li>调整系统参数</li>
            <li>优化网络栈配置</li>
            <li>增加文件描述符限制</li>
            <li>配置系统缓存</li>
        </ul>
        
        <h3>SSH服务器</h3>
        <ul>
            <li>优化SSH配置</li>
            <li>使用更快的加密算法</li>
            <li>调整MaxSessions参数</li>
            <li>启用TCP Fast Open</li>
        </ul>
        
        <h3>网络环境</h3>
        <ul>
            <li>选择低延迟路由</li>
            <li>使用QoS优先级</li>
            <li>优化网络设备</li>
            <li>减少网络跳数</li>
        </ul>
        
        <h2>性能测试</h2>
        
        <h3>基准测试</h3>
        <ul>
            <li>测试连接建立时间</li>
            <li>测量数据传输速度</li>
            <li>评估并发连接能力</li>
            <li>分析资源使用情况</li>
        </ul>
        
        <h3>压力测试</h3>
        <ul>
            <li>测试最大连接数</li>
            <li>验证稳定性</li>
            <li>检查性能瓶颈</li>
            <li>优化极限性能</li>
        </ul>
        
        <h3>监控指标</h3>
        <ul>
            <li>响应时间</li>
            <li>吞吐量</li>
            <li>并发数</li>
            <li>错误率</li>
        </ul>
        
        <h2>最佳实践</h2>
        
        <h3>配置优化</h3>
        <ul>
            <li>根据使用场景调整配置</li>
            <li>定期检查性能指标</li>
            <li>保持软件版本更新</li>
            <li>监控系统资源使用</li>
        </ul>
        
        <h3>使用建议</h3>
        <ul>
            <li>合理规划隧道数量</li>
            <li>避免不必要的连接</li>
            <li>及时关闭空闲隧道</li>
            <li>使用批量操作</li>
        </ul>
        
        <h3>维护策略</h3>
        <ul>
            <li>定期性能评估</li>
            <li>更新优化配置</li>
            <li>清理系统资源</li>
            <li>备份重要配置</li>
        </ul>
        """
    
    def get_config_format_content(self):
        """获取配置文件格式内容"""
        return """
        <h1>配置文件格式</h1>
        
        <h2>配置文件结构</h2>
        <p>SSH隧道管理器使用JSON格式的配置文件，位于config/tunnels.json。</p>
        
        <h2>完整配置示例</h2>
        <pre><code>{
  "tunnels": [
    {
      "name": "示例隧道",
      "ssh_host": "192.168.1.100",
      "ssh_port": 22,
      "ssh_username": "user",
      "ssh_password": "password",
      "ssh_key_file": "/path/to/key",
      "local_host": "127.0.0.1",
      "local_port": 8080,
      "remote_host": "192.168.1.200",
      "remote_port": 80,
      "tunnel_type": "local",
      "socks5_bind_address": "127.0.0.1"
    }
  ],
  "settings": {
    "auto_start": false,
    "minimize_to_tray": true,
    "check_interval": 5,
    "window_width": 1000,
    "window_height": 600
  }
}</code></pre>
        
        <h2>隧道配置字段</h2>
        
        <h3>必需字段</h3>
        <ul>
            <li><strong>name</strong>：隧道名称（字符串）</li>
            <li><strong>ssh_host</strong>：SSH主机地址（字符串）</li>
            <li><strong>ssh_port</strong>：SSH端口（整数，1-65535）</li>
            <li><strong>ssh_username</strong>：SSH用户名（字符串）</li>
            <li><strong>local_host</strong>：本地主机地址（字符串）</li>
            <li><strong>local_port</strong>：本地端口（整数，1-65535）</li>
            <li><strong>remote_host</strong>：远程主机地址（字符串）</li>
            <li><strong>remote_port</strong>：远程端口（整数，1-65535）</li>
        </ul>
        
        <h3>可选字段</h3>
        <ul>
            <li><strong>ssh_password</strong>：SSH密码（字符串）</li>
            <li><strong>ssh_key_file</strong>：SSH密钥文件路径（字符串）</li>
            <li><strong>tunnel_type</strong>：隧道类型（字符串，"local"或"socks5"）</li>
            <li><strong>socks5_bind_address</strong>：SOCKS5绑定地址（字符串）</li>
        </ul>
        
        <h3>认证字段</h3>
        <ul>
            <li>ssh_password和ssh_key_file必须提供其中一种</li>
            <li>推荐使用ssh_key_file更安全</li>
            <li>密码可以留空如果使用密钥认证</li>
        </ul>
        
        <h2>设置配置字段</h2>
        
        <h3>基本设置</h3>
        <ul>
            <li><strong>auto_start</strong>：自动启动隧道（布尔值）</li>
            <li><strong>minimize_to_tray</strong>：最小化到托盘（布尔值）</li>
            <li><strong>check_interval</strong>：状态检查间隔（整数，秒）</li>
        </ul>
        
        <h3>界面设置</h3>
        <ul>
            <li><strong>window_width</strong>：窗口宽度（整数）</li>
            <li><strong>window_height</strong>：窗口高度（整数）</li>
        </ul>
        
        <h2>数据类型</h2>
        
        <h3>字符串类型</h3>
        <ul>
            <li>名称、地址、路径等使用字符串</li>
            <li>支持UTF-8编码</li>
            <li>空字符串表示未设置</li>
        </ul>
        
        <h3>数值类型</h3>
        <ul>
            <li>端口号使用整数</li>
            <li>布尔值使用true/false</li>
            <li>时间间隔使用秒数</li>
        </ul>
        
        <h3>数组类型</h3>
        <ul>
            <li>tunnels字段是数组</li>
            <li>可以包含多个隧道配置</li>
            <li>空数组表示无隧道</li>
        </ul>
        
        <h2>配置验证</h2>
        
        <h3>格式验证</h3>
        <ul>
            <li>JSON语法正确性</li>
            <li>必需字段完整性</li>
            <li>数据类型正确性</li>
            <li>值范围有效性</li>
        </ul>
        
        <h3>逻辑验证</h3>
        <ul>
            <li>端口冲突检查</li>
            <li>主机地址格式</li>
            <li>认证信息完整性</li>
            <li>配置一致性</li>
        </ul>
        
        <h2>配置示例</h2>
        
        <h3>MySQL数据库隧道</h3>
        <pre><code>{
  "name": "MySQL数据库",
  "ssh_host": "db.server.com",
  "ssh_port": 22,
  "ssh_username": "dbuser",
  "ssh_password": "dbpass",
  "local_host": "127.0.0.1",
  "local_port": 3306,
  "remote_host": "127.0.0.1",
  "remote_port": 3306,
  "tunnel_type": "local"
}</code></pre>
        
        <h3>SOCKS5代理隧道</h3>
        <pre><code>{
  "name": "SOCKS5代理",
  "ssh_host": "proxy.server.com",
  "ssh_port": 22,
  "ssh_username": "proxy",
  "ssh_key_file": "/home/user/.ssh/id_rsa",
  "local_host": "127.0.0.1",
  "local_port": 1080,
  "tunnel_type": "socks5",
  "socks5_bind_address": "127.0.0.1"
}</code></pre>
        
        <h2>常见错误</h2>
        
        <h3>JSON语法错误</h3>
        <ul>
            <li>缺少引号</li>
            <li>多余的逗号</li>
            <li>括号不匹配</li>
            <li>特殊字符未转义</li>
        </ul>
        
        <h3>字段错误</h3>
        <ul>
            <li>字段名拼写错误</li>
            <li>数据类型不匹配</li>
            <li>必需字段缺失</li>
            <li>值超出范围</li>
        </ul>
        
        <h3>逻辑错误</h3>
        <ul>
            <li>端口冲突</li>
            <li>认证信息不完整</li>
            <li>地址格式错误</li>
            <li>配置不一致</li>
        </ul>
        """
    
    def get_cli_params_content(self):
        """获取命令行参数内容"""
        return """
        <h1>命令行参数</h1>
        
        <h2>参数概述</h2>
        <p>SSH隧道管理器支持多种命令行参数，提供灵活的启动和配置选项。</p>
        
        <h2>基本用法</h2>
        <pre><code>python main.py [选项]</code></pre>
        
        <h2>可用参数</h2>
        
        <h3>版本信息</h3>
        <pre><code>--version</code></pre>
        <p>显示应用程序版本信息并退出。</p>
        
        <h3>调试模式</h3>
        <pre><code>--debug</code></pre>
        <p>启用调试模式，显示详细的日志信息。</p>
        
        <h3>配置文件</h3>
        <pre><code>--config FILE</code></pre>
        <p>指定配置文件路径（默认：config/tunnels.json）。</p>
        
        <h3>日志级别</h3>
        <pre><code>--log-level LEVEL</code></pre>
        <p>设置日志级别（DEBUG/INFO/WARNING/ERROR）。</p>
        
        <h3>无GUI模式</h3>
        <pre><code>--no-gui</code></pre>
        <p>不启动图形界面，适用于脚本和自动化。</p>
        
        <h3>自动启动</h3>
        <pre><code>--auto-start</code></pre>
        <p>自动启动所有标记为auto_start的隧道。</p>
        
        <h2>使用示例</h2>
        
        <h3>基本启动</h3>
        <pre><code>python main.py</code></pre>
        
        <h3>调试模式启动</h3>
        <pre><code>python main.py --debug</code></pre>
        
        <h3>使用自定义配置</h3>
        <pre><code>python main.py --config /path/to/custom.json</code></pre>
        
        <h3>设置日志级别</h3>
        <pre><code>python main.py --log-level DEBUG</code></pre>
        
        <h3>无GUI自动启动</h3>
        <pre><code>python main.py --no-gui --auto-start</code></pre>
        
        <h3>显示版本信息</h3>
        <pre><code>python main.py --version</code></pre>
        
        <h2>参数组合</h2>
        
        <h3>调试和自定义配置</h3>
        <pre><code>python main.py --debug --config custom.json</code></pre>
        
        <h3>无GUI和日志级别</h3>
        <pre><code>python main.py --no-gui --log-level INFO</code></pre>
        
        <h3>完整参数示例</h3>
        <pre><code>python main.py --debug --config prod.json --log-level WARNING --auto-start</code></pre>
        
        <h2>环境变量</h2>
        
        <h3>配置目录</h3>
        <pre><code>export SSHPROXY_CONFIG_DIR=/path/to/config</code></pre>
        
        <h3>日志目录</h3>
        <pre><code>export SSHPROXY_LOG_DIR=/path/to/logs</code></pre>
        
        <h3>显示设置</h3>
        <pre><code>export DISPLAY=:0</code></pre>
        
        <h2>脚本集成</h2>
        
        <h3>Bash脚本</h3>
        <pre><code>#!/bin/bash
# 启动SSH隧道管理器
cd /path/to/sshproxy
python main.py --auto-start --no-gui</code></pre>
        
        <h3>Systemd服务</h3>
        <pre><code>[Unit]
Description=SSH Tunnel Manager
After=network.target

[Service]
Type=simple
User=user
WorkingDirectory=/path/to/sshproxy
ExecStart=/usr/bin/python3 main.py --no-gui --auto-start
Restart=always

[Install]
WantedBy=multi-user.target</code></pre>
        
        <h3>Docker容器</h3>
        <pre><code>FROM python:3.9
WORKDIR /app
COPY . .
RUN pip install -r requirements.txt
CMD ["python", "main.py", "--no-gui", "--auto-start"]</code></pre>
        
        <h2>故障排除</h2>
        
        <h3>参数无效</h3>
        <ul>
            <li>检查参数拼写</li>
            <li>确认参数格式正确</li>
            <li>使用--help查看帮助</li>
            <li>参考示例用法</li>
        </ul>
        
        <h3>配置文件找不到</h3>
        <ul>
            <li>确认文件路径正确</li>
            <li>检查文件权限</li>
            <li>使用绝对路径</li>
            <li>确认文件存在</li>
        </ul>
        
        <h3>GUI启动失败</h3>
        <ul>
            <li>使用--no-gui参数</li>
            <li>检查显示环境</li>
            <li>安装GUI依赖</li>
            <li>查看错误日志</li>
        </ul>
        """
    
    def get_api_content(self):
        """获取API文档内容"""
        return """
        <h1>API文档</h1>
        
        <h2>API概述</h2>
        <p>SSH隧道管理器提供了编程接口，允许您通过Python代码控制隧道。</p>
        
        <h2>核心类</h2>
        
        <h3>TunnelConfig</h3>
        <p>隧道配置类，用于存储隧道配置信息。</p>
        
        <h4>构造函数</h4>
        <pre><code>TunnelConfig(name, ssh_host, ssh_port=22, ssh_username="", 
             ssh_password="", ssh_key_file="", local_host="127.0.0.1", 
             local_port=0, remote_host="127.0.0.1", remote_port=0,
             tunnel_type="local", socks5_bind_address="127.0.0.1")</code></pre>
        
        <h4>属性</h4>
        <ul>
            <li><strong>name</strong>：隧道名称</li>
            <li><strong>ssh_host</strong>：SSH主机地址</li>
            <li><strong>ssh_port</strong>：SSH端口</li>
            <li><strong>ssh_username</strong>：SSH用户名</li>
            <li><strong>ssh_password</strong>：SSH密码</li>
            <li><strong>ssh_key_file</strong>：SSH密钥文件</li>
            <li><strong>local_host</strong>：本地主机地址</li>
            <li><strong>local_port</strong>：本地端口</li>
            <li><strong>remote_host</strong>：远程主机地址</li>
            <li><strong>remote_port</strong>：远程端口</li>
            <li><strong>tunnel_type</strong>：隧道类型</li>
            <li><strong>socks5_bind_address</strong>：SOCKS5绑定地址</li>
        </ul>
        
        <h3>TunnelManager</h3>
        <p>隧道管理器类，用于管理多个隧道。</p>
        
        <h4>构造函数</h4>
        <pre><code>TunnelManager()</code></pre>
        
        <h4>方法</h4>
        <ul>
            <li><strong>add_tunnel(config)</strong>：添加隧道</li>
            <li><strong>remove_tunnel(name)</strong>：移除隧道</li>
            <li><strong>start_tunnel(name)</strong>：启动隧道</li>
            <li><strong>stop_tunnel(name)</strong>：停止隧道</li>
            <li><strong>start_all()</strong>：启动所有隧道</li>
            <li><strong>stop_all()</strong>：停止所有隧道</li>
            <li><strong>get_tunnel(name)</strong>：获取隧道对象</li>
            <li><strong>get_all_status()</strong>：获取所有隧道状态</li>
        </ul>
        
        <h3>ConfigManager</h3>
        <p>配置管理器类，用于管理配置文件。</p>
        
        <h4>构造函数</h4>
        <pre><code>ConfigManager(config_file="config/tunnels.json")</code></pre>
        
        <h4>方法</h4>
        <ul>
            <li><strong>load_config()</strong>：加载配置文件</li>
            <li><strong>save_config(config)</strong>：保存配置文件</li>
            <li><strong>load_tunnels()</strong>：加载隧道配置</li>
            <li><strong>save_tunnels(tunnels)</strong>：保存隧道配置</li>
            <li><strong>add_tunnel(config)</strong>：添加隧道配置</li>
            <li><strong>update_tunnel(name, config)</strong>：更新隧道配置</li>
            <li><strong>remove_tunnel(name)</strong>：删除隧道配置</li>
        </ul>
        
        <h2>使用示例</h2>
        
        <h3>创建和管理隧道</h3>
        <pre><code>from ssh_tunnel import TunnelConfig, TunnelManager

# 创建隧道配置
config = TunnelConfig(
    name="测试隧道",
    ssh_host="192.168.1.100",
    ssh_port=22,
    ssh_username="user",
    ssh_password="password",
    local_host="127.0.0.1",
    local_port=8080,
    remote_host="127.0.0.1",
    remote_port=80
)

# 创建管理器
manager = TunnelManager()

# 添加隧道
manager.add_tunnel(config)

# 启动隧道
if manager.start_tunnel("测试隧道"):
    print("隧道启动成功")

# 获取状态
status = manager.get_all_status()
print(status)

# 停止隧道
manager.stop_tunnel("测试隧道")</code></pre>
        
        <h3>配置管理</h3>
        <pre><code>from config_manager import ConfigManager

# 创建配置管理器
config_manager = ConfigManager()

# 加载隧道
tunnels = config_manager.load_tunnels()

# 添加新隧道
new_tunnel = TunnelConfig(
    name="新隧道",
    ssh_host="server.com",
    ssh_port=22,
    ssh_username="admin",
    ssh_password="admin123",
    local_host="127.0.0.1",
    local_port=9000,
    remote_host="127.0.0.1",
    remote_port=22
)

config_manager.add_tunnel(new_tunnel)

# 保存配置
config_manager.save_tunnels(tunnels)</code></pre>
        
        <h3>状态监控</h3>
        <pre><code>def status_callback(tunnel_name, status, error_msg=""):
    print(f"隧道 {tunnel_name} 状态变更: {status}")
    if error_msg:
        print(f"错误信息: {error_msg}")

# 创建管理器并注册回调
manager = TunnelManager()
manager.add_status_callback(status_callback)

# 启动隧道
manager.start_tunnel("测试隧道")</code></pre>
        
        <h2>错误处理</h2>
        
        <h3>异常类型</h3>
        <ul>
            <li><strong>ValueError</strong>：配置参数错误</li>
            <li><strong>ConnectionError</strong>：连接失败</li>
            <li><strong>TimeoutError</strong>：连接超时</li>
            <li><strong>AuthenticationError</strong>：认证失败</li>
        </ul>
        
        <h3>错误处理示例</h3>
        <pre><code>try:
    manager = TunnelManager()
    manager.add_tunnel(config)
    success = manager.start_tunnel("测试隧道")
except ValueError as e:
    print(f"配置错误: {e}")
except ConnectionError as e:
    print(f"连接失败: {e}")
except Exception as e:
    print(f"未知错误: {e}")</code></pre>
        
        <h2>最佳实践</h2>
        
        <h3>资源管理</h3>
        <ul>
            <li>及时停止不需要的隧道</li>
            <li>使用上下文管理器</li>
            <li>正确处理异常</li>
            <li>避免资源泄漏</li>
        </ul>
        
        <h3>线程安全</h3>
        <ul>
            <li>使用锁保护共享资源</li>
            <li>避免在回调中执行耗时操作</li>
            <li>使用线程安全的数据结构</li>
            <li>考虑异步操作</li>
        </ul>
        
        <h3>性能优化</h3>
        <ul>
            <li>复用连接对象</li>
            <li>批量处理操作</li>
            <li>使用连接池</li>
            <li>优化数据传输</li>
        </ul>
        """
    
    def get_faq_content(self):
        """获取常见问题内容"""
        return """
        <h1>常见问题</h1>
        
        <h2>安装和启动</h2>
        
        <h3>Q: 如何安装SSH隧道管理器？</h3>
        <p>A: 请参考安装说明，基本步骤是：</p>
        <ol>
            <li>下载项目源码</li>
            <li>创建Python虚拟环境</li>
            <li>安装依赖包</li>
            <li>运行应用程序</li>
        </ol>
        
        <h3>Q: 支持哪些操作系统？</h3>
        <p>A: 支持Windows、macOS和Linux操作系统。</p>
        
        <h3>Q: 启动时提示缺少依赖怎么办？</h3>
        <p>A: 运行 <code>pip install -r requirements.txt</code> 安装所有依赖。</p>
        
        <h2>连接问题</h2>
        
        <h3>Q: 无法连接到SSH服务器？</h3>
        <p>A: 请检查以下项目：</p>
        <ul>
            <li>服务器地址和端口是否正确</li>
            <li>网络连接是否正常</li>
            <li>SSH服务是否在运行</li>
            <li>防火墙设置是否正确</li>
        </ul>
        
        <h3>Q: 认证失败怎么办？</h3>
        <p>A: 请确认：</p>
        <ul>
            <li>用户名拼写正确</li>
            <li>密码或密钥文件正确</li>
            <li>密钥文件权限设置正确（Linux/macOS）</li>
            <li>SSH服务器配置允许您的认证方式</li>
        </ul>
        
        <h3>Q: 连接经常断开？</h3>
        <p>A: 可能的解决方案：</p>
        <ul>
            <li>检查网络稳定性</li>
            <li>调整SSH服务器的ClientAliveInterval设置</li>
            <li>启用TCP Keepalive</li>
            <li>考虑使用更稳定的服务器</li>
        </ul>
        
        <h2>端口问题</h2>
        
        <h3>Q: 端口被占用怎么办？</h3>
        <p>A: 应用会自动检测端口占用并提供解决方案：</p>
        <ul>
            <li>更换为其他可用端口</li>
            <li>终止占用端口的进程</li>
            <li>等待端口释放后重试</li>
        </ul>
        
        <h3>Q: 如何选择合适的端口？</h3>
        <p>A: 建议：</p>
        <ul>
            <li>避免使用1-1024的系统保留端口</li>
            <li>使用8000-65535范围的端口</li>
            <li>为不同服务使用不同端口</li>
            <li>记录端口使用情况避免冲突</li>
        </ul>
        
        <h2>SOCKS5代理</h2>
        
        <h3>Q: SOCKS5代理无法使用？</h3>
        <p>A: 请检查：</p>
        <ul>
            <li>代理隧道是否已启动</li>
            <li>代理地址和端口配置正确</li>
            <li>应用程序是否支持SOCKS5代理</li>
            <li>防火墙是否允许代理连接</li>
        </ul>
        
        <h3>Q: 如何设置浏览器使用SOCKS5代理？</h3>
        <p>A: 不同浏览器的设置方法：</p>
        <ul>
            <li><strong>Chrome</strong>：启动参数 <code>--proxy-server=socks5://127.0.0.1:1080</code></li>
            <li><strong>Firefox</strong>：设置 → 网络设置 → 手动代理配置 → SOCKS5</li>
            <li><strong>Edge</strong>：设置 → 网络和Internet → 代理</li>
        </ul>
        
        <h2>性能问题</h2>
        
        <h3>Q: 传输速度慢怎么办？</h3>
        <p>A: 优化建议：</p>
        <ul>
            <li>启用SSH压缩传输</li>
            <li>选择延迟更低的服务器</li>
            <li>优化网络配置</li>
            <li>减少并发连接数</li>
        </ul>
        
        <h3>Q: 应用占用资源过多？</h3>
        <p>A: 解决方案：</p>
            <li>关闭不需要的隧道</li>
            <li>调整状态检查间隔</li>
            <li>减少日志详细程度</li>
            <li>重启应用程序</li>
        </ul>
        
        <h2>配置问题</h2>
        
        <h3>Q: 配置文件损坏怎么办？</h3>
        <p>A: 恢复方法：</p>
        <ul>
            <li>使用备份文件恢复</li>
            <li>删除配置文件重新创建</li>
            <li>从导出文件导入配置</li>
            <li>重置为默认配置</li>
        </ul>
        
        <h3>Q: 如何在不同设备间同步配置？</h3>
        <p>A: 同步方法：</p>
        <ul>
            <li>导出配置文件</li>
            <li>使用云存储同步</li>
            <li>使用版本控制管理</li>
            <li>手动复制配置文件</li>
        </ul>
        
        <h2>GUI问题</h2>
        
        <h3>Q: 界面显示异常？</h3>
        <p>A: 可能的解决方案：</p>
        <ul>
            <li>调整系统显示缩放</li>
            <li>更新显卡驱动程序</li>
            <li>尝试不同的系统主题</li>
            <li>使用命令行模式</li>
        </ul>
        
        <h3>Q: 应用程序崩溃？</h3>
        <p>A>排查步骤：</p>
        <ul>
            <li>查看错误日志</li>
            <li>检查内存使用情况</li>
            <li>更新依赖库版本</li>
            <li>使用调试模式启动</li>
        </ul>
        
        <h2>其他问题</h2>
        
        <h3>Q: 如何获取技术支持？</h3>
        <p>A: 获取帮助的方式：</p>
        <ul>
            <li>查看GitHub Issues</li>
            <li>发送邮件到支持邮箱</li>
            <li>参与社区讨论</li>
            <li>查阅文档和FAQ</li>
        </ul>
        
        <h3>Q: 如何贡献代码？</h3>
        <p>A: 贡献流程：</p>
        <ul>
            <li>Fork项目仓库</li>
            <li>创建功能分支</li>
            <li>提交代码更改</li>
            <li>发起Pull Request</li>
        </ul>
        
        <h3>Q: 如何报告Bug？</h3>
        <p>A: 报告Bug时请提供：</p>
        <ul>
            <li>详细的错误描述</li>
            <li>重现步骤</li>
            <li>系统环境信息</li>
            <li>相关日志文件</li>
        </ul>
        """
    
    def get_version_info_content(self):
        """获取版本信息内容"""
        return """
        <h1>版本信息</h1>
        
        <h2>当前版本</h2>
        <p><strong>版本号</strong>：1.0.0</p>
        <p><strong>发布日期</strong>：2025年1月15日</p>
        <p><strong>Python版本</strong>：3.6+</p>
        <p><strong>Qt版本</strong>：PyQt5 5.15+</p>
        
        <h2>版本历史</h2>
        
        <h3>v1.0.0 (2025-01-15)</h3>
        <ul>
            <li>初始版本发布</li>
            <li>基本SSH隧道管理功能</li>
            <li>图形化用户界面</li>
            <li>配置导入导出功能</li>
            <li>端口占用检测和解决</li>
            <li>网络性能测试功能</li>
            <li>系统托盘集成</li>
            <li>跨平台启动脚本</li>
            <li>SOCKS5代理功能</li>
            <li>详细的使用说明</li>
            <li>完整的帮助文档</li>
        </ul>
        
        <h2>功能特性</h2>
        
        <h3>核心功能</h3>
        <ul>
            <li>✅ 图形化管理界面</li>
            <li>✅ 多隧道同时管理</li>
            <li>✅ 实时状态监控</li>
            <li>✅ 端口占用检测</li>
            <li>✅ 配置导入导出</li>
            <li>✅ 日志系统</li>
        </ul>
        
        <h3>高级功能</h3>
        <ul>
            <li>✅ SOCKS5代理服务器</li>
            <li>✅ 网络性能测试</li>
            <li>✅ 隧道分组管理</li>
            <li>✅ 自动重连机制</li>
            <li>✅ 批量操作</li>
            <li>✅ 命令行支持</li>
        </ul>
        
        <h3>用户体验</h3>
        <ul>
            <li>✅ 详细的使用说明</li>
            <li>✅ 智能错误处理</li>
            <li>✅ 一键解决方案</li>
            <li>✅ 状态通知</li>
            <li>✅ 系统托盘集成</li>
        </ul>
        
        <h2>技术规格</h2>
        
        <h3>系统要求</h3>
        <ul>
            <li><strong>操作系统</strong>：Windows 10+, macOS 10.14+, Linux (Ubuntu 18.04+)</li>
            <li><strong>Python</strong>：3.6 或更高版本</li>
            <li><strong>内存</strong>：最少 512MB RAM</li>
            <li><strong>磁盘空间</strong>：最少 100MB 可用空间</li>
            <li><strong>网络</strong>：互联网连接（用于依赖安装）</li>
        </ul>
        
        <h3>依赖库</h3>
        <ul>
            <li><strong>PyQt5</strong>：GUI框架</li>
            <li><strong>paramiko</strong>：SSH客户端库</li>
            <li><strong>psutil</strong>：系统进程管理</li>
            <li><strong>cryptography</strong>：加密库</li>
        </ul>
        
        <h3>支持的协议</h3>
        <ul>
            <li><strong>SSH</strong>：Secure Shell 2.0</li>
            <li><strong>SOCKS5</strong>：Socket Protocol version 5</li>
            <li><strong>TCP</strong>：Transmission Control Protocol</li>
        </ul>
        
        <h2>兼容性</h2>
        
        <h3>平台兼容性</h3>
        <ul>
            <li><strong>Windows</strong>：完全支持</li>
            <li><strong>macOS</strong>：完全支持</li>
            <li><strong>Linux</strong>：完全支持</li>
            <li><strong>其他Unix</strong>：基本支持</li>
        </ul>
        
        <h3>Python版本</h3>
        <ul>
            <li><strong>Python 3.6</strong>：支持</li>
            <li><strong>Python 3.7</strong>：支持</li>
            <li><strong>Python 3.8</strong>：支持</li>
            <li><strong>Python 3.9</strong>：支持</li>
            <li><strong>Python 3.10+</strong>：支持</li>
        </ul>
        
        <h2>已知限制</h2>
        
        <h3>功能限制</h3>
        <ul>
            <li>不支持UDP协议转发</li>
            <li>单个隧道只能转发一个服务端口（本地端口转发模式）</li>
            <li>不支持IPv6地址（当前版本）</li>
            <li>不支持SSH密钥密码保护</li>
        </ul>
        
        <h3>性能限制</h3>
        <ul>
            <li>最大并发连接数受系统限制</li>
            <li>大量隧道可能影响性能</li>
            <li>长连接可能占用较多内存</li>
        </ul>
        
        <h2>未来计划</h2>
        
        <h3>短期计划</h3>
        <ul>
            <li>IPv6支持</li>
            <li>SSH密钥密码支持</li>
            <li>更多网络协议支持</li>
            <li>性能优化</li>
        </ul>
        
        <h3>长期计划</h3>
        <ul>
            <li>Web界面版本</li>
            <li>集群部署支持</li>
            <li>高级监控功能</li>
            <li>插件系统</li>
        </ul>
        
        <h2>更新说明</h2>
        
        <h3>如何更新</h3>
        <ol>
            <li>备份当前配置</li>
            <li>下载最新版本</li>
            <li>停止所有隧道</li>
            <li>替换应用程序文件</li>
            <li>恢复配置文件</li>
            <li>启动新版本</li>
        </ol>
        
        <h3>自动更新</h3>
        <p>当前版本不支持自动更新，需要手动下载和安装。</p>
        """
    
    def get_license_content(self):
        """获取许可证内容"""
        return """
        <h1>许可证</h1>
        
        <h2>MIT许可证</h2>
        <p>SSH隧道管理器采用MIT许可证发布。</p>
        
        <h2>许可证全文</h2>
        <pre><code>MIT License

Copyright (c) 2025 SSH隧道管理器

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.</code></pre>
        
        <h2>许可证要点</h2>
        
        <h3>权限</h3>
        <ul>
            <li>✅ 商业使用</li>
            <li>✅ 修改</li>
            <li>✅ 分发</li>
            <li>✅ 私人使用</li>
            <li>✅ 子许可</li>
        </ul>
        
        <h3>条件</h3>
        <ul>
            <li>📄 必须包含版权声明</li>
            <li>📄 必须包含许可证声明</li>
        </ul>
        
        <h3>限制</h3>
        <ul>
            <li>❌ 不提供责任担保</li>
            <li>❌ 不承担任何责任</li>
        </ul>
        
        <h2>第三方库</h2>
        <p>SSH隧道管理器使用了以下第三方库，它们各自的许可证适用：</p>
        
        <h3>PyQt5</h3>
        <ul>
            <li><strong>许可证</strong>：GPL v3</li>
            <li><strong>用途</strong>：GUI框架</li>
            <li><strong>限制</strong>：商业使用需要商业许可证</li>
        </ul>
        
        <h3>paramiko</h3>
        <ul>
            <li><strong>许可证</strong>：LGPL v2.1+</li>
            <li><strong>用途</strong>：SSH客户端库</li>
            <li><strong>限制</strong>：无商业限制</li>
        </ul>
        
        <h3>psutil</h3>
        <ul>
            <li><strong>许可证</strong>：BSD</li>
            <li><strong>用途</strong>：系统进程管理</li>
            <li><strong>限制</strong>：无商业限制</li>
        </ul>
        
        <h3>cryptography</h3>
        <ul>
            <li><strong>许可证</strong>：BSD</li>
            <li><strong>用途</strong>：加密库</li>
            <li><strong>限制</strong>：无商业限制</li>
        </ul>
        
        <h2>使用说明</h2>
        
        <h3>个人使用</h3>
        <p>您可以自由地：</p>
        <ul>
            <li>使用软件进行个人项目</li>
            <li>修改软件以适应需求</li>
            <li>分享修改后的版本</li>
            <li>将软件用于商业目的</li>
        </ul>
        
        <h3>商业使用</h3>
        <p>商业使用时请注意：</p>
        <ul>
            <li>保留版权和许可证声明</li>
            <li>遵守第三方库的许可证要求</li>
            <li>PyQt5可能需要商业许可证</li>
            <li>建议咨询法律顾问</li>
        </ul>
        
        <h3>分发</h3>
        <p>分发软件时需要：</p>
        <ul>
            <li>包含原始许可证文本</li>
            <li>保留版权声明</li>
            <li>提供第三方库信息</li>
            <li>说明修改内容</li>
        </ul>
        
        <h2>免责声明</h2>
        <p>本软件按"原样"提供，不提供任何明示或暗示的担保。</p>
        
        <h3>无担保</h3>
        <ul>
            <li>不保证软件适用于特定用途</li>
            <li>不保证软件无错误</li>
            <li>不保证软件持续维护</li>
        </ul>
        
        <h3>责任限制</h3>
        <ul>
            <li>作者不承担任何直接或间接责任</li>
            <li>用户自行承担使用风险</li>
            <li>损失不超过软件购买价格</li>
        </ul>
        
        <h2>联系方式</h3>
        
        <h3>许可证问题</h3>
        <ul>
            <li><strong>项目主页</strong>：https://github.com/napoler/sshproxy</li>
            <li><strong>Issues</strong>：https://github.com/napoler/sshproxy/issues</li>
            <li><strong>邮箱</strong>：your-email@example.com</li>
        </ul>
        
        <h3>法律咨询</h3>
        <p>如有许可证相关的法律问题，建议咨询专业的法律顾问。</p>
        """
    
    def get_support_content(self):
        """获取技术支持内容"""
        return """
        <h1>技术支持</h1>
        
        <h2>获取帮助</h2>
        <p>我们提供多种方式帮助您解决使用SSH隧道管理器时遇到的问题。</p>
        
        <h2>自助资源</h2>
        
        <h3>文档</h3>
        <ul>
            <li><strong>用户手册</strong>：详细的使用说明</li>
            <li><strong>快速开始</strong>：新用户入门指南</li>
            <li><strong>API文档</strong>：开发者参考</li>
            <li><strong>故障排除</strong>：常见问题解决</li>
        </ul>
        
        <h3>示例和模板</h3>
        <ul>
            <li><strong>配置示例</strong>：常见配置模板</li>
            <li><strong>脚本示例</strong>：自动化脚本</li>
            <li><strong>最佳实践</strong>：使用建议</li>
            <li><strong>案例研究</strong>：实际应用案例</li>
        </ul>
        
        <h2>社区支持</h2>
        
        <h3>GitHub Issues</h3>
        <ul>
            <li><strong>报告Bug</strong>：https://github.com/napoler/sshproxy/issues</li>
            <li><strong>功能请求</strong>：提交新功能建议</li>
            <li><strong>问题讨论</strong>：技术问题讨论</li>
            <li><strong>经验分享</strong>：使用经验交流</li>
        </ul>
        
        <h3>社区论坛</h3>
        <ul>
            <li><strong>讨论区</strong>：用户讨论和交流</li>
            <li><strong>问答区</strong>：问题解答</li>
            <li><strong>分享区</strong>：配置和技巧分享</li>
            <li><strong>反馈区</strong>：产品改进建议</li>
        </ul>
        
        <h2>直接支持</h2>
        
        <h3>邮件支持</h3>
        <ul>
            <li><strong>邮箱</strong>：support@sshproxy.com</li>
            <li><strong>响应时间</strong>：1-2个工作日</li>
            <li><strong>支持语言</strong>：中文、英文</li>
            <li><strong>支持范围</strong>：技术问题、使用指导</li>
        </ul>
        
        <h3>在线支持</h3>
        <ul>
            <li><strong>在线客服</strong>：工作时间实时支持</li>
            <li><strong>QQ群</strong>：技术交流群</li>
            <li><strong>微信群</strong>：用户交流群</li>
            <li><strong>Discord</strong>：开发者社区</li>
        </ul>
        
        <h2>支持范围</h2>
        
        <h3>技术支持</h3>
        <ul>
            <li>✅ 安装和配置问题</li>
            <li>✅ 使用方法指导</li>
            <li>✅ 故障排除帮助</li>
            <li>✅ 性能优化建议</li>
        </ul>
        
        <h3>商业支持</h3>
        <li>✅ 企业部署支持</li>
            <li>✅ 定制开发服务</li>
            <li>✅ 技术咨询服务</li>
            <li>✅ 培训服务</li>
        </ul>
        
        <h3>不包含的支持</h3>
        <ul>
            <li>❌ 系统级故障排除</li>
            <li>❌ 第三方软件问题</li>
            <li>❌ 硬件故障诊断</li>
            <li>❌ 网络基础设施问题</li>
        </ul>
        
        <h2>支持流程</h2>
        
        <h3>问题提交流程</h3>
        <ol>
            <li>检查文档和FAQ</li>
            <li>收集相关信息</li>
            <li>选择合适的支持渠道</li>
            <li>详细描述问题</li>
            <li>等待响应和解决</li>
        </ol>
        
        <h3>信息收集</h3>
        <p>为了更好地帮助您，请提供以下信息：</p>
        <ul>
            <li>操作系统和版本</li>
            <li>软件版本号</li>
            <li>详细的错误信息</li>
            <li>重现问题的步骤</li>
            <li>相关的配置文件</li>
            <li>日志文件内容</li>
        </ul>
        
        <h3>响应时间</h3>
        <ul>
            <li><strong>一般问题</strong>：1-2个工作日</li>
            <li><strong>紧急问题</strong>：24小时内</li>
            <li><strong>商业支持</strong>：4小时内</li>
            <li><strong>复杂问题</strong>：3-5个工作日</li>
        </ul>
        
        <h2>反馈和建议</h2>
        
        <h3>产品反馈</h3>
        <ul>
            <li>功能建议和改进意见</li>
            <li>用户体验反馈</li>
            <li>界面设计建议</li>
            <li>性能优化建议</li>
        </ul>
        
        <h3>贡献方式</h3>
        <ul>
            <li>代码贡献</li>
            <li>文档改进</li>
            <li>翻译工作</li>
            <li>测试反馈</li>
        </ul>
        
        <h2>资源链接</h2>
        
        <h3>官方网站</h3>
        <ul>
            <li><strong>主页</strong>：https://sshproxy.com</li>
            <li><strong>文档</strong>：https://docs.sshproxy.com</li>
            <li><strong>下载</strong>：https://github.com/napoler/sshproxy/releases</li>
        </ul>
        
        <h3>社区资源</h3>
        <ul>
            <li><strong>GitHub</strong>：https://github.com/napoler/sshproxy</li>
            <li><strong>Wiki</strong>：https://github.com/napoler/sshproxy/wiki</li>
            <li><strong>Discord</strong>：https://discord.gg/sshproxy</li>
        </ul>
        
        <h3>相关资源</h3>
        <ul>
            <li><strong>PyQt5文档</strong>：https://doc.qt.io/qtforpython/</li>
            <li><strong>Paramiko文档</strong>：https://www.paramiko.org/</li>
            <li><strong>Python文档</strong>：https://docs.python.org/</li>
        </ul>
        
        <h2>联系我们</h2>
        
        <h3>联系方式</h3>
        <ul>
            <li><strong>邮箱</strong>：contact@sshproxy.com</li>
            <li><strong>电话</strong>：+86-xxx-xxxx-xxxx</li>
            <li><strong>微信</strong>：SSHProxy_Support</li>
            <li><strong>QQ</strong>：123456789</li>
        </ul>
        
        <h3>工作时间</h3>
        <ul>
            <li><strong>周一至周五</strong>：9:00-18:00</li>
            <li><strong>周六</strong>：10:00-16:00</li>
            <li><strong>周日</strong>：休息</li>
            <li><strong>节假日</strong>：提前通知</li>
        </ul>
        
        <p>感谢您使用SSH隧道管理器！</p>
        """
    
    def get_default_content(self):
        """获取默认内容"""
        return """
        <h1>内容加载中...</h1>
        <p>请稍候，内容正在加载中。</p>
        <p>如果长时间未加载，请尝试重新选择目录项。</p>
        """
    
    def show_home(self):
        """显示首页"""
        # 清除导航历史
        self.navigation_history = ["SSH隧道管理器帮助"]
        self.current_index = 0
        self.show_content("SSH隧道管理器帮助")
        self.tree_widget.setCurrentItem(self.tree_widget.topLevelItem(0))
        self.update_navigation_buttons()
    
    def go_back(self):
        """后退"""
        if self.current_index > 0:
            self.current_index -= 1
            title = self.navigation_history[self.current_index]
            self.show_content(title)
            self.update_navigation_buttons()
    
    def go_forward(self):
        """前进"""
        if self.current_index < len(self.navigation_history) - 1:
            self.current_index += 1
            title = self.navigation_history[self.current_index]
            self.show_content(title)
            self.update_navigation_buttons()
    
    def update_navigation_buttons(self):
        """更新导航按钮状态"""
        self.back_btn.setEnabled(self.current_index > 0)
        self.forward_btn.setEnabled(self.current_index < len(self.navigation_history) - 1)