import json
import os
from typing import Dict, List, Optional, Any
from .ssh_tunnel import TunnelConfig, TunnelManager


class ConfigManager:
    def __init__(self, config_file: str = None):
        if config_file is None:
            # 自动检测配置文件位置
            config_dir = os.environ.get("SSHPROXY_CONFIG_DIR")
            if config_dir:
                self.config_file = os.path.join(config_dir, "tunnels.json")
            else:
                # 开发环境，使用相对路径
                self.config_file = "config/tunnels.json"
        else:
            self.config_file = config_file
        
        self.config_dir = os.path.dirname(self.config_file)
        self.ensure_config_dir()
        
    def ensure_config_dir(self):
        """确保配置目录存在，并在权限不足时提供备选方案"""
        if os.path.exists(self.config_dir):
            return

        try:
            os.makedirs(self.config_dir, exist_ok=True)
        except PermissionError:
            from PyQt5.QtWidgets import QMessageBox, QApplication
            import sys

            app = QApplication.instance() or QApplication(sys.argv)

            user_config_dir = os.path.expanduser("~/.sshproxy")
            reply = QMessageBox.warning(
                None,
                "权限错误",
                f"无法在默认位置创建配置目录：\n{self.config_dir}\n\n"
                f"是否同意在用户主目录下创建备用配置目录？\n{user_config_dir}",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.Yes
            )

            if reply == QMessageBox.Yes:
                try:
                    os.makedirs(user_config_dir, exist_ok=True)
                    self.config_file = os.path.join(user_config_dir, "tunnels.json")
                    self.config_dir = user_config_dir
                    QMessageBox.information(None, "成功", f"配置目录已创建于：\n{user_config_dir}")
                except Exception as e:
                    QMessageBox.critical(None, "创建失败", f"无法创建备用配置目录：\n{e}")
                    sys.exit(1)
            else:
                QMessageBox.critical(None, "错误", "配置目录无法创建，程序将退出。")
                sys.exit(1)
    
    def load_config(self) -> Dict[str, Any]:
        """加载配置文件"""
        try:
            if os.path.exists(self.config_file):
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            else:
                return self.get_default_config()
        except Exception as e:
            print(f"加载配置失败: {e}")
            return self.get_default_config()
    
    def get_default_config(self) -> Dict[str, Any]:
        """获取默认配置"""
        return {
            "tunnels": [],
            "settings": {
                "auto_start": False,
                "minimize_to_tray": True,
                "check_interval": 5,
                "window_width": 800,
                "window_height": 600
            }
        }
    
    def save_config(self, config: Dict[str, Any]) -> bool:
        """保存配置文件"""
        try:
            self.ensure_config_dir()
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(config, f, ensure_ascii=False, indent=2)
            return True
        except Exception as e:
            print(f"保存配置失败: {e}")
            return False
    
    def get_settings(self) -> Dict[str, Any]:
        """获取应用设置"""
        config = self.load_config()
        return config.get("settings", {})
    
    def save_settings(self, settings: Dict[str, Any]) -> bool:
        """保存应用设置"""
        config = self.load_config()
        config["settings"] = settings
        return self.save_config(config)
    
    def load_tunnels(self) -> List[TunnelConfig]:
        """加载隧道配置"""
        config = self.load_config()
        tunnels = []
        
        for tunnel_data in config.get("tunnels", []):
            try:
                # 设置默认值以兼容旧配置
                tunnel_data.setdefault("tunnel_type", "local")
                tunnel_data.setdefault("socks5_bind_address", "127.0.0.1")
                tunnel_data.setdefault("auto_start", False)
                
                tunnel_config = TunnelConfig(**tunnel_data)
                tunnels.append(tunnel_config)
            except Exception as e:
                print(f"加载隧道配置失败: {tunnel_data.get('name', '未知')}, 错误: {e}")
        
        return tunnels
    
    def save_tunnels(self, tunnels: List[TunnelConfig]) -> bool:
        """保存隧道配置"""
        config = self.load_config()
        
        tunnels_data = []
        for tunnel in tunnels:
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
                "remote_port": tunnel.remote_port,
                "auto_start": tunnel.auto_start
            }
            
            # 添加SOCKS5相关字段
            if hasattr(tunnel, 'tunnel_type'):
                tunnel_data["tunnel_type"] = tunnel.tunnel_type
            if hasattr(tunnel, 'socks5_bind_address'):
                tunnel_data["socks5_bind_address"] = tunnel.socks5_bind_address
                
            tunnels_data.append(tunnel_data)
        
        config["tunnels"] = tunnels_data
        return self.save_config(config)
    
    def add_tunnel_to_group(self, tunnel_name: str):
        """添加隧道到组"""
        if tunnel_name not in self.tunnels:
            self.tunnels.append(tunnel_name)
    
    def remove_tunnel_from_group(self, tunnel_name: str):
        """从组中移除隧道"""
        if tunnel_name in self.tunnels:
            self.tunnels.remove(tunnel_name)
    
    
    
    def export_config(self, export_file: str, tunnels: List[TunnelConfig]) -> bool:
        """导出配置到指定文件"""
        try:
            export_data = {
                "tunnels": [],
                "export_time": "",
                "version": "1.0"
            }
            
            for tunnel in tunnels:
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
            
            with open(export_file, 'w', encoding='utf-8') as f:
                json.dump(export_data, f, ensure_ascii=False, indent=2)
            
            return True
        except Exception as e:
            print(f"导出配置失败: {e}")
            return False
    
    def import_config(self, import_file: str) -> List[TunnelConfig]:
        """从指定文件导入配置"""
        try:
            with open(import_file, 'r', encoding='utf-8') as f:
                import_data = json.load(f)
            
            tunnels = []
            for tunnel_data in import_data.get("tunnels", []):
                try:
                    tunnel_config = TunnelConfig(**tunnel_data)
                    tunnels.append(tunnel_config)
                except Exception as e:
                    print(f"导入隧道配置失败: {tunnel_data.get('name', '未知')}, 错误: {e}")
            
            return tunnels
        except Exception as e:
            print(f"导入配置失败: {e}")
            return []


class TunnelGroup:
    """隧道组管理"""
    def __init__(self, name: str):
        self.name = name
        self.tunnels: List[str] = []  # 隧道名称列表
    
    def add_tunnel(self, tunnel_name: str):
        if tunnel_name not in self.tunnels:
            self.tunnels.append(tunnel_name)
    
    def remove_tunnel(self, tunnel_name: str):
        if tunnel_name in self.tunnels:
            self.tunnels.remove(tunnel_name)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "tunnels": self.tunnels
        }


class MultiTunnelManager(TunnelManager):
    """多隧道管理器，扩展基础隧道管理器"""
    
    def __init__(self):
        super().__init__()
        self.config_manager = ConfigManager()
        self.groups: Dict[str, TunnelGroup] = {}
        self.load_tunnels_from_config()
        self.load_groups_from_config()
    
    def load_tunnels_from_config(self):
        """从配置文件加载隧道"""
        tunnel_configs = self.config_manager.load_tunnels()
        for config in tunnel_configs:
            self.add_tunnel(config)
    
    def save_tunnels_to_config(self):
        """保存隧道到配置文件"""
        tunnel_configs = []
        for tunnel in self.tunnels.values():
            tunnel_configs.append(tunnel.config)
        self.config_manager.save_tunnels(tunnel_configs)
    
    def load_groups_from_config(self):
        """从配置文件加载隧道组"""
        config = self.config_manager.load_config()
        groups_data = config.get("groups", {})
        
        for group_name, group_data in groups_data.items():
            group = TunnelGroup(group_name)
            group.tunnels = group_data.get("tunnels", [])
            self.groups[group_name] = group
    
    def save_groups_to_config(self):
        """保存隧道组到配置文件"""
        config = self.config_manager.load_config()
        groups_data = {}
        
        for group_name, group in self.groups.items():
            groups_data[group_name] = group.to_dict()
        
        config["groups"] = groups_data
        self.config_manager.save_config(config)
    
    def create_group(self, name: str) -> bool:
        """创建隧道组"""
        if name in self.groups:
            return False
        
        self.groups[name] = TunnelGroup(name)
        self.save_groups_to_config()
        return True
    
    def delete_group(self, name: str) -> bool:
        """删除隧道组"""
        if name not in self.groups:
            return False
        
        del self.groups[name]
        self.save_groups_to_config()
        return True
    
    def add_tunnel_to_group(self, tunnel_name: str, group_name: str) -> bool:
        """添加隧道到组"""
        if group_name not in self.groups or tunnel_name not in self.tunnels:
            return False
        
        self.groups[group_name].add_tunnel(tunnel_name)
        self.save_groups_to_config()
        return True
    
    def remove_tunnel_from_group(self, tunnel_name: str, group_name: str) -> bool:
        """从组中移除隧道"""
        if group_name not in self.groups:
            return False
        
        self.groups[group_name].remove_tunnel(tunnel_name)
        self.save_groups_to_config()
        return True
    
    def start_group(self, group_name: str) -> int:
        """启动组内所有隧道"""
        if group_name not in self.groups:
            return 0
        
        group = self.groups[group_name]
        success_count = 0
        
        for tunnel_name in group.tunnels:
            if self.start_tunnel(tunnel_name):
                success_count += 1
        
        return success_count
    
    def stop_group(self, group_name: str) -> int:
        """停止组内所有隧道"""
        if group_name not in self.groups:
            return 0
        
        group = self.groups[group_name]
        success_count = 0
        
        for tunnel_name in group.tunnels:
            if self.stop_tunnel(tunnel_name):
                success_count += 1
        
        return success_count
    
    def get_group_status(self, group_name: str) -> Optional[Dict[str, dict]]:
        """获取组内隧道状态"""
        if group_name not in self.groups:
            return None
        
        group = self.groups[group_name]
        status = {}
        
        for tunnel_name in group.tunnels:
            if tunnel_name in self.tunnels:
                tunnel = self.tunnels[tunnel_name]
                status[tunnel_name] = {
                    "status": tunnel.status.value,
                    "config": tunnel.config,
                    "error": tunnel.error_message
                }
        
        return status
    
    def get_all_groups(self) -> Dict[str, Dict[str, Any]]:
        """获取所有组信息"""
        groups_info = {}
        
        for group_name, group in self.groups.items():
            groups_info[group_name] = {
                "name": group.name,
                "tunnels": group.tunnels,
                "status": self.get_group_status(group_name)
            }
        
        return groups_info