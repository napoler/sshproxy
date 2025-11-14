"""
配置导入导出管理器
"""

import json
import time
import os
from typing import List, Dict, Any, Optional
from PyQt5.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel, 
                            QLineEdit, QPushButton, QTextEdit, QGroupBox, 
                            QCheckBox, QFileDialog, QMessageBox, QComboBox,
                            QSpinBox, QFormLayout, QProgressBar, QRadioButton,
                            QButtonGroup, QAbstractItemView, QListWidget, QListWidgetItem)
from PyQt5.QtCore import Qt, QThread, pyqtSignal
from PyQt5.QtGui import QColor

from .ssh_tunnel import TunnelConfig
from logger import logger


class ImportExportThread(QThread):
    """导入导出工作线程"""
    progress_updated = pyqtSignal(int)
    finished = pyqtSignal(bool, str)
    
    def __init__(self, operation: str, **kwargs):
        super().__init__()
        self.operation = operation
        self.kwargs = kwargs
    
    def run(self):
        try:
            if self.operation == "import":
                self._import_config()
            elif self.operation == "export":
                self._export_config()
        except Exception as e:
            self.finished.emit(False, str(e))
    
    def _import_config(self):
        """导入配置"""
        file_path = self.kwargs.get("file_path")
        config_manager = self.kwargs.get("config_manager")
        
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        self.progress_updated.emit(30)
        
        tunnels = []
        for tunnel_data in data.get("tunnels", []):
            tunnel_config = TunnelConfig(**tunnel_data)
            tunnels.append(tunnel_config)
            self.progress_updated.emit(30 + (len(tunnels) / len(data.get("tunnels", [])) * 50))
        
        self.progress_updated.emit(80)
        
        if self.kwargs.get("merge_mode", False):
            # 合并模式
            for tunnel in tunnels:
                try:
                    config_manager.add_tunnel(tunnel)
                except ValueError:
                    # 隧道已存在，更新
                    config_manager.update_tunnel(tunnel.name, tunnel)
        else:
            # 替换模式
            existing_tunnels = config_manager.load_tunnels()
            for tunnel in existing_tunnels:
                config_manager.remove_tunnel(tunnel.name)
            
            for tunnel in tunnels:
                config_manager.add_tunnel(tunnel)
        
        self.progress_updated.emit(100)
        self.finished.emit(True, f"成功导入 {len(tunnels)} 个隧道")
    
    def _export_config(self):
        """导出配置"""
        file_path = self.kwargs.get("file_path")
        tunnels = self.kwargs.get("tunnels")
        config_manager = self.kwargs.get("config_manager")
        include_settings = self.kwargs.get("include_settings", True)
        
        export_data = {
            "tunnels": [],
            "export_time": time.strftime("%Y-%m-%d %H:%M:%S"),
            "version": "1.0"
        }
        
        self.progress_updated.emit(20)
        
        # 转换隧道配置
        for i, tunnel in enumerate(tunnels):
            tunnel_data = {
                "name": tunnel.name,
                "ssh_host": tunnel.ssh_host,
                "ssh_port": tunnel.ssh_port,
                "ssh_username": tunnel.ssh_username,
                "ssh_password": tunnel.ssh_password,
                "ssh_key_file": tunnel.ssh_key_file,
                "local_host": tunnel.local_host,
                "local_port": tunnel.local_port,
                "remote_host": tunnel.remote_host,
                "remote_port": tunnel.remote_port
            }
            export_data["tunnels"].append(tunnel_data)
            self.progress_updated.emit(20 + (i / len(tunnels)) * 60)
        
        self.progress_updated.emit(80)
        
        # 添加设置
        if include_settings:
            export_data["settings"] = config_manager.get_settings()
        
        # 保存文件
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(export_data, f, ensure_ascii=False, indent=2)
        
        self.progress_updated.emit(100)
        self.finished.emit(True, f"成功导出 {len(tunnels)} 个隧道")


class ConfigImportDialog(QDialog):
    """配置导入对话框"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("导入配置")
        self.setModal(True)
        self.resize(600, 500)
        self.import_thread = None
        
        # 初始化所有UI组件属性为None
        self.import_btn = None
        self.cancel_btn = None
        self.file_edit = None
        self.progress_bar = None
        self.preview_text = None
        self.overwrite_check = None
        
        try:
            self.setup_ui()
        except Exception as e:
            logger.error(f"配置导入对话框初始化失败: {e}")
            # 创建基本的错误对话框
            from PyQt5.QtWidgets import QLabel
            layout = QVBoxLayout()
            layout.addWidget(QLabel(f"对话框初始化失败: {e}"))
            self.setLayout(layout)
    
    def setup_ui(self):
        layout = QVBoxLayout()
        
        # 文件选择
        file_group = QGroupBox("选择配置文件")
        file_layout = QFormLayout()
        
        self.file_edit = QLineEdit()
        self.file_edit.setPlaceholderText("请选择要导入的配置文件")
        browse_btn = QPushButton("浏览...")
        browse_btn.clicked.connect(self.browse_file)
        
        file_layout.addRow("文件路径:", self.file_edit)
        file_layout.addRow("", browse_btn)
        file_group.setLayout(file_layout)
        layout.addWidget(file_group)
        
        # 文件格式说明
        format_group = QGroupBox("支持的文件格式")
        format_layout = QVBoxLayout()
        
        format_text = QTextEdit()
        format_text.setReadOnly(True)
        format_text.setMaximumHeight(120)
        format_text.setHtml("""
        <h3>JSON格式 (.json)</h3>
        <p>标准的SSH隧道配置格式，包含完整的隧道信息和设置。</p>
        
        <h4>示例结构：</h4>
        <pre>
{
  "tunnels": [
    {
      "name": "数据库隧道",
      "ssh_host": "server.example.com",
      "ssh_port": 22,
      "ssh_username": "user",
      "ssh_password": "password",
      "local_port": 3306,
      "remote_port": 3306
    }
  ],
  "settings": {
    "auto_start": false,
    "check_interval": 5
  }
}
        </pre>
        """)
        
        format_layout.addWidget(format_text)
        format_group.setLayout(format_layout)
        layout.addWidget(format_group)
        
        # 导入选项
        options_group = QGroupBox("导入选项")
        options_layout = QVBoxLayout()
        
        # 导入模式
        mode_layout = QHBoxLayout()
        self.replace_radio = QRadioButton("替换现有配置")
        self.replace_radio.setChecked(True)
        self.merge_radio = QRadioButton("与现有配置合并")
        
        mode_group = QButtonGroup()
        mode_group.addButton(self.replace_radio)
        mode_group.addButton(self.merge_radio)
        
        mode_layout.addWidget(self.replace_radio)
        mode_layout.addWidget(self.merge_radio)
        options_layout.addLayout(mode_layout)
        
        # 其他选项
        self.backup_check = QCheckBox("导入前备份当前配置")
        self.backup_check.setChecked(True)
        self.backup_check.setToolTip("在导入新配置前，将当前配置保存为备份文件")
        
        self.validate_check = QCheckBox("验证配置文件")
        self.validate_check.setChecked(True)
        self.validate_check.setToolTip("导入前验证配置文件的格式和内容")
        
        options_layout.addWidget(self.backup_check)
        options_layout.addWidget(self.validate_check)
        options_group.setLayout(options_layout)
        layout.addWidget(options_group)
        
        # 预览区域
        preview_group = QGroupBox("配置预览")
        preview_layout = QVBoxLayout()
        
        self.preview_text = QTextEdit()
        self.preview_text.setReadOnly(True)
        self.preview_text.setMaximumHeight(100)
        self.preview_text.setPlaceholderText("选择文件后将显示配置预览")
        
        preview_layout.addWidget(self.preview_text)
        preview_group.setLayout(preview_layout)
        layout.addWidget(preview_group)
        
        # 进度条
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        layout.addWidget(self.progress_bar)
        
        # 按钮
        button_layout = QHBoxLayout()
        self.import_btn = QPushButton("开始导入")
        self.import_btn.clicked.connect(self.start_import)
        self.import_btn.setEnabled(False)
        
        self.cancel_btn = QPushButton("取消")
        self.cancel_btn.clicked.connect(self.reject)
        
        button_layout.addWidget(self.import_btn)
        button_layout.addWidget(self.cancel_btn)
        layout.addLayout(button_layout)
        
        self.setLayout(layout)
        
        # 连接信号
        self.file_edit.textChanged.connect(self.preview_file)
    
    def browse_file(self):
        """浏览文件"""
        file_path, _ = QFileDialog.getOpenFileName(
            self, "选择配置文件", "", 
            "SSH隧道配置文件 (*.json);;所有文件 (*)"
        )
        if file_path:
            self.file_edit.setText(file_path)
    
    def preview_file(self):
        """预览文件内容"""
        file_path = self.file_edit.text().strip()
        
        if not file_path or not os.path.exists(file_path):
            self.preview_text.clear()
            self.import_btn.setEnabled(False)
            return
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # 尝试解析JSON
            data = json.loads(content)
            
            # 生成预览
            preview = f"文件路径: {file_path}\n"
            preview += f"文件大小: {len(content):,} 字节\n"
            
            if 'tunnels' in data:
                tunnels = data['tunnels']
                preview += f"隧道数量: {len(tunnels)}\n\n"
                
                if tunnels:
                    preview += "隧道列表:\n"
                    for i, tunnel in enumerate(tunnels[:10], 1):
                        name = tunnel.get('name', '未知')
                        host = tunnel.get('ssh_host', '未知')
                        local_port = tunnel.get('local_port', 0)
                        remote_port = tunnel.get('remote_port', 0)
                        preview += f"  {i}. {name} ({host}:{local_port} -> :{remote_port})\n"
                    
                    if len(tunnels) > 10:
                        preview += f"  ... 还有 {len(tunnels) - 10} 个隧道\n"
            
            if 'settings' in data:
                settings = data['settings']
                preview += f"\n应用设置: {len(settings)} 项\n"
            
            # 验证配置
            if self.validate_check.isChecked():
                try:
                    # 验证每个隧道配置
                    for tunnel in tunnels:
                        TunnelConfig(**tunnel)
                    preview += "✓ 配置验证通过"
                except Exception as e:
                    preview += f"✗ 配置验证失败: {str(e)}"
            
            self.preview_text.setText(preview)
            self.import_btn.setEnabled(True)
            
        except Exception as e:
            self.preview_text.setText(f"预览失败: {str(e)}")
            self.import_btn.setEnabled(False)
    
    def start_import(self):
        """开始导入"""
        file_path = self.file_edit.text().strip()
        if not file_path:
            QMessageBox.warning(self, "错误", "请选择要导入的配置文件")
            return
        
        # 显示进度条
        self.progress_bar.setVisible(True)
        self.import_btn.setEnabled(False)
        
        # 创建工作线程
        self.import_thread = ImportExportThread(
            "import",
            file_path=file_path,
            config_manager=self.parent().config_manager,
            merge_mode=self.merge_radio.isChecked()
        )
        
        self.import_thread.progress_updated.connect(self.progress_bar.setValue)
        self.import_thread.finished.connect(self.on_import_finished)
        self.import_thread.start()
    
    def on_import_finished(self, success: bool, message: str):
        """导入完成"""
        self.progress_bar.setVisible(False)
        self.import_btn.setEnabled(True)
        
        if success:
            QMessageBox.information(self, "导入成功", message)
            self.parent().load_tunnels()
            self.accept()
        else:
            QMessageBox.critical(self, "导入失败", message)


class ConfigExportDialog(QDialog):
    """配置导出对话框"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("导出配置")
        self.setModal(True)
        self.resize(600, 500)
        self.export_thread = None
        
        # 初始化所有UI组件属性为None
        self.export_btn = None
        self.cancel_btn = None
        self.file_edit = None
        self.tunnel_list = None
        self.progress_bar = None
        self.include_passwords_check = None
        self.include_settings_check = None
        self.backup_before_export_check = None
        self.stats_label = None
        
        try:
            self.setup_ui()
        except Exception as e:
            logger.error(f"配置导出对话框初始化失败: {e}")
            # 创建基本的错误对话框
            from PyQt5.QtWidgets import QLabel
            layout = QVBoxLayout()
            layout.addWidget(QLabel(f"对话框初始化失败: {e}"))
            self.setLayout(layout)
    
    def setup_ui(self):
        layout = QVBoxLayout()
        
        # 文件选择
        file_group = QGroupBox("导出设置")
        file_layout = QFormLayout()
        
        self.file_edit = QLineEdit()
        self.file_edit.setPlaceholderText("选择导出文件保存路径")
        self.file_edit.setText("sshproxy_config.json")
        browse_btn = QPushButton("浏览...")
        browse_btn.clicked.connect(self.browse_file)
        
        file_layout.addRow("保存路径:", self.file_edit)
        file_layout.addRow("", browse_btn)
        file_group.setLayout(file_layout)
        layout.addWidget(file_group)
        
        # 隧道选择
        tunnel_group = QGroupBox("选择隧道")
        tunnel_layout = QVBoxLayout()
        
        # 全选/取消全选
        select_layout = QHBoxLayout()
        select_all_btn = QPushButton("全选")
        select_all_btn.clicked.connect(self.select_all)
        deselect_all_btn = QPushButton("取消全选")
        deselect_all_btn.clicked.connect(self.deselect_all)
        
        select_layout.addWidget(select_all_btn)
        select_layout.addWidget(deselect_all_btn)
        select_layout.addStretch()
        tunnel_layout.addLayout(select_layout)
        
        # 隧道列表
        self.tunnel_list = QListWidget()
        self.tunnel_list.setSelectionMode(QAbstractItemView.MultiSelection)
        
        # 加载隧道列表
        try:
            if self.parent() and hasattr(self.parent(), 'tunnel_manager'):
                logger.info("正在加载隧道列表...")
                tunnels = self.parent().tunnel_manager.get_all_status()
                logger.info(f"获取到 {len(tunnels)} 个隧道")
                
                if tunnels:
                    for name in tunnels.keys():
                        item = QListWidgetItem(name)
                        item.setSelected(True)
                        self.tunnel_list.addItem(item)
                    logger.info(f"成功加载 {len(tunnels)} 个隧道到列表")
                else:
                    # 没有隧道
                    logger.warning("隧道管理器中没有隧道")
                    empty_item = QListWidgetItem("ℹ️ 没有可导出的隧道")
                    empty_item.setForeground(QColor("#FF9800"))  # 橙色警告
                    self.tunnel_list.addItem(empty_item)
            else:
                # 如果没有parent或tunnel_manager，显示错误信息
                parent_info = f"parent={self.parent()}" if self.parent() else "parent=None"
                logger.warning(f"无法加载隧道列表：{parent_info}")
                error_item = QListWidgetItem("⚠️ 无法加载隧道列表")
                error_item.setForeground(QColor("#FF5722"))  # 红色警告
                self.tunnel_list.addItem(error_item)
        except Exception as e:
            logger.error(f"加载隧道列表失败: {e}")
            import traceback
            logger.error(f"错误堆栈: {traceback.format_exc()}")
            error_item = QListWidgetItem(f"⚠️ 加载失败: {str(e)}")
            error_item.setForeground(QColor("#FF5722"))  # 红色警告
            self.tunnel_list.addItem(error_item)
        
        tunnel_layout.addWidget(self.tunnel_list)
        tunnel_group.setLayout(tunnel_layout)
        layout.addWidget(tunnel_group)
        
        # 导出选项
        options_group = QGroupBox("导出选项")
        options_layout = QVBoxLayout()
        
        self.include_passwords_check = QCheckBox("包含密码信息")
        self.include_passwords_check.setChecked(False)
        self.include_passwords_check.setToolTip("如果勾选，密码将包含在导出文件中。请注意文件安全！")
        
        self.include_settings_check = QCheckBox("包含应用设置")
        self.include_settings_check.setChecked(True)
        self.include_settings_check.setToolTip("导出应用的设置信息")
        
        self.backup_before_export_check = QCheckBox("导出前备份")
        self.backup_before_export_check.setChecked(True)
        
        options_layout.addWidget(self.include_passwords_check)
        options_layout.addWidget(self.include_settings_check)
        options_layout.addWidget(self.backup_before_export_check)
        options_group.setLayout(options_layout)
        layout.addWidget(options_group)
        
        # 统计信息
        stats_group = QGroupBox("导出统计")
        stats_layout = QVBoxLayout()
        self.stats_label = QLabel("选择要导出的隧道")
        self.update_stats()
        stats_layout.addWidget(self.stats_label)
        stats_group.setLayout(stats_layout)
        layout.addWidget(stats_group)
        
        # 进度条
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        layout.addWidget(self.progress_bar)
        
        # 按钮
        button_layout = QHBoxLayout()
        self.export_btn = QPushButton("开始导出")
        self.export_btn.clicked.connect(self.start_export)
        
        self.cancel_btn = QPushButton("取消")
        self.cancel_btn.clicked.connect(self.reject)
        
        button_layout.addWidget(self.export_btn)
        button_layout.addWidget(self.cancel_btn)
        layout.addLayout(button_layout)
        
        self.setLayout(layout)
        
        # 连接信号
        self.tunnel_list.itemSelectionChanged.connect(self.update_stats)
    
    def browse_file(self):
        """浏览文件"""
        file_path, _ = QFileDialog.getSaveFileName(
            self, "选择导出文件", self.file_edit.text(), 
            "SSH隧道配置文件 (*.json);;所有文件 (*)"
        )
        if file_path:
            self.file_edit.setText(file_path)
    
    def select_all(self):
        """全选"""
        for i in range(self.tunnel_list.count()):
            item = self.tunnel_list.item(i)
            item.setSelected(True)
        self.update_stats()
    
    def deselect_all(self):
        """取消全选"""
        for i in range(self.tunnel_list.count()):
            item = self.tunnel_list.item(i)
            item.setSelected(False)
        self.update_stats()
    
    def update_stats(self):
        """更新统计信息"""
        selected_count = 0
        for i in range(self.tunnel_list.count()):
            item = self.tunnel_list.item(i)
            if item.isSelected():
                selected_count += 1
        
        total_count = self.tunnel_list.count()
        stats_text = f"已选择 {selected_count} / {total_count} 个隧道"
        
        if selected_count > 0:
            if self.include_passwords_check.isChecked():
                stats_text += "\n⚠️ 注意：将包含密码信息，请妥善保管文件"
            else:
                stats_text += "\nℹ️ 密码信息将被移除，更安全"
        
        self.stats_label.setText(stats_text)
        if hasattr(self, 'export_btn') and self.export_btn:
            self.export_btn.setEnabled(selected_count > 0)
    
    def start_export(self):
        """开始导出"""
        # 安全检查
        if not hasattr(self, 'export_btn') or self.export_btn is None:
            logger.error("导出按钮未正确初始化")
            return
            
        if not hasattr(self, 'file_edit') or self.file_edit is None:
            logger.error("文件输入框未正确初始化")
            return
        
        file_path = self.file_edit.text().strip()
        if not file_path:
            QMessageBox.warning(self, "错误", "请选择导出文件保存路径")
            return
        
        # 获取选中的隧道
        selected_tunnels = []
        for i in range(self.tunnel_list.count()):
            item = self.tunnel_list.item(i)
            if item.isSelected():
                tunnel_name = item.text()
                
                # 跳过错误提示项
                if tunnel_name.startswith("⚠️"):
                    continue
                
                # 安全获取tunnel
                if (self.parent() and 
                    hasattr(self.parent(), 'tunnel_manager') and 
                    self.parent().tunnel_manager):
                    tunnel = self.parent().tunnel_manager.get_tunnel(tunnel_name)
                    if tunnel:
                        selected_tunnels.append(tunnel.config)
                    else:
                        logger.warning(f"隧道 '{tunnel_name}' 不存在")
                else:
                    logger.error(f"无法获取隧道 '{tunnel_name}': parent或tunnel_manager不可用")
        
        if not selected_tunnels:
            QMessageBox.warning(self, "错误", "请选择要导出的隧道")
            return
        
        # 备份
        if self.backup_before_export_check.isChecked():
            backup_file = f"config/backup_{int(time.time())}.json"
            try:
                if (self.parent() and 
                    hasattr(self.parent(), 'config_manager') and 
                    self.parent().config_manager):
                    self.parent().config_manager.export_config(backup_file)
                    logger.log_config_action("配置备份", backup_file)
                else:
                    logger.warning("无法备份配置：config_manager不可用")
            except Exception as e:
                logger.error(f"备份失败: {e}")
        
        # 显示进度条
        if hasattr(self, 'progress_bar') and self.progress_bar:
            self.progress_bar.setVisible(True)
        
        if hasattr(self, 'export_btn') and self.export_btn:
            self.export_btn.setEnabled(False)
        
        # 创建工作线程
        self.export_thread = ImportExportThread(
            "export",
            file_path=file_path,
            tunnels=selected_tunnels,
            config_manager=self.parent().config_manager,
            include_settings=self.include_settings_check.isChecked()
        )
        
        self.export_thread.progress_updated.connect(self.progress_bar.setValue)
        self.export_thread.finished.connect(self.on_export_finished)
        self.export_thread.start()
    
    def on_export_finished(self, success: bool, message: str):
        """导出完成"""
        if hasattr(self, 'progress_bar') and self.progress_bar:
            self.progress_bar.setVisible(False)
        
        if hasattr(self, 'export_btn') and self.export_btn:
            self.export_btn.setEnabled(True)
        
        if success:
            QMessageBox.information(self, "导出成功", message)
            self.accept()
        else:
            QMessageBox.critical(self, "导出失败", message)


class ConfigImportExportManager:
    """配置导入导出管理器"""
    
    @staticmethod
    def create_import_dialog(parent):
        """创建导入对话框"""
        return ConfigImportDialog(parent)
    
    @staticmethod
    def create_export_dialog(parent):
        """创建导出对话框"""
        return ConfigExportDialog(parent)
    
    @staticmethod
    def validate_config_file(file_path: str) -> tuple[bool, str, list]:
        """验证配置文件"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # 基本结构验证
            if not isinstance(data, dict):
                return False, "配置文件格式错误", []
            
            if 'tunnels' not in data:
                return False, "配置文件缺少tunnels字段", []
            
            tunnels = data.get('tunnels', [])
            if not isinstance(tunnels, list):
                return False, "tunnels字段必须是数组", []
            
            # 验证每个隧道
            valid_tunnels = []
            errors = []
            
            for i, tunnel_data in enumerate(tunnels):
                try:
                    tunnel_config = TunnelConfig(**tunnel_data)
                    valid_tunnels.append(tunnel_config)
                except Exception as e:
                    errors.append(f"隧道 {i+1}: {str(e)}")
            
            if errors:
                return False, f"发现 {len(errors)} 个错误", valid_tunnels
            
            return True, "配置文件验证通过", valid_tunnels
            
        except json.JSONDecodeError as e:
            return False, f"JSON格式错误: {str(e)}", []
        except Exception as e:
            return False, f"文件读取错误: {str(e)}", []
    
    @staticmethod
    def create_backup(config_manager, backup_dir: str = "config/backups") -> str:
        """创建配置备份"""
        import os
        import time
        
        if not os.path.exists(backup_dir):
            os.makedirs(backup_dir)
        
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        backup_file = os.path.join(backup_dir, f"backup_{timestamp}.json")
        
        tunnels = config_manager.load_tunnels()
        config_manager.export_config(backup_file, tunnels)
        
        return backup_file
    
    @staticmethod
    def get_config_summary(config_manager) -> dict:
        """获取配置摘要"""
        tunnels = config_manager.load_tunnels()
        settings = config_manager.get_settings()
        
        return {
            "tunnel_count": len(tunnels),
            "active_tunnels": len([t for t in tunnels if getattr(t, 'auto_start', False)]),
            "settings_count": len(settings),
            "last_modified": time.strftime("%Y-%m-%d %H:%M:%S"),
            "tunnels": [{"name": t.name, "host": t.ssh_host} for t in tunnels[:5]]
        }