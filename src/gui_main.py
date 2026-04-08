import sys
import os
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout,
                            QHBoxLayout, QTableWidget, QTableWidgetItem, QPushButton,
                            QHeaderView, QDialog, QFormLayout, QLineEdit, QSpinBox,
                            QDoubleSpinBox, QComboBox, QTabWidget, QTextEdit, QLabel, QCheckBox,
                            QFileDialog, QMessageBox, QMenuBar, QMenu, QAction,
                            QStatusBar, QGroupBox, QGridLayout, QSplitter,
                            QListWidget, QAbstractItemView)
from PyQt5.QtCore import Qt, QTimer, QThread, pyqtSignal
from PyQt5.QtGui import QIcon, QFont, QColor

from .ssh_tunnel import TunnelManager, TunnelConfig, TunnelStatus, PortChecker, PortInfo, SSHTunnel, NetworkTester, PasswordDecryptionError
from .config_manager import ConfigManager, DefaultConfigGenerator
from .config_import_export import ConfigImportDialog, ConfigExportDialog
from .logger import logger


class TunnelEditDialog(QDialog):
    """隧道编辑对话框"""
    def __init__(self, parent=None, tunnel_config: TunnelConfig = None):
        super().__init__(parent)
        self.tunnel_config = tunnel_config
        self.is_editing = tunnel_config is not None
        self.init_ui()
        
    def init_ui(self):
        self.setWindowTitle("编辑隧道" if self.is_editing else "添加隧道")
        self.setModal(True)
        self.resize(650, 600)
        
        layout = QVBoxLayout()
        
        # 创建选项卡
        tab_widget = QTabWidget()
        
        # 基本设置选项卡
        basic_tab = QWidget()
        basic_layout = QVBoxLayout()
        
        # 表单布局
        form_layout = QFormLayout()
        
        # 基本信息
        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText("例如: 开发数据库隧道")
        self.name_edit.setToolTip("隧道的唯一标识名称，用于区分不同的隧道连接")
        
        self.ssh_host_edit = QLineEdit()
        self.ssh_host_edit.setPlaceholderText("例如: 192.168.1.100 或 server.example.com")
        self.ssh_host_edit.setToolTip("SSH服务器的IP地址或域名")
        
        self.ssh_port_spin = QSpinBox()
        self.ssh_port_spin.setRange(1, 65535)
        self.ssh_port_spin.setValue(22)
        self.ssh_port_spin.setToolTip("SSH服务端口号，默认为22")
        
        # 认证信息
        self.username_edit = QLineEdit()
        self.username_edit.setPlaceholderText("SSH登录用户名")
        self.username_edit.setToolTip("用于SSH连接的用户名")
        
        self.password_edit = QLineEdit()
        self.password_edit.setEchoMode(QLineEdit.Password)
        self.password_edit.setPlaceholderText("SSH登录密码（如果使用密钥认证，可留空）")
        self.password_edit.setToolTip("SSH登录密码，与密钥文件二选一")
        
        self.key_file_edit = QLineEdit()
        self.key_file_edit.setPlaceholderText("SSH私钥文件路径（如果使用密码认证，可留空）")
        self.key_file_edit.setToolTip("SSH私钥文件的完整路径，与密码二选一")
        
        # 端口转发设置
        self.local_host_edit = QLineEdit()
        self.local_host_edit.setText("127.0.0.1")
        self.local_host_edit.setToolTip("本地监听的地址，通常为127.0.0.1")
        
        self.local_port_spin = QSpinBox()
        self.local_port_spin.setRange(1, 65535)
        self.local_port_spin.setToolTip("本地监听的端口号，用于访问远程服务")
        
        self.remote_host_edit = QLineEdit()
        self.remote_host_edit.setText("127.0.0.1")
        self.remote_host_edit.setPlaceholderText("例如: 192.168.1.200 或 db.internal.com")
        self.remote_host_edit.setToolTip("远程目标服务器的地址")
        
        self.remote_port_spin = QSpinBox()
        self.remote_port_spin.setRange(1, 65535)
        self.remote_port_spin.setToolTip("远程目标服务的端口号")
        
        # 隧道类型选择
        self.tunnel_type_combo = QComboBox()
        self.tunnel_type_combo.addItems(["本地端口转发", "SOCKS5代理", "HTTP代理"])
        self.tunnel_type_combo.currentTextChanged.connect(self.on_tunnel_type_changed)
        self.tunnel_type_combo.setToolTip("选择隧道类型：本地端口转发、SOCKS5代理或HTTP代理")

        # SOCKS5绑定地址
        self.socks5_bind_edit = QLineEdit()
        self.socks5_bind_edit.setText("127.0.0.1")
        self.socks5_bind_edit.setToolTip("SOCKS5代理绑定地址，通常为127.0.0.1")

        # HTTP代理设置组
        self.http_group = QGroupBox("HTTP代理设置")
        http_layout = QFormLayout()

        self.http_proxy_port_spin = QSpinBox()
        self.http_proxy_port_spin.setRange(1, 65535)
        self.http_proxy_port_spin.setValue(8080)
        self.http_proxy_port_spin.setToolTip("HTTP代理监听端口")

        self.http_auth_check = QCheckBox("启用Basic认证")
        self.http_auth_check.setToolTip("启用HTTP代理Basic认证")

        self.http_username_edit = QLineEdit()
        self.http_username_edit.setPlaceholderText("认证用户名")
        self.http_username_edit.setEnabled(False)
        self.http_username_edit.setToolTip("HTTP代理认证用户名")

        self.http_password_edit = QLineEdit()
        self.http_password_edit.setEchoMode(QLineEdit.Password)
        self.http_password_edit.setPlaceholderText("认证密码")
        self.http_password_edit.setEnabled(False)
        self.http_password_edit.setToolTip("HTTP代理认证密码")

        http_layout.addRow("HTTP代理端口:", self.http_proxy_port_spin)
        http_layout.addRow("", self.http_auth_check)
        http_layout.addRow("认证用户名:", self.http_username_edit)
        http_layout.addRow("认证密码:", self.http_password_edit)
        self.http_group.setLayout(http_layout)
        self.http_group.hide()  # 默认隐藏

        # SOCKS5认证设置组
        self.socks5_auth_group = QGroupBox("SOCKS5认证设置")
        socks5_auth_layout = QFormLayout()

        self.socks5_auth_check = QCheckBox("启用用户名密码认证")
        self.socks5_auth_check.setToolTip("启用SOCKS5用户名密码认证(RFC 1929)")

        self.socks5_username_edit = QLineEdit()
        self.socks5_username_edit.setPlaceholderText("认证用户名")
        self.socks5_username_edit.setEnabled(False)
        self.socks5_username_edit.setToolTip("SOCKS5认证用户名")

        self.socks5_password_edit = QLineEdit()
        self.socks5_password_edit.setEchoMode(QLineEdit.Password)
        self.socks5_password_edit.setPlaceholderText("认证密码")
        self.socks5_password_edit.setEnabled(False)
        self.socks5_password_edit.setToolTip("SOCKS5认证密码")

        socks5_auth_layout.addRow("", self.socks5_auth_check)
        socks5_auth_layout.addRow("认证用户名:", self.socks5_username_edit)
        socks5_auth_layout.addRow("认证密码:", self.socks5_password_edit)
        self.socks5_auth_group.setLayout(socks5_auth_layout)

        # 连接池设置组
        self.pool_group = QGroupBox("连接池设置")
        pool_layout = QFormLayout()

        self.max_connections_spin = QSpinBox()
        self.max_connections_spin.setRange(1, 20)
        self.max_connections_spin.setValue(5)
        self.max_connections_spin.setToolTip("最大并发连接数，提高性能")

        pool_layout.addRow("最大连接数:", self.max_connections_spin)
        self.pool_group.setLayout(pool_layout)

        # 自动重连设置组
        self.reconnect_group = QGroupBox("重连设置")
        reconnect_layout = QFormLayout()

        self.auto_reconnect_check = QCheckBox("启用自动重连")
        self.auto_reconnect_check.setToolTip("连接断开后自动重连，指数退避策略(最多10次)")

        self.reconnect_max_retries_spin = QSpinBox()
        self.reconnect_max_retries_spin.setRange(1, 100)
        self.reconnect_max_retries_spin.setValue(10)
        self.reconnect_max_retries_spin.setToolTip("最大重连次数")

        self.reconnect_base_delay_spin = QDoubleSpinBox()
        self.reconnect_base_delay_spin.setRange(0.1, 60.0)
        self.reconnect_base_delay_spin.setValue(1.0)
        self.reconnect_base_delay_spin.setSingleStep(0.5)
        self.reconnect_base_delay_spin.setToolTip("基础重连延迟(秒)")

        reconnect_layout.addRow("", self.auto_reconnect_check)
        reconnect_layout.addRow("最大重试次数:", self.reconnect_max_retries_spin)
        reconnect_layout.addRow("基础延迟(秒):", self.reconnect_base_delay_spin)
        self.reconnect_group.setLayout(reconnect_layout)

        # 超时设置组
        self.timeout_group = QGroupBox("超时设置")
        timeout_layout = QFormLayout()

        self.ssh_timeout_spin = QSpinBox()
        self.ssh_timeout_spin.setRange(1, 300)
        self.ssh_timeout_spin.setValue(10)
        self.ssh_timeout_spin.setSuffix(" 秒")
        self.ssh_timeout_spin.setToolTip("SSH连接超时时间")

        self.ssh_banner_timeout_spin = QSpinBox()
        self.ssh_banner_timeout_spin.setRange(1, 300)
        self.ssh_banner_timeout_spin.setValue(15)
        self.ssh_banner_timeout_spin.setSuffix(" 秒")
        self.ssh_banner_timeout_spin.setToolTip("SSH握手/banner超时时间")

        self.ssh_auth_timeout_spin = QSpinBox()
        self.ssh_auth_timeout_spin.setRange(1, 300)
        self.ssh_auth_timeout_spin.setValue(15)
        self.ssh_auth_timeout_spin.setSuffix(" 秒")
        self.ssh_auth_timeout_spin.setToolTip("SSH认证超时时间")

        self.socket_timeout_spin = QSpinBox()
        self.socket_timeout_spin.setRange(1, 600)
        self.socket_timeout_spin.setValue(30)
        self.socket_timeout_spin.setSuffix(" 秒")
        self.socket_timeout_spin.setToolTip("Socket读写超时时间")

        self.keepalive_interval_spin = QSpinBox()
        self.keepalive_interval_spin.setRange(0, 300)
        self.keepalive_interval_spin.setValue(10)
        self.keepalive_interval_spin.setSuffix(" 秒")
        self.keepalive_interval_spin.setToolTip("Keepalive发送间隔，0表示禁用")

        self.health_check_interval_spin = QSpinBox()
        self.health_check_interval_spin.setRange(5, 600)
        self.health_check_interval_spin.setValue(30)
        self.health_check_interval_spin.setSuffix(" 秒")
        self.health_check_interval_spin.setToolTip("健康检查间隔时间")

        timeout_layout.addRow("SSH连接超时:", self.ssh_timeout_spin)
        timeout_layout.addRow("SSH握手超时:", self.ssh_banner_timeout_spin)
        timeout_layout.addRow("SSH认证超时:", self.ssh_auth_timeout_spin)
        timeout_layout.addRow("Socket超时:", self.socket_timeout_spin)
        timeout_layout.addRow("Keepalive间隔:", self.keepalive_interval_spin)
        timeout_layout.addRow("健康检查间隔:", self.health_check_interval_spin)

        # 高可用负载均衡配置
        ha_layout = QFormLayout()

        self.ha_mode_combo = QComboBox()
        self.ha_mode_combo.addItems(["禁用", "主备模式", "负载均衡模式"])
        self.ha_mode_combo.setToolTip("高可用模式：禁用/主备/负载均衡")
        ha_layout.addRow("高可用模式:", self.ha_mode_combo)

        self.ha_group_id_edit = QLineEdit()
        self.ha_group_id_edit.setPlaceholderText("例如: ha-group-1")
        self.ha_group_id_edit.setToolTip("高可用组ID，同一组内的隧道实现高可用")
        ha_layout.addRow("高可用组ID:", self.ha_group_id_edit)

        self.ha_priority_spin = QSpinBox()
        self.ha_priority_spin.setRange(1, 100)
        self.ha_priority_spin.setValue(100)
        self.ha_priority_spin.setToolTip("主备优先级，1为最高优先级")
        ha_layout.addRow("优先级:", self.ha_priority_spin)

        self.ha_health_check_type_combo = QComboBox()
        self.ha_health_check_type_combo.addItems(["端口检测", "TCP检测", "HTTP检测"])
        self.ha_health_check_type_combo.setToolTip("健康检查类型")
        ha_layout.addRow("健康检查类型:", self.ha_health_check_type_combo)

        self.ha_health_check_url_edit = QLineEdit()
        self.ha_health_check_url_edit.setPlaceholderText("例如: http://localhost:8080/health")
        self.ha_health_check_url_edit.setToolTip("HTTP健康检查URL（当健康检查类型为HTTP时使用）")
        ha_layout.addRow("健康检查URL:", self.ha_health_check_url_edit)

        self.ha_failover_threshold_spin = QSpinBox()
        self.ha_failover_threshold_spin.setRange(1, 10)
        self.ha_failover_threshold_spin.setValue(3)
        self.ha_failover_threshold_spin.setToolTip("故障转移阈值（连续失败次数）")
        ha_layout.addRow("故障转移阈值:", self.ha_failover_threshold_spin)

        self.ha_recovery_threshold_spin = QSpinBox()
        self.ha_recovery_threshold_spin.setRange(1, 10)
        self.ha_recovery_threshold_spin.setValue(2)
        self.ha_recovery_threshold_spin.setToolTip("恢复阈值（连续成功次数）")
        ha_layout.addRow("恢复阈值:", self.ha_recovery_threshold_spin)

        self.ha_bind_local_address_edit = QLineEdit()
        self.ha_bind_local_address_edit.setPlaceholderText("例如: 0.0.0.0")
        self.ha_bind_local_address_edit.setToolTip("负载均衡时本地绑定地址（用于多出口场景）")
        ha_layout.addRow("绑定地址:", self.ha_bind_local_address_edit)

        ha_group = QGroupBox("高可用负载均衡")
        ha_group.setLayout(ha_layout)
        ha_group.hide()  # 默认隐藏

        self.timeout_group.setLayout(timeout_layout)

        # 远程主机和端口组
        self.remote_group = QGroupBox("远程目标设置")
        remote_layout = QFormLayout()
        remote_layout.addRow("远程主机:", self.remote_host_edit)
        remote_layout.addRow("远程端口 *:", self.remote_port_spin)
        self.remote_group.setLayout(remote_layout)
        
        # 添加到表单
        form_layout.addRow("隧道名称 *:", self.name_edit)
        form_layout.addRow("SSH主机 *:", self.ssh_host_edit)
        form_layout.addRow("SSH端口:", self.ssh_port_spin)
        form_layout.addRow("用户名 *:", self.username_edit)
        form_layout.addRow("密码:", self.password_edit)
        form_layout.addRow("密钥文件:", self.key_file_edit)
        form_layout.addRow("---", QLabel(""))
        form_layout.addRow("隧道类型 *:", self.tunnel_type_combo)
        form_layout.addRow("本地主机:", self.local_host_edit)
        form_layout.addRow("本地端口 *:", self.local_port_spin)
        form_layout.addRow("SOCKS5绑定地址:", self.socks5_bind_edit)
        form_layout.addRow(self.remote_group)
        form_layout.addRow(self.http_group)
        form_layout.addRow(self.socks5_auth_group)
        form_layout.addRow(self.pool_group)
        form_layout.addRow(self.reconnect_group)
        form_layout.addRow(self.timeout_group)
        form_layout.addRow(ha_group)

        basic_layout.addLayout(form_layout)
        basic_tab.setLayout(basic_layout)
        
        # 帮助说明选项卡
        help_tab = QWidget()
        help_layout = QVBoxLayout()
        
        help_text = QTextEdit()
        help_text.setReadOnly(True)
        help_text.setHtml("""
        <h3>隧道配置说明</h3>

        <h4>基本信息</h4>
        <p><b>隧道名称:</b> 为隧道起一个有意义的名字，便于识别和管理。</p>
        <p><b>SSH主机:</b> SSH服务器的IP地址或域名，例如：192.168.1.100</p>
        <p><b>SSH端口:</b> SSH服务端口，默认为22，除非服务器有特殊配置。</p>
        <p><b>用户名:</b> SSH登录用户名，必须有相应的权限。</p>

        <h4>认证方式</h4>
        <p><b>密码认证:</b> 输入SSH登录密码，简单但不推荐在生产环境使用。</p>
        <p><b>密钥认证:</b> 使用SSH私钥文件，更安全，推荐使用。</p>
        <p><b>注意:</b> 密码和密钥文件必须提供其中一种。</p>

        <h4>代理类型选择（重要）</h4>
        <p><b>本地端口转发：</b>适用于访问远程服务器的单个服务（如数据库、SSH）。<br>
        场景：需要直接连接远程服务器的特定端口时使用。</p>

        <p><b>SOCKS5代理：</b>适用于需要通过代理访问多个不同目标的情况。<br>
        场景：浏览器、命令行工具需要动态访问多个远程地址时使用。<br>
        支持用户认证（RFC1929），可限制允许连接的IP。</p>

        <p><b>HTTP代理：</b>适用于HTTP/HTTPS流量代理。<br>
        场景：浏览器或应用仅支持HTTP代理时使用。<br>
        支持Basic认证，可限制允许连接的IP。</p>

        <h4>常见配置示例</h4>
        <p><b>访问远程数据库:</b><br>
        类型：本地端口转发<br>
        • 本地端口: 3306<br>
        • 远程主机: 127.0.0.1<br>
        • 远程端口: 3306</p>

        <p><b>浏览器通过SOCKS5代理上网:</b><br>
        类型：SOCKS5代理<br>
        • 本地端口: 1080（代理端口）<br>
        • 远程主机/端口：留空（SOCKS5不需要）</p>

        <p><b>HTTP代理访问内网:</b><br>
        类型：HTTP代理<br>
        • 本地端口: 8080（代理端口）<br>
        • 远程主机/端口：留空（HTTP代理不需要）</p>

        <h4>注意事项</h4>
        <p>• 确保本地端口未被占用</p>
        <p>• 检查防火墙设置</p>
        <p>• 确保SSH用户有端口转发权限</p>
        <p>• SOCKS5/HTTP代理模式下，远程主机和端口可留空</p>
        """)
        
        help_layout.addWidget(help_text)
        help_tab.setLayout(help_layout)
        
        # 添加选项卡
        tab_widget.addTab(basic_tab, "基本设置")
        tab_widget.addTab(help_tab, "使用说明")
        
        # 按钮
        button_layout = QHBoxLayout()
        
        self.browse_key_btn = QPushButton("浏览密钥文件")
        self.browse_key_btn.clicked.connect(self.browse_key_file)
        self.browse_key_btn.setToolTip("选择SSH私钥文件")
        
        self.check_port_btn = QPushButton("检查端口")
        self.check_port_btn.clicked.connect(self.check_port_availability)
        self.check_port_btn.setToolTip("检查本地端口是否被占用")
        
        self.test_connection_btn = QPushButton("测试连接")
        self.test_connection_btn.clicked.connect(self.test_connection)
        self.test_connection_btn.setToolTip("测试SSH连接是否正常")
        
        self.ok_btn = QPushButton("确定")
        self.ok_btn.clicked.connect(self.accept)
        self.ok_btn.setToolTip("保存隧道配置")
        
        self.cancel_btn = QPushButton("取消")
        self.cancel_btn.clicked.connect(self.reject)
        self.cancel_btn.setToolTip("取消编辑")
        
        button_layout.addWidget(self.browse_key_btn)
        button_layout.addWidget(self.check_port_btn)
        button_layout.addWidget(self.test_connection_btn)
        button_layout.addStretch()
        button_layout.addWidget(self.ok_btn)
        button_layout.addWidget(self.cancel_btn)
        
        layout.addWidget(tab_widget)
        layout.addLayout(button_layout)
        
        self.setLayout(layout)
        
        # 如果是编辑模式，填充数据
        if self.is_editing:
            self.load_tunnel_data()
        
        # 设置输入验证
        self.setup_validation()
    
    def browse_key_file(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, "选择SSH密钥文件", "", "SSH密钥文件 (*.pem *.key *.ppk);;所有文件 (*)"
        )
        if file_path:
            self.key_file_edit.setText(file_path)
    
    def test_connection(self):
        """测试SSH连接"""
        try:
            config = self.get_tunnel_config()
            
            # 验证必要字段
            if not config.name:
                QMessageBox.warning(self, "验证失败", "请输入隧道名称")
                self.name_edit.setFocus()
                return
            
            if not config.ssh_host:
                QMessageBox.warning(self, "验证失败", "请输入SSH主机地址")
                self.ssh_host_edit.setFocus()
                return
            
            if not config.ssh_username:
                QMessageBox.warning(self, "验证失败", "请输入SSH用户名")
                self.username_edit.setFocus()
                return
            
            if not config.ssh_password and not config.ssh_key_file:
                QMessageBox.warning(self, "验证失败", "请输入密码或选择密钥文件")
                self.password_edit.setFocus()
                return
            
            # 创建测试隧道
            test_tunnel = SSHTunnel(config)
            
            # 显示测试对话框
            test_dialog = QMessageBox(self)
            test_dialog.setWindowTitle("连接测试")
            test_dialog.setText(f"正在测试连接到 {config.ssh_host}...")
            test_dialog.setStandardButtons(QMessageBox.NoButton)
            test_dialog.show()
            
            # 在后台线程中测试连接
            def test_worker():
                try:
                    success = NetworkTester.test_connection(config.ssh_host, config.ssh_port)
                    test_dialog.hide()

                    if success:
                        QMessageBox.information(self, "连接测试",
                            f"✓ 成功连接到 {config.ssh_host}")
                    else:
                        QMessageBox.warning(self, "连接测试失败",
                            f"✗ 无法连接到 {config.ssh_host}")
                
                except Exception as e:
                    test_dialog.hide()
                    QMessageBox.critical(self, "测试错误", f"连接测试过程中发生错误:\n{str(e)}")
                
                finally:
                    test_tunnel.stop()
            
            # 启动测试线程
            import threading
            test_thread = threading.Thread(target=test_worker)
            test_thread.daemon = True
            test_thread.start()
            
        except Exception as e:
            QMessageBox.critical(self, "测试错误", f"无法开始连接测试:\n{str(e)}")
    
    def on_tunnel_type_changed(self):
        """隧道类型变更处理"""
        tunnel_type = self.tunnel_type_combo.currentText()

        # 隐藏所有可选组
        self.remote_group.hide()
        self.socks5_bind_edit.hide()
        self.http_group.hide()
        self.socks5_auth_group.hide()
        self.pool_group.hide()

        if tunnel_type == "本地端口转发":
            # 本地端口转发模式：显示远程目标设置
            self.remote_group.show()
            # 更新工具提示
            self.local_port_spin.setToolTip("本地监听的端口号，用于访问远程服务")

        elif tunnel_type == "SOCKS5代理":
            # SOCKS5代理模式
            self.socks5_bind_edit.show()
            self.socks5_auth_group.show()
            self.pool_group.show()
            # 更新工具提示
            self.local_port_spin.setToolTip("SOCKS5代理监听端口")
            self.socks5_bind_edit.setToolTip("SOCKS5代理绑定地址")

        elif tunnel_type == "HTTP代理":
            # HTTP代理模式
            self.http_group.show()
            self.pool_group.show()
            # 更新工具提示
            self.local_port_spin.setToolTip("HTTP代理监听端口")
    
    def setup_validation(self):
        """设置输入验证"""
        # 实时验证隧道名称
        self.name_edit.textChanged.connect(self.validate_name)

        # 实时验证主机地址
        self.ssh_host_edit.textChanged.connect(self.validate_host)

        # 端口变更时检查
        self.local_port_spin.valueChanged.connect(self.on_port_changed)

        # HTTP认证复选框
        self.http_auth_check.stateChanged.connect(self.on_http_auth_changed)
        # SOCKS5认证复选框
        self.socks5_auth_check.stateChanged.connect(self.on_socks5_auth_changed)

        # 初始化隧道类型
        self.on_tunnel_type_changed()

    def on_http_auth_changed(self, state):
        """HTTP认证复选框状态变更"""
        enabled = state == Qt.Checked
        self.http_username_edit.setEnabled(enabled)
        self.http_password_edit.setEnabled(enabled)

    def on_socks5_auth_changed(self, state):
        """SOCKS5认证复选框状态变更"""
        enabled = state == Qt.Checked
        self.socks5_username_edit.setEnabled(enabled)
        self.socks5_password_edit.setEnabled(enabled)
    
    def validate_name(self):
        """验证隧道名称"""
        name = self.name_edit.text().strip()
        if not name:
            self.name_edit.setStyleSheet("")
            return
        
        # 检查名称格式
        import re
        if not re.match(r'^[a-zA-Z0-9_\-\u4e00-\u9fa5]+$', name):
            self.name_edit.setStyleSheet("border: 1px solid red;")
            self.name_edit.setToolTip("隧道名称只能包含字母、数字、下划线、连字符和中文")
        else:
            self.name_edit.setStyleSheet("")
            self.name_edit.setToolTip("隧道的唯一标识名称，用于区分不同的隧道连接")
    
    def validate_host(self):
        """验证主机地址格式"""
        host = self.ssh_host_edit.text().strip()
        if not host:
            self.ssh_host_edit.setStyleSheet("")
            return
        
        # 简单的IP地址或域名验证
        import re
        ip_pattern = r'^(?:(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\.){3}(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)$'
        if not re.match(ip_pattern, host) and not re.match(r'^[a-zA-Z0-9.-]+$', host):
            self.ssh_host_edit.setStyleSheet("border: 1px solid red;")
            self.ssh_host_edit.setToolTip("请输入有效的IP地址或域名")
        else:
            self.ssh_host_edit.setStyleSheet("")
            self.ssh_host_edit.setToolTip("SSH服务器的IP地址或域名")
    
    def on_port_changed(self):
        """端口变更时的处理"""
        # 检查端口占用
        self.check_port_availability()
    
    def check_port_availability(self):
        """检查端口可用性"""
        port = self.local_port_spin.value()
        port_info = PortChecker.check_port_occupied("127.0.0.1", port)
        
        if port_info.is_occupied:
            self.local_port_spin.setStyleSheet("border: 1px solid red;")
            self.local_port_spin.setToolTip(f"端口 {port} 被占用: {port_info.process_name} (PID: {port_info.process_id})")
        else:
            self.local_port_spin.setStyleSheet("")
            self.local_port_spin.setToolTip("本地监听的端口号，用于访问远程服务")
    
    def load_tunnel_data(self):
        """加载隧道数据"""
        if self.tunnel_config:
            self.name_edit.setText(self.tunnel_config.name)
            self.ssh_host_edit.setText(self.tunnel_config.ssh_host)
            self.ssh_port_spin.setValue(self.tunnel_config.ssh_port)
            self.username_edit.setText(self.tunnel_config.ssh_username)
            self.password_edit.setText("")  # 不填充密码，保护安全
            self.key_file_edit.setText(self.tunnel_config.ssh_key_file)
            self.local_host_edit.setText(self.tunnel_config.local_host)
            self.local_port_spin.setValue(self.tunnel_config.local_port)
            self.remote_host_edit.setText(self.tunnel_config.remote_host)
            self.remote_port_spin.setValue(self.tunnel_config.remote_port)
            
            # 加载隧道类型
            if hasattr(self.tunnel_config, 'tunnel_type'):
                if self.tunnel_config.tunnel_type == "socks5":
                    self.tunnel_type_combo.setCurrentText("SOCKS5代理")
                elif self.tunnel_config.tunnel_type == "http":
                    self.tunnel_type_combo.setCurrentText("HTTP代理")
                else:
                    self.tunnel_type_combo.setCurrentText("本地端口转发")

            # 加载SOCKS5绑定地址
            if hasattr(self.tunnel_config, 'socks5_bind_address'):
                self.socks5_bind_edit.setText(self.tunnel_config.socks5_bind_address)

            # 加载HTTP代理端口
            if hasattr(self.tunnel_config, 'http_proxy_port'):
                self.http_proxy_port_spin.setValue(self.tunnel_config.http_proxy_port)

            # 加载HTTP代理认证
            if hasattr(self.tunnel_config, 'http_auth_enabled'):
                self.http_auth_check.setChecked(self.tunnel_config.http_auth_enabled)
                self.on_http_auth_changed(Qt.Checked if self.tunnel_config.http_auth_enabled else Qt.Unchecked)
                if hasattr(self.tunnel_config, 'http_username'):
                    self.http_username_edit.setText(self.tunnel_config.http_username)
                if hasattr(self.tunnel_config, 'http_password'):
                    self.http_password_edit.setText(self.tunnel_config.http_password)

            # 加载SOCKS5认证
            if hasattr(self.tunnel_config, 'socks5_auth_enabled'):
                self.socks5_auth_check.setChecked(self.tunnel_config.socks5_auth_enabled)
                self.on_socks5_auth_changed(Qt.Checked if self.tunnel_config.socks5_auth_enabled else Qt.Unchecked)
                if hasattr(self.tunnel_config, 'socks5_username'):
                    self.socks5_username_edit.setText(self.tunnel_config.socks5_username)
                if hasattr(self.tunnel_config, 'socks5_password'):
                    self.socks5_password_edit.setText(self.tunnel_config.socks5_password)

            # 加载连接池大小
            if hasattr(self.tunnel_config, 'max_connections'):
                self.max_connections_spin.setValue(self.tunnel_config.max_connections)

            # 加载自动重连设置
            if hasattr(self.tunnel_config, 'auto_reconnect'):
                self.auto_reconnect_check.setChecked(self.tunnel_config.auto_reconnect)
            if hasattr(self.tunnel_config, 'reconnect_max_retries'):
                self.reconnect_max_retries_spin.setValue(self.tunnel_config.reconnect_max_retries)
            if hasattr(self.tunnel_config, 'reconnect_base_delay'):
                self.reconnect_base_delay_spin.setValue(self.tunnel_config.reconnect_base_delay)

            # 加载超时设置
            if hasattr(self.tunnel_config, 'ssh_timeout'):
                self.ssh_timeout_spin.setValue(self.tunnel_config.ssh_timeout)
            if hasattr(self.tunnel_config, 'ssh_banner_timeout'):
                self.ssh_banner_timeout_spin.setValue(self.tunnel_config.ssh_banner_timeout)
            if hasattr(self.tunnel_config, 'ssh_auth_timeout'):
                self.ssh_auth_timeout_spin.setValue(self.tunnel_config.ssh_auth_timeout)
            if hasattr(self.tunnel_config, 'socket_timeout'):
                self.socket_timeout_spin.setValue(self.tunnel_config.socket_timeout)
            if hasattr(self.tunnel_config, 'keepalive_interval'):
                self.keepalive_interval_spin.setValue(self.tunnel_config.keepalive_interval)
            if hasattr(self.tunnel_config, 'health_check_interval'):
                self.health_check_interval_spin.setValue(self.tunnel_config.health_check_interval)

            # 加载高可用配置
            if hasattr(self.tunnel_config, 'ha_mode'):
                self.ha_mode_combo.setCurrentIndex(
                    0 if self.tunnel_config.ha_mode == "disabled" else
                    1 if self.tunnel_config.ha_mode == "active_passive" else 2
                )
            if hasattr(self.tunnel_config, 'ha_group_id'):
                self.ha_group_id_edit.setText(self.tunnel_config.ha_group_id)
            if hasattr(self.tunnel_config, 'ha_priority'):
                self.ha_priority_spin.setValue(self.tunnel_config.ha_priority)
            if hasattr(self.tunnel_config, 'ha_health_check_type'):
                self.ha_health_check_type_combo.setCurrentIndex(
                    0 if self.tunnel_config.ha_health_check_type == "port" else
                    1 if self.tunnel_config.ha_health_check_type == "tcp" else 2
                )
            if hasattr(self.tunnel_config, 'ha_health_check_url'):
                self.ha_health_check_url_edit.setText(self.tunnel_config.ha_health_check_url)
            if hasattr(self.tunnel_config, 'ha_failover_threshold'):
                self.ha_failover_threshold_spin.setValue(self.tunnel_config.ha_failover_threshold)
            if hasattr(self.tunnel_config, 'ha_recovery_threshold'):
                self.ha_recovery_threshold_spin.setValue(self.tunnel_config.ha_recovery_threshold)
            if hasattr(self.tunnel_config, 'ha_bind_local_address'):
                self.ha_bind_local_address_edit.setText(self.tunnel_config.ha_bind_local_address)

            # 更新界面显示
            self.on_tunnel_type_changed()
    
    def get_tunnel_config(self) -> TunnelConfig:
        """获取隧道配置"""
        # 获取隧道类型
        tunnel_type = self.tunnel_type_combo.currentText()
        if tunnel_type == "SOCKS5代理":
            tunnel_type_value = "socks5"
        elif tunnel_type == "HTTP代理":
            tunnel_type_value = "http"
        else:
            tunnel_type_value = "local"

        # 验证输入
        name = self.name_edit.text().strip()
        if not name:
            raise ValueError("隧道名称不能为空")

        ssh_host = self.ssh_host_edit.text().strip()
        if not ssh_host:
            raise ValueError("SSH主机地址不能为空")

        username = self.username_edit.text().strip()
        if not username:
            raise ValueError("SSH用户名不能为空")

        local_port = self.local_port_spin.value()
        if local_port <= 0 or local_port > 65535:
            raise ValueError("本地端口必须在1-65535范围内")

        # 远程端口仅对本地端口转发模式必需，SOCKS5/HTTP代理模式不需要
        remote_port = self.remote_port_spin.value()
        if tunnel_type == "本地端口转发":
            if remote_port <= 0 or remote_port > 65535:
                raise ValueError("远程端口必须在1-65535范围内")

        # HTTP代理设置
        http_proxy_port = self.http_proxy_port_spin.value() if tunnel_type == "HTTP代理" else 8080
        http_auth_enabled = self.http_auth_check.isChecked() if tunnel_type == "HTTP代理" else False
        http_username = self.http_username_edit.text().strip() if tunnel_type == "HTTP代理" else ""
        http_password = self.http_password_edit.text() if tunnel_type == "HTTP代理" else ""

        # SOCKS5认证设置
        socks5_auth_enabled = self.socks5_auth_check.isChecked() if tunnel_type == "SOCKS5代理" else False
        socks5_username = self.socks5_username_edit.text().strip() if tunnel_type == "SOCKS5代理" else ""
        socks5_password = self.socks5_password_edit.text() if tunnel_type == "SOCKS5代理" else ""

        # 连接池设置
        max_connections = self.max_connections_spin.value()

        # 自动重连设置
        auto_reconnect = self.auto_reconnect_check.isChecked()
        reconnect_max_retries = self.reconnect_max_retries_spin.value()
        reconnect_base_delay = self.reconnect_base_delay_spin.value()

        # 超时设置
        ssh_timeout = self.ssh_timeout_spin.value()
        ssh_banner_timeout = self.ssh_banner_timeout_spin.value()
        ssh_auth_timeout = self.ssh_auth_timeout_spin.value()
        socket_timeout = self.socket_timeout_spin.value()
        keepalive_interval = self.keepalive_interval_spin.value()
        health_check_interval = self.health_check_interval_spin.value()

        # 创建配置对象
        config = TunnelConfig(
            name=name,
            ssh_host=ssh_host,
            ssh_port=self.ssh_port_spin.value(),
            ssh_username=username,
            ssh_password=self.password_edit.text(),
            ssh_key_file=self.key_file_edit.text().strip(),
            local_host=self.local_host_edit.text().strip() or "127.0.0.1",
            local_port=local_port,
            remote_host=self.remote_host_edit.text().strip() or "127.0.0.1",
            remote_port=remote_port,
            tunnel_type=tunnel_type_value,
            socks5_bind_address=self.socks5_bind_edit.text().strip() or "127.0.0.1",
            socks5_auth_enabled=socks5_auth_enabled,
            socks5_username=socks5_username,
            socks5_password=socks5_password,
            http_proxy_port=http_proxy_port,
            http_auth_enabled=http_auth_enabled,
            http_username=http_username,
            http_password=http_password,
            max_connections=max_connections,
            auto_reconnect=auto_reconnect,
            reconnect_max_retries=reconnect_max_retries,
            reconnect_base_delay=reconnect_base_delay,
            ssh_timeout=ssh_timeout,
            ssh_banner_timeout=ssh_banner_timeout,
            ssh_auth_timeout=ssh_auth_timeout,
            socket_timeout=socket_timeout,
            keepalive_interval=keepalive_interval,
            health_check_interval=health_check_interval,
            ha_mode="disabled" if self.ha_mode_combo.currentIndex() == 0 else "active_passive" if self.ha_mode_combo.currentIndex() == 1 else "active_active",
            ha_group_id=self.ha_group_id_edit.text().strip(),
            ha_priority=self.ha_priority_spin.value(),
            ha_health_check_type="port" if self.ha_health_check_type_combo.currentIndex() == 0 else "tcp" if self.ha_health_check_type_combo.currentIndex() == 1 else "http",
            ha_health_check_url=self.ha_health_check_url_edit.text().strip(),
            ha_failover_threshold=self.ha_failover_threshold_spin.value(),
            ha_recovery_threshold=self.ha_recovery_threshold_spin.value(),
            ha_bind_local_address=self.ha_bind_local_address_edit.text().strip()
        )

        # 验证密码或密钥文件
        try:
            has_password = bool(config.get_password())
        except PasswordDecryptionError:
            # 密码解密失败时，提示用户重新输入密码
            raise ValueError(
                "密码解密失败，可能是密码已变更或加密数据损坏。"
                "请重新输入密码后保存。"
            )

        if not has_password and not config.ssh_key_file:
            raise ValueError("必须提供SSH密码或密钥文件")

        return config


class LogViewerWidget(QWidget):
    """日志查看器"""
    def __init__(self):
        super().__init__()
        self.init_ui()
        self.refresh_logs()
        
    def init_ui(self):
        layout = QVBoxLayout()
        
        # 日志文件选择
        file_layout = QHBoxLayout()
        self.file_combo = QComboBox()
        self.file_combo.currentTextChanged.connect(self.load_log_content)
        
        self.refresh_btn = QPushButton("刷新")
        self.refresh_btn.clicked.connect(self.refresh_logs)
        
        file_layout.addWidget(QLabel("日志文件:"))
        file_layout.addWidget(self.file_combo, 1)
        file_layout.addWidget(self.refresh_btn)
        
        # 日志内容显示
        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        self.log_text.setFont(QFont("Consolas", 9))
        
        layout.addLayout(file_layout)
        layout.addWidget(self.log_text)
        
        self.setLayout(layout)
    
    def refresh_logs(self):
        """刷新日志文件列表"""
        log_files = logger.get_log_files()
        
        self.file_combo.clear()
        for log_file in log_files:
            display_name = f"{log_file['name']} ({log_file['size']} bytes, {log_file['modified'].strftime('%Y-%m-%d %H:%M')})"
            self.file_combo.addItem(display_name, log_file['name'])
        
        if self.file_combo.count() > 0:
            self.load_log_content()
    
    def load_log_content(self):
        """加载日志内容"""
        current_data = self.file_combo.currentData()
        if not current_data:
            return
        
        lines = logger.read_log_file(current_data)
        content = "\n".join(lines)
        self.log_text.setPlainText(content)


class SettingsWidget(QWidget):
    """设置页面"""
    def __init__(self, config_manager: ConfigManager, main_window=None):
        super().__init__()
        self.config_manager = config_manager
        self.main_window = main_window  # 添加主窗口引用
        self.init_ui()
        self.load_settings()
        
    def init_ui(self):
        layout = QVBoxLayout()
        
        # 基本设置
        basic_group = QGroupBox("基本设置")
        basic_layout = QFormLayout()
        
        self.auto_start_check = QCheckBox("开机自动启动所有隧道")
        self.minimize_tray_check = QCheckBox("最小化到系统托盘")
        self.check_interval_spin = QSpinBox()
        self.check_interval_spin.setRange(1, 60)
        self.check_interval_spin.setSuffix(" 秒")
        
        basic_layout.addRow(self.auto_start_check)
        basic_layout.addRow(self.minimize_tray_check)
        basic_layout.addRow("状态检查间隔:", self.check_interval_spin)
        
        basic_group.setLayout(basic_layout)
        
        # 配置管理
        config_group = QGroupBox("配置管理")
        config_layout = QVBoxLayout()
        
        import_btn = QPushButton("导入配置")
        import_btn.clicked.connect(self.import_config)
        
        export_btn = QPushButton("导出配置")
        export_btn.clicked.connect(self.export_config)
        
        config_layout.addWidget(import_btn)
        config_layout.addWidget(export_btn)
        
        config_group.setLayout(config_layout)
        
        # 日志管理
        log_group = QGroupBox("日志管理")
        log_layout = QVBoxLayout()
        
        clean_logs_btn = QPushButton("清理旧日志")
        clean_logs_btn.clicked.connect(self.clean_logs)
        
        log_layout.addWidget(clean_logs_btn)
        
        log_group.setLayout(log_layout)
        
        # 保存按钮
        save_btn = QPushButton("保存设置")
        save_btn.clicked.connect(self.save_settings)
        
        layout.addWidget(basic_group)
        layout.addWidget(config_group)
        layout.addWidget(log_group)
        layout.addStretch()
        layout.addWidget(save_btn)
        
        self.setLayout(layout)
    
    def load_settings(self):
        """加载设置"""
        settings = self.config_manager.get_settings()
        
        self.auto_start_check.setChecked(settings.get("auto_start", False))
        self.minimize_tray_check.setChecked(settings.get("minimize_to_tray", True))
        self.check_interval_spin.setValue(settings.get("check_interval", 5))
    
    def save_settings(self):
        """保存设置"""
        settings = {
            "auto_start": self.auto_start_check.isChecked(),
            "minimize_to_tray": self.minimize_tray_check.isChecked(),
            "check_interval": self.check_interval_spin.value()
        }
        
        self.config_manager.save_settings(settings)
        logger.log_config_action("设置已保存")
        
        QMessageBox.information(self, "提示", "设置已保存")
    
    def import_config(self):
        """导入配置"""
        try:
            dialog = ConfigImportDialog(self)
            if dialog.exec_() == QDialog.Accepted:
                # 刷新主界面
                if self.main_window and hasattr(self.main_window, 'refresh_tunnel_table'):
                    self.main_window.refresh_tunnel_table()
                    logger.log_config_action("配置已导入并刷新界面")
        except Exception as e:
            logger.error(f"导入配置对话框失败: {e}")
            QMessageBox.critical(self, "错误", f"导入配置失败: {e}")
    
    def export_config(self):
        """导出配置"""
        try:
            # 通过main_window获取tunnel_manager
            if not self.main_window or not hasattr(self.main_window, 'tunnel_manager'):
                QMessageBox.warning(self, "错误", "无法获取隧道管理器")
                return
            
            # 先检查是否有隧道可导出
            tunnels = self.main_window.tunnel_manager.get_all_status()
            if not tunnels:
                QMessageBox.information(self, "提示", "没有可导出的隧道配置")
                return
            
            logger.info(f"准备导出 {len(tunnels)} 个隧道配置")
            dialog = ConfigExportDialog(self.main_window)
            if dialog.exec_() == QDialog.Accepted:
                logger.log_config_action("配置导出完成")
        except Exception as e:
            logger.error(f"导出配置对话框失败: {e}")
            QMessageBox.critical(self, "错误", f"导出配置失败: {e}")
    
    def clean_logs(self):
        """清理日志"""
        reply = QMessageBox.question(
            self, "确认", "确定要清理30天前的旧日志文件吗？",
            QMessageBox.Yes | QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            logger.clean_old_logs(30)
            QMessageBox.information(self, "完成", "旧日志文件已清理")


class MainWindow(QMainWindow):
    """主窗口"""
    def __init__(self):
        super().__init__()
        self.tunnel_manager = TunnelManager()
        self.config_manager = ConfigManager()

        # 首次运行检测和示例配置生成
        self.default_config_generator = DefaultConfigGenerator(self.config_manager)
        if self.default_config_generator.create_default_config_if_needed():
            logger.info("首次运行，已生成示例配置")

        # 速度监控相关
        self.tunnel_speeds = {}  # 存储每个隧道的速度信息
        self.speed_update_timer = QTimer()
        self.speed_update_timer.timeout.connect(self.update_tunnel_speeds)

        self.init_ui()
        self.load_tunnels()
        self.setup_status_timer()

        # 检查是否首次运行，显示欢迎对话框
        self.check_first_run()

        # 启动速度更新定时器
        self.speed_update_timer.start(2000)  # 每2秒更新一次

    def check_first_run(self):
        """检查是否首次运行，显示欢迎对话框"""
        config = self.config_manager.load_config()
        if config.get("settings", {}).get("first_run", False):
            self.show_welcome_dialog()
            # 清除首次运行标记
            settings = config.get("settings", {})
            settings.pop("first_run", None)
            self.config_manager.save_config(config)

    def show_welcome_dialog(self):
        """显示欢迎对话框"""
        from PyQt5.QtWidgets import QWizard, QWizardPage, QVBoxLayout, QLabel

        welcome_dialog = QWizard(self)
        welcome_dialog.setWindowTitle("欢迎使用 SSH 隧道管理器")
        welcome_dialog.setFixedSize(500, 400)

        # 页面1：欢迎
        page1 = QWizardPage()
        page1_layout = QVBoxLayout()
        page1_layout.addWidget(QLabel("<h2>欢迎使用 SSH 隧道管理器</h2>"))
        page1_layout.addWidget(QLabel("这是一个强大的 SSH 端口转发管理工具，支持："))
        page1_layout.addWidget(QLabel("• SOCKS5 代理（支持局域网访问）"))
        page1_layout.addWidget(QLabel("• HTTP CONNECT 代理"))
        page1_layout.addWidget(QLabel("• 本地/远程端口转发"))
        page1_layout.addWidget(QLabel("• 自动重连与连接池"))
        page1.setLayout(page1_layout)
        welcome_dialog.addPage(page1)

        # 页面2：快速开始
        page2 = QWizardPage()
        page2_layout = QVBoxLayout()
        page2_layout.addWidget(QLabel("<h3>快速开始</h3>"))
        page2_layout.addWidget(QLabel("我们已为您生成了示例配置，您可以："))
        page2_layout.addWidget(QLabel("1. 点击「添加隧道」创建新隧道"))
        page2_layout.addWidget(QLabel("2. 编辑示例隧道，填入您的 SSH 服务器信息"))
        page2_layout.addWidget(QLabel("3. 点击「启动隧道」开始使用"))
        page2.setLayout(page2_layout)
        welcome_dialog.addPage(page2)

        # 页面3：配置说明
        page3 = QWizardPage()
        page3_layout = QVBoxLayout()
        page3_layout.addWidget(QLabel("<h3>端口说明</h3>"))
        page3_layout.addWidget(QLabel("Docker 部署默认端口："))
        page3_layout.addWidget(QLabel("• SOCKS5: 1080 → 2081"))
        page3_layout.addWidget(QLabel("• HTTP代理: 8080 → 20080"))
        page3_layout.addWidget(QLabel("• GUI管理: 8081 → 20081"))
        page3.setLayout(page3_layout)
        welcome_dialog.addPage(page3)

        welcome_dialog.exec_()
        
    def init_ui(self):
        self.setWindowTitle("SSH隧道管理器")
        self.setGeometry(100, 100, 1000, 600)
        
        # 创建菜单栏
        self.create_menu_bar()
        
        # 创建中央部件
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # 创建主布局
        main_layout = QVBoxLayout()
        
        # 工具栏
        toolbar_layout = QHBoxLayout()
        
        self.add_btn = QPushButton("添加隧道")
        self.add_btn.clicked.connect(self.add_tunnel)
        
        self.edit_btn = QPushButton("编辑隧道")
        self.edit_btn.clicked.connect(self.edit_tunnel)
        
        self.remove_btn = QPushButton("删除隧道")
        self.remove_btn.clicked.connect(self.remove_tunnel)
        
        self.start_btn = QPushButton("启动隧道")
        self.start_btn.clicked.connect(self.start_tunnel)
        
        self.stop_btn = QPushButton("停止隧道")
        self.stop_btn.clicked.connect(self.stop_tunnel)
        
        self.start_all_btn = QPushButton("启动所有")
        self.start_all_btn.clicked.connect(self.start_all_tunnels)
        
        self.stop_all_btn = QPushButton("停止所有")
        self.stop_all_btn.clicked.connect(self.stop_all_tunnels)
        
        self.test_btn = QPushButton("测试网络")
        self.test_btn.clicked.connect(self.test_network)
        self.test_btn.setToolTip("测试网络连通性和延迟")
        
        toolbar_layout.addWidget(self.add_btn)
        toolbar_layout.addWidget(self.edit_btn)
        toolbar_layout.addWidget(self.remove_btn)
        toolbar_layout.addWidget(self.start_btn)
        toolbar_layout.addWidget(self.stop_btn)
        toolbar_layout.addWidget(self.start_all_btn)
        toolbar_layout.addWidget(self.stop_all_btn)
        toolbar_layout.addWidget(self.test_btn)
        toolbar_layout.addStretch()
        
        # 隧道列表
        self.tunnel_table = QTableWidget()
        self.tunnel_table.setColumnCount(9)
        self.tunnel_table.setHorizontalHeaderLabels([
            "名称", "SSH主机", "本地地址", "远程地址", "状态", "速度", "错误信息", "使用说明", "操作"
        ])
        
        header = self.tunnel_table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.Stretch)
        header.setSectionResizeMode(2, QHeaderView.Stretch)
        header.setSectionResizeMode(3, QHeaderView.Stretch)
        header.setSectionResizeMode(4, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(5, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(6, QHeaderView.Stretch)
        header.setSectionResizeMode(7, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(8, QHeaderView.ResizeToContents)
        
        self.tunnel_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.tunnel_table.setAlternatingRowColors(True)
        
        # 创建标签页
        self.tab_widget = QTabWidget()
        
        # 隧道管理页面
        tunnel_widget = QWidget()
        tunnel_layout = QVBoxLayout()
        tunnel_layout.addLayout(toolbar_layout)
        tunnel_layout.addWidget(self.tunnel_table)
        tunnel_widget.setLayout(tunnel_layout)
        
        # 日志查看页面
        self.log_widget = LogViewerWidget()
        
        # 设置页面
        self.settings_widget = SettingsWidget(self.config_manager, self)
        
        self.tab_widget.addTab(tunnel_widget, "隧道管理")
        self.tab_widget.addTab(self.log_widget, "日志查看")
        self.tab_widget.addTab(self.settings_widget, "设置")
        
        main_layout.addWidget(self.tab_widget)
        central_widget.setLayout(main_layout)
        
        # 创建状态栏
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("就绪")
        
        # 注册状态回调
        self.tunnel_manager.add_status_callback(self.on_tunnel_status_changed)
    
    def create_menu_bar(self):
        """创建菜单栏"""
        menubar = self.menuBar()
        
        # 文件菜单
        file_menu = menubar.addMenu("文件")
        
        exit_action = QAction("退出", self)
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)
        
        # 帮助菜单
        help_menu = menubar.addMenu("帮助")
        
        about_action = QAction("关于", self)
        about_action.triggered.connect(self.show_about)
        help_menu.addAction(about_action)
    
    def setup_status_timer(self):
        """设置状态更新定时器"""
        self.status_timer = QTimer()
        self.status_timer.timeout.connect(self.update_status)
        settings = self.config_manager.get_settings()
        interval = settings.get("check_interval", 5) * 1000
        self.status_timer.start(interval)
    
    def load_tunnels(self):
        """加载隧道配置"""
        try:
            tunnel_configs = self.config_manager.load_tunnels()
            
            for config in tunnel_configs:
                self.tunnel_manager.add_tunnel(config)
            
            self.refresh_tunnel_table()
            logger.log_config_action(f"加载了 {len(tunnel_configs)} 个隧道配置")
            
        except Exception as e:
            logger.error(f"加载隧道配置失败: {e}")
            QMessageBox.critical(self, "错误", f"加载隧道配置失败: {e}")
    
    def refresh_tunnel_table(self):
        """刷新隧道表格"""
        self.tunnel_table.setRowCount(0)
        
        status_data = self.tunnel_manager.get_all_status()
        
        for name, data in status_data.items():
            row = self.tunnel_table.rowCount()
            self.tunnel_table.insertRow(row)
            
            config = data["config"]
            status = data["status"]
            error = data["error"]
            
            # 设置表格项
            self.tunnel_table.setItem(row, 0, QTableWidgetItem(config.name))
            self.tunnel_table.setItem(row, 1, QTableWidgetItem(f"{config.ssh_host}:{config.ssh_port}"))
            self.tunnel_table.setItem(row, 2, QTableWidgetItem(f"{config.local_host}:{config.local_port}"))
            self.tunnel_table.setItem(row, 3, QTableWidgetItem(f"{config.remote_host}:{config.remote_port}"))
            self.tunnel_table.setItem(row, 4, QTableWidgetItem(status))
            
            # 速度显示
            speed_text = self.get_tunnel_speed_text(name)
            speed_item = QTableWidgetItem(speed_text)
            
            # 根据速度设置颜色
            if name in self.tunnel_speeds:
                speed_info = self.tunnel_speeds[name]
                total_speed = speed_info["upload_speed"] + speed_info["download_speed"]
                if total_speed > 1024 * 1024:  # > 1MB/s
                    speed_item.setForeground(QColor("#4CAF50"))  # 绿色
                elif total_speed > 1024:  # > 1KB/s
                    speed_item.setForeground(QColor("#2196F3"))  # 蓝色
                else:
                    speed_item.setForeground(QColor("#9E9E9E"))  # 灰色
            else:
                speed_item.setForeground(QColor("#9E9E9E"))  # 灰色
            
            self.tunnel_table.setItem(row, 5, speed_item)
            
            self.tunnel_table.setItem(row, 6, QTableWidgetItem(error))
            
            # 操作按钮
            action_widget = QWidget()
            action_layout = QHBoxLayout()
            action_layout.setContentsMargins(2, 2, 2, 2)
            
            # 启动/停止按钮
            if status == TunnelStatus.CONNECTED.value:
                action_btn = QPushButton("停止")
                action_btn.clicked.connect(lambda checked, n=name: self.stop_tunnel_by_name(n))
            else:
                action_btn = QPushButton("启动")
                action_btn.clicked.connect(lambda checked, n=name: self.start_tunnel_by_name(n))
            
            # 使用说明按钮
            usage_btn = QPushButton("使用说明")
            usage_btn.setMaximumWidth(80)
            usage_btn.clicked.connect(lambda checked, n=name, c=config: self.show_tunnel_usage(n, c))
            usage_btn.setStyleSheet("QPushButton { background-color: #4CAF50; color: white; }")
            
            # 测试按钮
            test_btn = QPushButton("测试")
            test_btn.setMaximumWidth(60)
            test_btn.clicked.connect(lambda checked, n=name: self.test_tunnel_by_name(n))
            test_btn.setStyleSheet("QPushButton { background-color: #2196F3; color: white; }")
            
            action_layout.addWidget(action_btn)
            action_layout.addWidget(usage_btn)
            action_layout.addWidget(test_btn)
            action_widget.setLayout(action_layout)
            self.tunnel_table.setCellWidget(row, 8, action_widget)
    
    def add_tunnel(self):
        """添加隧道"""
        dialog = TunnelEditDialog(self)
        if dialog.exec_() == QDialog.Accepted:
            try:
                config = dialog.get_tunnel_config()
                self.config_manager.add_tunnel(config)
                self.tunnel_manager.add_tunnel(config)
                self.refresh_tunnel_table()
                logger.log_tunnel_action("添加", config.name)
                QMessageBox.information(self, "成功", "隧道添加成功")
            except Exception as e:
                logger.log_tunnel_error(config.name, str(e))
                QMessageBox.critical(self, "错误", f"添加隧道失败: {e}")
    
    def edit_tunnel(self):
        """编辑隧道"""
        current_row = self.tunnel_table.currentRow()
        if current_row < 0:
            QMessageBox.warning(self, "警告", "请先选择要编辑的隧道")
            return
        
        tunnel_name = self.tunnel_table.item(current_row, 0).text()
        tunnel = self.tunnel_manager.get_tunnel(tunnel_name)
        
        if not tunnel:
            QMessageBox.warning(self, "警告", "找不到指定的隧道")
            return
        
        dialog = TunnelEditDialog(self, tunnel.config)
        if dialog.exec_() == QDialog.Accepted:
            try:
                new_config = dialog.get_tunnel_config()
                old_name = tunnel.config.name
                
                # 停止隧道
                tunnel.stop()
                
                # 更新配置
                self.config_manager.update_tunnel(old_name, new_config)
                self.tunnel_manager.remove_tunnel(old_name)
                self.tunnel_manager.add_tunnel(new_config)
                
                self.refresh_tunnel_table()
                logger.log_tunnel_action("编辑", new_config.name)
                QMessageBox.information(self, "成功", "隧道更新成功")
            except Exception as e:
                logger.log_tunnel_error(tunnel_name, str(e))
                QMessageBox.critical(self, "错误", f"更新隧道失败: {e}")
    
    def remove_tunnel(self):
        """删除隧道"""
        current_row = self.tunnel_table.currentRow()
        if current_row < 0:
            QMessageBox.warning(self, "警告", "请先选择要删除的隧道")
            return
        
        tunnel_name = self.tunnel_table.item(current_row, 0).text()
        
        reply = QMessageBox.question(
            self, "确认", f"确定要删除隧道 '{tunnel_name}' 吗？",
            QMessageBox.Yes | QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            try:
                self.tunnel_manager.stop_tunnel(tunnel_name)
                self.tunnel_manager.remove_tunnel(tunnel_name)
                self.config_manager.remove_tunnel(tunnel_name)
                self.refresh_tunnel_table()
                logger.log_tunnel_action("删除", tunnel_name)
                QMessageBox.information(self, "成功", "隧道删除成功")
            except Exception as e:
                logger.log_tunnel_error(tunnel_name, str(e))
                QMessageBox.critical(self, "错误", f"删除隧道失败: {e}")
    
    def start_tunnel(self):
        """启动选中的隧道"""
        current_row = self.tunnel_table.currentRow()
        if current_row < 0:
            QMessageBox.warning(self, "警告", "请先选择要启动的隧道")
            return
        
        tunnel_name = self.tunnel_table.item(current_row, 0).text()
        self.start_tunnel_by_name(tunnel_name)
    
    def start_tunnel_by_name(self, tunnel_name: str):
        """根据名称启动隧道"""
        try:
            success = self.tunnel_manager.start_tunnel(tunnel_name)
            if success:
                logger.log_tunnel_action("启动", tunnel_name)
                self.status_bar.showMessage(f"隧道 '{tunnel_name}' 启动成功", 3000)
            else:
                QMessageBox.warning(self, "警告", f"隧道 '{tunnel_name}' 启动失败")
        except Exception as e:
            logger.log_tunnel_error(tunnel_name, str(e))
            QMessageBox.critical(self, "错误", f"启动隧道失败: {e}")
    
    def stop_tunnel(self):
        """停止选中的隧道"""
        current_row = self.tunnel_table.currentRow()
        if current_row < 0:
            QMessageBox.warning(self, "警告", "请先选择要停止的隧道")
            return
        
        tunnel_name = self.tunnel_table.item(current_row, 0).text()
        self.stop_tunnel_by_name(tunnel_name)
    
    def stop_tunnel_by_name(self, tunnel_name: str):
        """根据名称停止隧道"""
        try:
            self.tunnel_manager.stop_tunnel(tunnel_name)
            logger.log_tunnel_action("停止", tunnel_name)
            self.status_bar.showMessage(f"隧道 '{tunnel_name}' 已停止", 3000)
        except Exception as e:
            logger.log_tunnel_error(tunnel_name, str(e))
            QMessageBox.critical(self, "错误", f"停止隧道失败: {e}")
    
    def start_all_tunnels(self):
        """启动所有隧道"""
        try:
            success_count = self.tunnel_manager.start_all()
            logger.log_config_action(f"批量启动隧道", f"成功启动 {success_count} 个隧道")
            self.status_bar.showMessage(f"成功启动 {success_count} 个隧道", 3000)
        except Exception as e:
            logger.error(f"批量启动隧道失败: {e}")
            QMessageBox.critical(self, "错误", f"批量启动隧道失败: {e}")
    
    def stop_all_tunnels(self):
        """停止所有隧道"""
        try:
            self.tunnel_manager.stop_all()
            logger.log_config_action("批量停止隧道")
            self.status_bar.showMessage("所有隧道已停止", 3000)
        except Exception as e:
            logger.error(f"批量停止隧道失败: {e}")
            QMessageBox.critical(self, "错误", f"批量停止隧道失败: {e}")
    
    def update_status(self):
        """更新状态"""
        self.refresh_tunnel_table()
    
    def on_tunnel_status_changed(self, tunnel_name: str, status: TunnelStatus, error_msg: str = ""):
        """隧道状态变更回调"""
        self.refresh_tunnel_table()
        
        if status == TunnelStatus.CONNECTED:
            self.status_bar.showMessage(f"隧道 '{tunnel_name}' 连接成功", 3000)
            self.log_message(f"✓ 隧道 '{tunnel_name}' 连接成功")
        elif status == TunnelStatus.CONNECTING:
            self.status_bar.showMessage(f"隧道 '{tunnel_name}' 连接中...", 2000)
            self.log_message(f"→ 隧道 '{tunnel_name}' 连接中...")
        elif status == TunnelStatus.STOPPED:
            self.status_bar.showMessage(f"隧道 '{tunnel_name}' 已停止", 3000)
            self.log_message(f"■ 隧道 '{tunnel_name}' 已停止")
        elif status == TunnelStatus.ERROR:
            error_display = error_msg[:50] + "..." if len(error_msg) > 50 else error_msg
            self.status_bar.showMessage(f"隧道 '{tunnel_name}' 连接失败: {error_display}", 5000)
            self.log_message(f"✗ 隧道 '{tunnel_name}' 连接失败: {error_msg}")
        elif status == TunnelStatus.PORT_OCCUPIED:
            self.status_bar.showMessage(f"隧道 '{tunnel_name}' 端口被占用", 5000)
            self.log_message(f"⚠ 隧道 '{tunnel_name}' 端口被占用")
            self.show_port_occupied_dialog(tunnel_name, error_msg)
    
    def show_port_occupied_dialog(self, tunnel_name: str, error_msg: str):
        """显示端口占用对话框"""
        dialog = QMessageBox(self)
        dialog.setWindowTitle("端口占用")
        dialog.setIcon(QMessageBox.Warning)
        dialog.setText(f"隧道 '{tunnel_name}' 端口被占用")
        dialog.setDetailedText(error_msg)
        
        # 添加自定义按钮
        change_port_btn = dialog.addButton("更换端口", QMessageBox.ActionRole)
        kill_process_btn = dialog.addButton("终止进程", QMessageBox.ActionRole)
        retry_btn = dialog.addButton("重试", QMessageBox.ActionRole)
        cancel_btn = dialog.addButton("取消", QMessageBox.RejectRole)
        
        dialog.exec_()
        
        clicked_button = dialog.clickedButton()
        
        if clicked_button == change_port_btn:
            self.change_tunnel_port(tunnel_name)
        elif clicked_button == kill_process_btn:
            self.kill_occupied_process(tunnel_name)
        elif clicked_button == retry_btn:
            self.retry_tunnel_start(tunnel_name)
    
    def change_tunnel_port(self, tunnel_name: str):
        """更换隧道端口"""
        tunnel = self.tunnel_manager.get_tunnel(tunnel_name)
        if not tunnel:
            return
        
        available_port = tunnel.find_available_port()
        if available_port > 0:
            # 更新配置
            old_config = tunnel.config
            new_config = TunnelConfig(
                name=old_config.name,
                ssh_host=old_config.ssh_host,
                ssh_port=old_config.ssh_port,
                ssh_username=old_config.ssh_username,
                ssh_password=old_config.ssh_password,
                ssh_key_file=old_config.ssh_key_file,
                local_host=old_config.local_host,
                local_port=available_port,
                remote_host=old_config.remote_host,
                remote_port=old_config.remote_port
            )
            
            # 更新配置管理器
            self.config_manager.update_tunnel(tunnel_name, new_config)
            self.tunnel_manager.remove_tunnel(tunnel_name)
            self.tunnel_manager.add_tunnel(new_config)
            
            self.refresh_tunnel_table()
            QMessageBox.information(self, "成功", f"端口已更改为: {available_port}")
            self.log_message(f"隧道 '{tunnel_name}' 端口更改为 {available_port}")
        else:
            QMessageBox.warning(self, "错误", "未找到可用端口")
    
    def kill_occupied_process(self, tunnel_name: str):
        """终止占用进程"""
        tunnel = self.tunnel_manager.get_tunnel(tunnel_name)
        if not tunnel:
            return
        
        port_info = tunnel.get_port_info()
        if not port_info or not port_info.is_occupied:
            return
        
        reply = QMessageBox.question(
            self, "确认终止进程",
            f"确定要终止进程 '{port_info.process_name}' (PID: {port_info.process_id}) 吗？",
            QMessageBox.Yes | QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            try:
                import subprocess
                import platform
                
                if platform.system() == "Windows":
                    subprocess.run(["taskkill", "/PID", str(port_info.process_id), "/F"], check=True)
                else:
                    subprocess.run(["kill", "-9", str(port_info.process_id)], check=True)
                
                QMessageBox.information(self, "成功", "进程已终止")
                self.log_message(f"已终止占用端口的进程: {port_info.process_name} (PID: {port_info.process_id})")
                
                # 等待一秒后重试启动
                QTimer.singleShot(1000, lambda: self.retry_tunnel_start(tunnel_name))
                
            except Exception as e:
                QMessageBox.critical(self, "错误", f"终止进程失败: {e}")
    
    def retry_tunnel_start(self, tunnel_name: str):
        """重试启动隧道"""
        self.log_message(f"重试启动隧道: {tunnel_name}")
        self.start_tunnel_by_name(tunnel_name)
    
    def show_tunnel_usage(self, tunnel_name: str, config: TunnelConfig):
        """显示隧道使用说明"""
        try:
            dialog = QDialog(self)
            dialog.setWindowTitle(f"隧道使用说明 - {tunnel_name}")
            dialog.resize(600, 500)
            
            layout = QVBoxLayout()
            
            # 创建文本显示区域
            usage_text = QTextEdit()
            usage_text.setReadOnly(True)
            
            # 生成使用说明内容
            usage_content = self.generate_tunnel_usage_text(tunnel_name, config)
            usage_text.setHtml(usage_content)
            
            # 复制按钮
            copy_btn = QPushButton("复制使用说明")
            copy_btn.clicked.connect(lambda: self.copy_usage_to_clipboard(usage_content))
            
            # 关闭按钮
            close_btn = QPushButton("关闭")
            close_btn.clicked.connect(dialog.accept)
            
            # 按钮布局
            button_layout = QHBoxLayout()
            button_layout.addStretch()
            button_layout.addWidget(copy_btn)
            button_layout.addWidget(close_btn)
            
            layout.addWidget(usage_text)
            layout.addLayout(button_layout)
            
            dialog.setLayout(layout)
            
            # 确保对话框正确显示和清理
            dialog.show()
            dialog.exec_()
            
            # 手动清理资源
            dialog.deleteLater()
            
        except Exception as e:
            logger.error(f"显示使用说明时发生错误: {e}")
            QMessageBox.critical(self, "错误", f"显示使用说明失败: {e}")
    
    def generate_tunnel_usage_text(self, tunnel_name: str, config: TunnelConfig) -> str:
        """生成隧道使用说明内容"""
        import socket
        
        # 获取本机IP地址
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("8.8.8.8", 80))
            local_ip = s.getsockname()[0]
            s.close()
        except Exception:
            local_ip = "127.0.0.1"
        
        # 判断隧道类型和服务类型
        if hasattr(config, 'tunnel_type') and config.tunnel_type == "socks5":
            tunnel_type = "SOCKS5代理"
            service_type = "SOCKS5代理服务"
        else:
            tunnel_type = "本地端口转发"
            service_type = self.detect_service_type(config.remote_port)
        
        html_content = f"""
        <h2>🚀 隧道使用说明</h2>
        
        <h3>基本信息</h3>
        <table border="1" style="border-collapse: collapse; width: 100%;">
            <tr style="background-color: #f2f2f2;">
                <th style="padding: 8px; text-align: left;">项目</th>
                <th style="padding: 8px; text-align: left;">值</th>
            </tr>
            <tr>
                <td style="padding: 8px;"><b>隧道名称</b></td>
                <td style="padding: 8px;">{tunnel_name}</td>
            </tr>
            <tr>
                <td style="padding: 8px;"><b>SSH服务器</b></td>
                <td style="padding: 8px;">{config.ssh_host}:{config.ssh_port}</td>
            </tr>
            <tr>
                <td style="padding: 8px;"><b>隧道类型</b></td>
                <td style="padding: 8px;">{tunnel_type}</td>
            </tr>
            <tr>
                <td style="padding: 8px;"><b>本地地址</b></td>
                <td style="padding: 8px;">{config.local_host}:{config.local_port}</td>
            </tr>"""
        
        # 如果不是SOCKS5代理，显示远程地址
        if not (hasattr(config, 'tunnel_type') and config.tunnel_type == "socks5"):
            html_content += f"""
            <tr>
                <td style="padding: 8px;"><b>远程地址</b></td>
                <td style="padding: 8px;">{config.remote_host}:{config.remote_port}</td>
            </tr>"""
        
        # 添加SOCKS5绑定地址信息
        if hasattr(config, 'tunnel_type') and config.tunnel_type == "socks5":
            bind_addr = getattr(config, 'socks5_bind_address', '127.0.0.1')
            html_content += f"""
            <tr>
                <td style="padding: 8px;"><b>绑定地址</b></td>
                <td style="padding: 8px;">{bind_addr}</td>
            </tr>"""
        
        html_content += f"""
            <tr>
                <td style="padding: 8px;"><b>服务类型</b></td>
                <td style="padding: 8px;">{service_type}</td>
            </tr>
        </table>
        
        <h3>🔗 连接方式</h3>
        <div style="background-color: #e8f4fd; padding: 15px; border-radius: 5px; margin: 10px 0;">
            <p><b>本地连接地址：</b></p>
            <code style="background-color: #f0f0f0; padding: 5px; border-radius: 3px;">
                {local_ip}:{config.local_port}
            </code>
            <p><i>提示：可以使用 localhost 或 127.0.0.1 代替 {local_ip}</i></p>
        </div>
        
        <h3>🛠️ 使用示例</h3>
        """
        
        # 根据服务类型添加具体使用示例
        if hasattr(config, 'tunnel_type') and config.tunnel_type == "socks5":
            # SOCKS5代理使用说明
            bind_addr = getattr(config, 'socks5_bind_address', '127.0.0.1')
            html_content += f"""
            <div style="background-color: #e8f4fd; padding: 15px; border-radius: 5px; margin: 10px 0;">
                <h4>🌐 SOCKS5代理配置</h4>
                <p><b>代理地址：</b> {bind_addr}:{config.local_port}</p>
                <p><b>代理类型：</b> SOCKS5</p>
                <p><b>认证方式：</b> 无需认证</p>
            </div>
            
            <div style="background-color: #fff3cd; padding: 15px; border-radius: 5px; margin: 10px 0;">
                <h4>🖥️ 系统代理设置</h4>
                
                <h5>Windows 设置：</h5>
                <pre style="background-color: #f8f9fa; padding: 10px; border-radius: 3px; overflow-x: auto;">
1. 打开 "设置" → "网络和Internet" → "代理"
2. 选择 "使用代理服务器"
3. 地址: {bind_addr}
4. 端口: {config.local_port}
5. 保存设置</pre>
                
                <h5>macOS 设置：</h5>
                <pre style="background-color: #f8f9fa; padding: 10px; border-radius: 3px; overflow-x: auto;">
1. 打开 "系统偏好设置" → "网络"
2. 选择当前网络连接 → "高级" → "代理"
3. 勾选 "SOCKS代理"
4. SOCKS代理服务器: {bind_addr}
5. 端口: {config.local_port}
6. 点击"好"保存</pre>
                
                <h5>Linux 设置（环境变量）：</h5>
                <pre style="background-color: #f8f9fa; padding: 10px; border-radius: 3px; overflow-x: auto;">
export http_proxy=socks5://{bind_addr}:{config.local_port}
export https_proxy=socks5://{bind_addr}:{config.local_port}
export all_proxy=socks5://{bind_addr}:{config.local_port}</pre>
            </div>
            
            <div style="background-color: #d4edda; padding: 15px; border-radius: 5px; margin: 10px 0;">
                <h4>🌍 浏览器配置</h4>
                
                <h5>Chrome/Edge：</h5>
                <pre style="background-color: #f8f9fa; padding: 10px; border-radius: 3px; overflow-x: auto;">
1. 右键点击浏览器快捷方式
2. 选择"属性"
3. 在"目标"字段末尾添加：
   --proxy-server=socks5://{bind_addr}:{config.local_port}</pre>
                
                <h5>Firefox：</h5>
                <pre style="background-color: #f8f9fa; padding: 10px; border-radius: 3px; overflow-x: auto;">
1. 打开 "设置" → "网络设置" → "设置"
2. 选择 "手动代理配置"
3. SOCKS主机: {bind_addr}
4. 端口: {config.local_port}
5. 选择 "SOCKS v5"</pre>
            </div>
            
            <div style="background-color: #fff3cd; padding: 15px; border-radius: 5px; margin: 10px 0;">
                <h4>⚙️ 应用程序代理配置</h4>
                
                <h5>Git：</h5>
                <pre style="background-color: #f8f9fa; padding: 10px; border-radius: 3px; overflow-x: auto;">
git config --global http.proxy socks5://{bind_addr}:{config.local_port}
git config --global https.proxy socks5://{bind_addr}:{config.local_port}</pre>
                
                <h5>curl：</h5>
                <pre style="background-color: #f8f9fa; padding: 10px; border-radius: 3px; overflow-x: auto;">
curl --socks5 {bind_addr}:{config.local_port} http://example.com</pre>
                
                <h5>SSH（通过SOCKS5）：</h5>
                <pre style="background-color: #f8f9fa; padding: 10px; border-radius: 3px; overflow-x: auto;">
ssh -o ProxyCommand="nc -X 5 -x {bind_addr}:{config.local_port} %h %p" user@target</pre>
            </div>
            
            <div style="background-color: #f8d7da; padding: 15px; border-radius: 5px; margin: 10px 0;">
                <h4>⚠️ SOCKS5代理注意事项</h4>
                <ul>
                    <li>SOCKS5代理可以转发所有TCP流量</li>
                    <li>不支持UDP流量转发</li>
                    <li>某些应用程序可能需要专门的SOCKS5支持</li>
                    <li>确保防火墙允许本地端口 {config.local_port} 的连接</li>
                    <li>代理服务器本身不提供加密，加密由SSH隧道保证</li>
                </ul>
            </div>
            """
            
        elif service_type == "MySQL数据库":
            html_content += f"""
            <div style="background-color: #fff3cd; padding: 15px; border-radius: 5px; margin: 10px 0;">
                <h4>MySQL连接命令：</h4>
                <pre style="background-color: #f8f9fa; padding: 10px; border-radius: 3px; overflow-x: auto;">
mysql -h {local_ip} -P {config.local_port} -u username -p</pre>
                
                <h4>Python连接示例：</h4>
                <pre style="background-color: #f8f9fa; padding: 10px; border-radius: 3px; overflow-x: auto;">
import pymysql

connection = pymysql.connect(
    host='{local_ip}',
    port={config.local_port},
    user='username',
    password='password',
    database='database_name'
)</pre>
                
                <h4>图形界面工具：</h4>
                <ul>
                    <li><b>Navicat:</b> 主机: {local_ip}, 端口: {config.local_port}</li>
                    <li><b>MySQL Workbench:</b> 主机名: {local_ip}, 端口: {config.local_port}</li>
                    <li><b>DBeaver:</b> 主机: {local_ip}, 端口: {config.local_port}</li>
                </ul>
            </div>
            """
            
        elif service_type == "Redis缓存":
            html_content += f"""
            <div style="background-color: #fff3cd; padding: 15px; border-radius: 5px; margin: 10px 0;">
                <h4>Redis连接命令：</h4>
                <pre style="background-color: #f8f9fa; padding: 10px; border-radius: 3px; overflow-x: auto;">
redis-cli -h {local_ip} -p {config.local_port}</pre>
                
                <h4>Python连接示例：</h4>
                <pre style="background-color: #f8f9fa; padding: 10px; border-radius: 3px; overflow-x: auto;">
import redis

r = redis.Redis(
    host='{local_ip}',
    port={config.local_port},
    decode_responses=True
)</pre>
                
                <h4>图形界面工具：</h4>
                <ul>
                    <li><b>Redis Desktop Manager:</b> 地址: {local_ip}:{config.local_port}</li>
                    <li><b>Another Redis Desktop Manager:</b> 地址: {local_ip}:{config.local_port}</li>
                </ul>
            </div>
            """
            
        elif service_type == "Web服务":
            html_content += f"""
            <div style="background-color: #fff3cd; padding: 15px; border-radius: 5px; margin: 10px 0;">
                <h4>浏览器访问：</h4>
                <pre style="background-color: #f8f9fa; padding: 10px; border-radius: 3px; overflow-x: auto;">
http://{local_ip}:{config.local_port}/
https://{local_ip}:{config.local_port}/</pre>
                
                <h4>cURL命令：</h4>
                <pre style="background-color: #f8f9fa; padding: 10px; border-radius: 3px; overflow-x: auto;">
curl http://{local_ip}:{config.local_port}/
curl -X POST http://{local_ip}:{config.local_port}/api</pre>
                
                <h4>前端代理配置：</h4>
                <pre style="background-color: #f8f9fa; padding: 10px; border-radius: 3px; overflow-x: auto;">
# Nginx配置示例
location /api/ {{
    proxy_pass http://{local_ip}:{config.local_port}/;
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
}}</pre>
            </div>
            """
            
        elif service_type == "SSH服务":
            html_content += f"""
            <div style="background-color: #fff3cd; padding: 15px; border-radius: 5px; margin: 10px 0;">
                <h4>SSH连接命令：</h4>
                <pre style="background-color: #f8f9fa; padding: 10px; border-radius: 3px; overflow-x: auto;">
ssh -p {config.local_port} username@{local_ip}</pre>
                
                <h4>SCP文件传输：</h4>
                <pre style="background-color: #f8f9fa; padding: 10px; border-radius: 3px; overflow-x: auto;">
# 上传文件
scp -P {config.local_port} local_file username@{local_ip}:/remote/path/

# 下载文件
scp -P {config.local_port} username@{local_ip}:/remote/file ./local/path/</pre>
                
                <h4>SFTP连接：</h4>
                <pre style="background-color: #f8f9fa; padding: 10px; border-radius: 3px; overflow-x: auto;">
sftp -P {config.local_port} username@{local_ip}</pre>
            </div>
            """
            
        else:
            html_content += f"""
            <div style="background-color: #fff3cd; padding: 15px; border-radius: 5px; margin: 10px 0;">
                <h4>通用连接方式：</h4>
                <pre style="background-color: #f8f9fa; padding: 10px; border-radius: 3px; overflow-x: auto;">
# telnet测试连接
telnet {local_ip} {config.local_port}

# nc测试连接
nc -zv {local_ip} {config.local_port}</pre>
                
                <h4>应用程序配置：</h4>
                <p>在您的应用程序中使用以下连接参数：</p>
                <ul>
                    <li>主机/服务器: {local_ip}</li>
                    <li>端口: {config.local_port}</li>
                    <li>协议: TCP</li>
                </ul>
            </div>
            """
        
        html_content += f"""
        <h3>⚠️ 注意事项</h3>
        <div style="background-color: #f8d7da; padding: 15px; border-radius: 5px; margin: 10px 0;">
            <ul>
                <li>确保隧道已经启动并处于<b>已连接</b>状态</li>
                <li>本地端口 {config.local_port} 不能被其他程序占用</li>
                <li>如果连接失败，请检查防火墙设置</li>
                <li>远程服务 {config.remote_host}:{config.remote_port} 必须正在运行</li>
                <li>使用完成后记得停止隧道以释放资源</li>
            </ul>
        </div>
        
        <h3>🔍 故障排除</h3>
        <div style="background-color: #d1ecf1; padding: 15px; border-radius: 5px; margin: 10px 0;">
            <h4>连接被拒绝：</h4>
            <ul>
                <li>检查隧道是否已启动</li>
                <li>确认本地端口是否正确</li>
                <li>检查防火墙设置</li>
            </ul>
            
            <h4>连接超时：</h4>
            <ul>
                <li>检查网络连接</li>
                <li>确认远程服务是否运行</li>
                <li>检查SSH服务器连接状态</li>
            </ul>
        </div>
        """
        
        return html_content
    
    def detect_service_type(self, port: int) -> str:
        """根据端口号检测服务类型"""
        common_ports = {
            22: "SSH服务",
            21: "FTP服务",
            23: "Telnet服务",
            25: "SMTP邮件",
            53: "DNS服务",
            80: "HTTP Web服务",
            110: "POP3邮件",
            143: "IMAP邮件",
            443: "HTTPS Web服务",
            993: "IMAPS邮件",
            995: "POP3S邮件",
            3306: "MySQL数据库",
            5432: "PostgreSQL数据库",
            6379: "Redis缓存",
            27017: "MongoDB数据库",
            8080: "Web服务(Tomcat/Jetty)",
            8443: "Web服务(HTTPS)",
            9200: "Elasticsearch",
            11211: "Memcached",
            1521: "Oracle数据库",
            1433: "SQL Server数据库",
            3389: "Windows远程桌面",
            5432: "PostgreSQL数据库",
            5984: "CouchDB",
            6379: "Redis缓存",
            7474: "Neo4j",
            8080: "Web服务",
            8983: "Solr",
            9000: "SonarQube",
            9092: "Kafka",
            9200: "Elasticsearch",
            15672: "RabbitMQ管理界面",
            27017: "MongoDB数据库"
        }
        
        return common_ports.get(port, f"自定义服务(端口{port})")
    
    def copy_usage_to_clipboard(self, content: str):
        """复制使用说明到剪贴板"""
        from PyQt5.QtWidgets import QApplication
        from PyQt5.QtCore import QMimeData
        from PyQt5.QtGui import QClipboard
        
        # 移除HTML标签，只保留纯文本
        import re
        plain_text = re.sub(r'<[^>]+>', '', content)
        plain_text = re.sub(r'\n\s*\n', '\n\n', plain_text).strip()
        
        clipboard = QApplication.clipboard()
        clipboard.setText(plain_text)
        
        QMessageBox.information(self, "复制成功", "使用说明已复制到剪贴板")
    
    def test_network(self):
        """测试网络连通性和延迟"""
        current_row = self.tunnel_table.currentRow()
        if current_row < 0:
            QMessageBox.warning(self, "警告", "请先选择要测试的隧道")
            return
        
        tunnel_name = self.tunnel_table.item(current_row, 0).text()
        self.test_tunnel_by_name(tunnel_name)
    
    def test_tunnel_by_name(self, tunnel_name: str):
        """根据名称测试隧道"""
        tunnel = self.tunnel_manager.get_tunnel(tunnel_name)
        
        if not tunnel:
            QMessageBox.warning(self, "警告", "找不到指定的隧道")
            return
        
        # 创建测试对话框
        dialog = QDialog(self)
        dialog.setWindowTitle(f"网络测试 - {tunnel_name}")
        dialog.resize(600, 500)
        
        layout = QVBoxLayout()
        
        # 测试结果显示区域
        result_text = QTextEdit()
        result_text.setReadOnly(True)
        result_text.setFont(QFont("Consolas", 9))
        
        # 测试按钮
        test_btn = QPushButton("开始测试")
        test_btn.clicked.connect(lambda: self.run_network_test(tunnel, result_text))
        
        # 关闭按钮
        close_btn = QPushButton("关闭")
        close_btn.clicked.connect(dialog.accept)
        
        # 按钮布局
        button_layout = QHBoxLayout()
        button_layout.addWidget(test_btn)
        button_layout.addStretch()
        button_layout.addWidget(close_btn)
        
        layout.addWidget(QLabel("网络连通性和延迟测试结果:"))
        layout.addWidget(result_text)
        layout.addLayout(button_layout)
        
        dialog.setLayout(layout)
        
        # 自动开始测试
        self.run_network_test(tunnel, result_text)
        
        dialog.exec_()
    
    def run_network_test(self, tunnel, result_text):
        """运行网络测试"""
        from .ssh_tunnel import NetworkTester
        import threading
        from PyQt5.QtCore import QTimer
        
        def test_worker():
            try:
                test_results = []
                test_results.append("开始网络测试...")
                test_results.append("=" * 50)
                
                config = tunnel.config
                
                # 1. 测试SSH连接
                test_results.append("1. 测试SSH连接...")
                if NetworkTester.test_connection(config.ssh_host, config.ssh_port):
                    test_results.append(f"   ✓ SSH服务器 {config.ssh_host}:{config.ssh_port} 连接正常")
                else:
                    test_results.append(f"   ✗ SSH服务器 {config.ssh_host}:{config.ssh_port} 连接失败")
                
                # 2. 测试网络延迟
                test_results.append("\n2. 测试网络延迟...")
                avg_latency, packet_loss = NetworkTester.ping(config.ssh_host)
                test_results.append(f"   平均延迟: {avg_latency:.2f}ms")
                test_results.append(f"   丢包率: {packet_loss:.1f}%")
                
                # 3. 测试本地端口
                test_results.append("\n3. 测试本地端口...")
                if NetworkTester.test_connection(config.local_host, config.local_port):
                    test_results.append(f"   ✓ 本地端口 {config.local_host}:{config.local_port} 正在监听")
                    
                    # 4. 如果是SOCKS5代理，测试SOCKS5功能
                    if config.tunnel_type == "socks5":
                        test_results.append("\n4. 测试SOCKS5代理功能...")
                        if self.test_socks5_proxy(config.local_host, config.local_port):
                            test_results.append("   ✓ SOCKS5代理功能正常")
                        else:
                            test_results.append("   ✗ SOCKS5代理功能异常")
                    
                    # 5. 测试HTTP连接（通过隧道）
                    test_results.append("\n5. 测试HTTP连接...")
                    if config.tunnel_type == "socks5":
                        # 测试通过SOCKS5代理的HTTP连接
                        test_urls = [
                            "http://httpbin.org/ip",
                            "http://www.google.com"
                        ]
                        for url in test_urls:
                            if self.test_http_through_socks5(config.local_host, config.local_port, url):
                                test_results.append(f"   ✓ {url} 连接成功")
                                break
                        else:
                            test_results.append("   ✗ HTTP连接测试失败")
                    else:
                        # 测试端口转发的连接
                        if NetworkTester.test_connection(config.local_host, config.local_port):
                            test_results.append(f"   ✓ 端口转发 {config.local_host}:{config.local_port} -> {config.remote_host}:{config.remote_port} 正常")
                        else:
                            test_results.append(f"   ✗ 端口转发连接失败")
                else:
                    test_results.append(f"   ✗ 本地端口 {config.local_host}:{config.local_port} 未监听")
                
                test_results.append("\n" + "=" * 50)
                test_results.append("测试完成")
                
                # 使用QTimer在主线程中安全地更新UI
                QTimer.singleShot(0, lambda: self.update_test_results(result_text, "\n".join(test_results)))
                
            except Exception as e:
                QTimer.singleShot(0, lambda: self.update_test_results(result_text, f"测试过程中发生错误: {e}"))
        
        # 在后台线程中运行测试
        test_thread = threading.Thread(target=test_worker, daemon=True)
        test_thread.start()
    
    def update_test_results(self, result_text, text):
        """在主线程中更新测试结果"""
        try:
            result_text.clear()
            result_text.append(text)
        except Exception as e:
            logger.error(f"更新UI失败: {e}")
    
    def test_socks5_proxy(self, host: str, port: int) -> bool:
        """测试SOCKS5代理功能"""
        try:
            import socket
            
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(5)
            sock.connect((host, port))
            
            # SOCKS5握手
            sock.send(b'\x05\x01\x00')
            response = sock.recv(2)
            
            if len(response) != 2 or response[0] != 5 or response[1] != 0:
                sock.close()
                return False
            
            # 发送CONNECT请求
            connect_request = b'\x05\x01\x00\x03\x0bwww.google.com\x00\x50'
            sock.send(connect_request)
            
            response = sock.recv(10)
            sock.close()
            
            return len(response) >= 2 and response[0] == 5 and response[1] == 0
            
        except Exception:
            return False
    
    def test_http_through_socks5(self, socks5_host: str, socks5_port: int, url: str) -> bool:
        """测试通过SOCKS5代理的HTTP连接"""
        try:
            import socket
            import urllib.request
            import urllib.error
            
            # 创建SOCKS5代理处理器
            proxy_handler = urllib.request.ProxyHandler({
                'http': f'socks5://{socks5_host}:{socks5_port}',
                'https': f'socks5://{socks5_host}:{socks5_port}'
            })
            
            opener = urllib.request.build_opener(proxy_handler)
            
            req = urllib.request.Request(url)
            response = opener.open(req, timeout=10)
            
            return response.status == 200
            
        except Exception:
            return False
    
    def log_message(self, message: str):
        """在日志页面显示消息"""
        # 这里可以添加日志显示逻辑
        pass
    
    def show_tunnel_usage(self, tunnel_name: str, config: TunnelConfig):
        """显示隧道使用说明"""
        dialog = QDialog(self)
        dialog.setWindowTitle(f"隧道使用说明 - {tunnel_name}")
        dialog.setMinimumSize(600, 500)
        dialog.setAttribute(Qt.WA_DeleteOnClose)  # 确保对话框关闭时被删除
        
        layout = QVBoxLayout()
        
        # 创建文本显示区域
        text_area = QTextEdit()
        text_area.setReadOnly(True)
        
        # 生成使用说明内容
        usage_text = self.generate_tunnel_usage_text(tunnel_name, config)
        text_area.setHtml(usage_text)
        
        # 复制按钮
        copy_btn = QPushButton("复制连接信息")
        copy_btn.clicked.connect(lambda: self.copy_tunnel_info(config))
        
        # 关闭按钮
        close_btn = QPushButton("关闭")
        close_btn.clicked.connect(dialog.accept)
        
        # 按钮布局
        button_layout = QHBoxLayout()
        button_layout.addWidget(copy_btn)
        button_layout.addStretch()
        button_layout.addWidget(close_btn)
        
        layout.addWidget(text_area)
        layout.addLayout(button_layout)
        
        dialog.setLayout(layout)
        
        # 使用exec_()并确保资源清理
        dialog.exec_()
        dialog.deleteLater()
    
    def generate_tunnel_usage_text(self, tunnel_name: str, config: TunnelConfig) -> str:
        """生成隧道使用说明文本"""
        html = f"""
        <h2>隧道使用说明 - {tunnel_name}</h2>
        
        <h3>📋 基本信息</h3>
        <table style="border-collapse: collapse; width: 100%;">
            <tr style="background-color: #f2f2f2;">
                <td style="border: 1px solid #ddd; padding: 8px; font-weight: bold;">隧道名称</td>
                <td style="border: 1px solid #ddd; padding: 8px;">{config.name}</td>
            </tr>
            <tr>
                <td style="border: 1px solid #ddd; padding: 8px; font-weight: bold;">SSH主机</td>
                <td style="border: 1px solid #ddd; padding: 8px;">{config.ssh_host}:{config.ssh_port}</td>
            </tr>
            <tr style="background-color: #f2f2f2;">
                <td style="border: 1px solid #ddd; padding: 8px; font-weight: bold;">本地地址</td>
                <td style="border: 1px solid #ddd; padding: 8px;">{config.local_host}:{config.local_port}</td>
            </tr>
            <tr>
                <td style="border: 1px solid #ddd; padding: 8px; font-weight: bold;">远程地址</td>
                <td style="border: 1px solid #ddd; padding: 8px;">{config.remote_host}:{config.remote_port}</td>
            </tr>
        </table>
        
        <h3>🔗 连接方式</h3>
        <p>通过SSH隧道，您可以使用以下方式连接到远程服务：</p>
        
        <div style="background-color: #f0f8ff; padding: 15px; border-left: 4px solid #007acc; margin: 10px 0;">
            <strong>本地连接地址：</strong><br>
            <code style="background-color: #f8f8f8; padding: 4px 8px; border-radius: 3px;">{config.local_host}:{config.local_port}</code>
        </div>
        
        <h3>💻 常用连接命令</h3>
        
        <h4>数据库连接</h4>
        <div style="background-color: #f9f9f9; padding: 10px; border-radius: 5px; margin: 5px 0;">
            <strong>MySQL:</strong><br>
            <code style="background-color: #f0f0f0; padding: 4px 8px;">mysql -h {config.local_host} -P {config.local_port} -u username -p</code>
        </div>
        
        <div style="background-color: #f9f9f9; padding: 10px; border-radius: 5px; margin: 5px 0;">
            <strong>PostgreSQL:</strong><br>
            <code style="background-color: #f0f0f0; padding: 4px 8px;">psql -h {config.local_host} -p {config.local_port} -U username -d database</code>
        </div>
        
        <div style="background-color: #f9f9f9; padding: 10px; border-radius: 5px; margin: 5px 0;">
            <strong>Redis:</strong><br>
            <code style="background-color: #f0f0f0; padding: 4px 8px;">redis-cli -h {config.local_host} -p {config.local_port}</code>
        </div>
        
        <h4>Web服务访问</h4>
        <div style="background-color: #f9f9f9; padding: 10px; border-radius: 5px; margin: 5px 0;">
            <strong>浏览器访问:</strong><br>
            <code style="background-color: #f0f0f0; padding: 4px 8px;">http://{config.local_host}:{config.local_port}</code>
        </div>
        
        <div style="background-color: #f9f9f9; padding: 10px; border-radius: 5px; margin: 5px 0;">
            <strong>curl命令:</strong><br>
            <code style="background-color: #f0f0f0; padding: 4px 8px;">curl http://{config.local_host}:{config.local_port}/api</code>
        </div>
        
        <h4>SSH连接</h4>
        <div style="background-color: #f9f9f9; padding: 10px; border-radius: 5px; margin: 5px 0;">
            <strong>通过隧道SSH:</strong><br>
            <code style="background-color: #f0f0f0; padding: 4px 8px;">ssh username@{config.local_host} -p {config.local_port}</code>
        </div>
        
        <h3>🔧 应用程序配置</h3>
        
        <h4>常见应用配置示例</h4>
        <div style="background-color: #fff3cd; padding: 15px; border-left: 4px solid #ffc107; margin: 10px 0;">
            <strong>数据库客户端配置:</strong><br>
            • 主机: {config.local_host}<br>
            • 端口: {config.local_port}<br>
            • 用户名: [远程服务用户名]<br>
            • 密码: [远程服务密码]
        </div>
        
        <div style="background-color: #fff3cd; padding: 15px; border-left: 4px solid #ffc107; margin: 10px 0;">
            <strong>API客户端配置:</strong><br>
            • 基础URL: http://{config.local_host}:{config.local_port}<br>
            • 端点: /api/v1/...<br>
            • 认证: 根据远程服务要求配置
        </div>
        
        <h3>⚠️ 注意事项</h3>
        <ul>
            <li>确保隧道已启动并处于<strong>已连接</strong>状态</li>
            <li>本地端口 {config.local_port} 不可被其他程序占用</li>
            <li>连接时使用的用户名和密码是<strong>远程服务</strong>的凭据，不是SSH凭据</li>
            <li>如果连接失败，请检查隧道状态和网络连接</li>
            <li>敏感操作请在确保安全的环境下进行</li>
        </ul>
        
        <h3>🛠️ 故障排除</h3>
        <div style="background-color: #f8d7da; padding: 15px; border-left: 4px solid #dc3545; margin: 10px 0;">
            <strong>连接被拒绝:</strong><br>
            • 检查隧道是否已启动<br>
            • 确认远程服务是否运行正常<br>
            • 验证端口和地址配置是否正确
        </div>
        
        <div style="background-color: #f8d7da; padding: 15px; border-left: 4px solid #dc3545; margin: 10px 0;">
            <strong>连接超时:</strong><br>
            • 检查网络连接<br>
            • 确认防火墙设置<br>
            • 验证SSH服务器连接状态
        </div>
        """
        
        return html
    
    def copy_tunnel_info(self, config: TunnelConfig):
        """复制隧道连接信息到剪贴板"""
        from PyQt5.QtWidgets import QApplication
        from PyQt5.QtCore import QMimeData
        from PyQt5.QtGui import QClipboard
        
        clipboard = QApplication.clipboard()
        
        # 生成复制文本
        copy_text = f"""隧道连接信息
================
隧道名称: {config.name}
本地地址: {config.local_host}:{config.local_port}
远程地址: {config.remote_host}:{config.remote_port}

常用连接命令:
- MySQL: mysql -h {config.local_host} -P {config.local_port} -u username -p
- PostgreSQL: psql -h {config.local_host} -p {config.local_port} -U username -d database
- Redis: redis-cli -h {config.local_host} -p {config.local_port}
- Web访问: http://{config.local_host}:{config.local_port}
"""
        
        clipboard.setText(copy_text)
        
        # 显示复制成功提示
        QMessageBox.information(self, "复制成功", "连接信息已复制到剪贴板")
    
    def show_about(self):
        """显示关于对话框"""
        QMessageBox.about(self, "关于", "SSH隧道管理器 v1.0.0\n\n一个简单易用的SSH端口隧道管理工具")
    
    def get_tunnel_speed_text(self, tunnel_name: str) -> str:
        """获取隧道速度显示文本"""
        if tunnel_name not in self.tunnel_speeds:
            return "--"
        
        speed_info = self.tunnel_speeds[tunnel_name]
        if speed_info["upload_speed"] > 0 or speed_info["download_speed"] > 0:
            upload = self.format_speed(speed_info["upload_speed"])
            download = self.format_speed(speed_info["download_speed"])
            return f"↑{upload} ↓{download}"
        else:
            return "--"
    
    def format_speed(self, speed_bps: float) -> str:
        """格式化速度显示"""
        if speed_bps < 1024:
            return f"{speed_bps:.0f}B/s"
        elif speed_bps < 1024 * 1024:
            return f"{speed_bps / 1024:.1f}KB/s"
        elif speed_bps < 1024 * 1024 * 1024:
            return f"{speed_bps / (1024 * 1024):.1f}MB/s"
        else:
            return f"{speed_bps / (1024 * 1024 * 1024):.1f}GB/s"
    
    def update_tunnel_speeds(self):
        """更新所有隧道的速度信息"""
        for tunnel_name, tunnel in self.tunnel_manager.tunnels.items():
            if tunnel.is_active():
                # 获取速度信息
                speed_info = self.measure_tunnel_speed(tunnel)
                self.tunnel_speeds[tunnel_name] = speed_info
            else:
                # 隧道未连接，清除速度信息
                if tunnel_name in self.tunnel_speeds:
                    self.tunnel_speeds[tunnel_name] = {
                        "upload_speed": 0,
                        "download_speed": 0,
                        "last_update": 0
                    }
        
        # 更新表格显示
        self.refresh_tunnel_table()
    
    def measure_tunnel_speed(self, tunnel) -> dict:
        """测量隧道速度"""
        try:
            import time
            import psutil
            
            # 初始化速度统计
            tunnel_key = tunnel.config.name
            
            if not hasattr(self, '_tunnel_stats'):
                self._tunnel_stats = {}
            
            if not hasattr(self, '_last_stats_time'):
                self._last_stats_time = {}
            
            # 获取当前网络统计
            net_io = psutil.net_io_counters()
            current_time = time.time()
            
            # 计算速度
            upload_speed = 0
            download_speed = 0
            
            if tunnel_key in self._last_stats_time:
                time_diff = current_time - self._last_stats_time[tunnel_key]
                if time_diff > 0:
                    last_net_io = self._tunnel_stats.get(tunnel_key, net_io)
                    
                    bytes_sent_diff = net_io.bytes_sent - last_net_io.bytes_sent
                    bytes_recv_diff = net_io.bytes_recv - last_net_io.bytes_recv
                    
                    upload_speed = max(0, bytes_sent_diff / time_diff)
                    download_speed = max(0, bytes_recv_diff / time_diff)
            
            # 保存当前统计
            self._tunnel_stats[tunnel_key] = net_io
            self._last_stats_time[tunnel_key] = current_time
            
            return {
                "upload_speed": upload_speed,
                "download_speed": download_speed,
                "last_update": current_time
            }
            
        except Exception as e:
            # 出错时返回0速度
            return {
                "upload_speed": 0,
                "download_speed": 0,
                "last_update": time.time()
            }
    
    def closeEvent(self, event):
        """关闭事件"""
        # 统计活跃隧道数量
        active_count = 0
        for tunnel in self.tunnel_manager.tunnels.values():
            if tunnel.is_active():
                active_count += 1
        
        message = "确定要退出吗？"
        if active_count > 0:
            message += f"\n当前有 {active_count} 个活跃隧道将被停止。"
        
        reply = QMessageBox.question(
            self, "确认退出", message,
            QMessageBox.Yes | QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            # 停止所有隧道
            self.tunnel_manager.stop_all()
            self.log_message("程序退出，所有隧道已停止")
            event.accept()
        else:
            event.ignore()


def main():
    # 设置Qt应用程序属性以解决OpenGL问题
    import os
    import sys
    from PyQt5.QtCore import Qt
    from PyQt5.QtWidgets import QApplication
    
    # 在创建QApplication之前设置这些属性
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    QApplication.setAttribute(Qt.AA_UseSoftwareOpenGL, True)
    
    # 设置软件渲染模式，避免OpenGL警告
    os.environ["QT_OPENGL"] = "software"
    os.environ["QT_XCB_FORCE_SOFTWARE_OPENGL"] = "1"
    os.environ["LIBGL_ALWAYS_SOFTWARE"] = "1"
    os.environ["QT_XCB_NO_MITSHM"] = "1"
    os.environ["QT_XCB_NO_XI2"] = "1"
    os.environ["QT_XCB_NO_XRANDR"] = "1"
    
    # 重定向stderr以过滤OpenGL警告
    import io
    
    class StderrFilter:
        def __init__(self):
            self.original_stderr = sys.stderr
            
        def write(self, text):
            # 过滤OpenGL相关的警告
            if any(keyword in text.lower() for keyword in [
                "qt.glx", "opengl", "glx", "fbconfig", "qglx",
                "failed to find", "matching", "surface format"
            ]):
                return  # 不输出这些警告
            else:
                self.original_stderr.write(text)
                
        def flush(self):
            self.original_stderr.flush()
    
    # 应用stderr过滤器
    sys.stderr = StderrFilter()
    
    # 创建应用程序实例
    app = QApplication(sys.argv)
    
    # 设置应用程序信息
    app.setApplicationName("SSH隧道管理器")
    app.setApplicationVersion("1.0.0")
    app.setOrganizationName("SSHProxy")
    
    # 设置桌面服务可用性，避免某些环境下的警告
    app.setDesktopSettingsAware(False)
    
    # 禁用一些可能导致警告的功能
    app.setAttribute(Qt.AA_DisableWindowContextHelpButton, True)
    app.setAttribute(Qt.AA_UseHighDpiPixmaps, True)
    app.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    app.setAttribute(Qt.AA_Use96Dpi, True)
    app.setAttribute(Qt.AA_DontCreateNativeWidgetSiblings, True)
    
    # 设置图形系统为软件渲染，避免段错误
    app.setAttribute(Qt.AA_ForceRasterWidgets, True)
    app.setAttribute(Qt.AA_UseSoftwareOpenGL, True)
    
    # 创建并显示主窗口
    window = MainWindow()
    window.show()
    
    # 运行应用程序
    sys.exit(app.exec_())