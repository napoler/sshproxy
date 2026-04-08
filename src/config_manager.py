import json
import logging
import os
from typing import Dict, List, Optional, Any, TYPE_CHECKING
from .ssh_tunnel import TunnelConfig, TunnelManager

logger = logging.getLogger('sshproxy.config')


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
        """确保配置目录存在"""
        if not os.path.exists(self.config_dir):
            try:
                os.makedirs(self.config_dir, exist_ok=True)
            except PermissionError as e:
                # 如果没有权限创建目录，尝试使用用户目录
                import tempfile
                user_config_dir = os.path.expanduser("~/.sshproxy")
                os.makedirs(user_config_dir, exist_ok=True)
                self.config_file = os.path.join(user_config_dir, "tunnels.json")
                self.config_dir = user_config_dir
                logger.warning(f"无法创建系统配置目录，使用用户目录: {user_config_dir}")
    
    def load_config(self) -> Dict[str, Any]:
        """加载配置文件"""
        try:
            if os.path.exists(self.config_file):
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            else:
                return self.get_default_config()
        except Exception as e:
            logger.error(f"加载配置失败: {e}")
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
            logger.error(f"保存配置失败: {e}")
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
                
                tunnel_config = TunnelConfig(**tunnel_data)
                tunnels.append(tunnel_config)
            except Exception as e:
                logger.error(f"加载隧道配置失败: {tunnel_data.get('name', '未知')}, 错误: {e}")
        
        return tunnels
    
    def save_tunnels(self, tunnels: List[TunnelConfig]) -> bool:
        """保存隧道配置"""
        config = self.load_config()

        tunnels_data = []
        for tunnel in tunnels:
            tunnel_data = {
                # 基础连接信息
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
                # 隧道类型和绑定
                "tunnel_type": tunnel.tunnel_type,
                "socks5_bind_address": tunnel.socks5_bind_address,
                # SOCKS5认证
                "socks5_auth_enabled": tunnel.socks5_auth_enabled,
                "socks5_username": tunnel.socks5_username,
                "socks5_password": tunnel.socks5_password,
                # HTTP代理
                "http_proxy_port": tunnel.http_proxy_port,
                "http_auth_enabled": tunnel.http_auth_enabled,
                "http_username": tunnel.http_username,
                "http_password": tunnel.http_password,
                # 连接配置
                "max_connections": tunnel.max_connections,
                "auto_start": tunnel.auto_start,
                "auto_reconnect": tunnel.auto_reconnect,
                "reconnect_max_retries": tunnel.reconnect_max_retries,
                "reconnect_base_delay": tunnel.reconnect_base_delay,
                "reconnect_max_delay": tunnel.reconnect_max_delay,
                # 超时配置
                "ssh_timeout": tunnel.ssh_timeout,
                "ssh_banner_timeout": tunnel.ssh_banner_timeout,
                "ssh_auth_timeout": tunnel.ssh_auth_timeout,
                "socket_timeout": tunnel.socket_timeout,
                "keepalive_interval": tunnel.keepalive_interval,
                "health_check_interval": tunnel.health_check_interval,
                # 高可用配置
                "ha_mode": tunnel.ha_mode,
                "ha_group_id": tunnel.ha_group_id,
                "ha_priority": tunnel.ha_priority,
                "ha_health_check_type": tunnel.ha_health_check_type,
                "ha_health_check_url": tunnel.ha_health_check_url,
                "ha_failover_threshold": tunnel.ha_failover_threshold,
                "ha_recovery_threshold": tunnel.ha_recovery_threshold,
                "ha_bind_local_address": tunnel.ha_bind_local_address,
            }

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
            logger.error(f"导出配置失败: {e}")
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
                    logger.error(f"导入隧道配置失败: {tunnel_data.get('name', '未知')}, 错误: {e}")
            
            return tunnels
        except Exception as e:
            logger.error(f"导入配置失败: {e}")
            return []


class DefaultConfigGenerator:
    """示例配置生成器 - 首次启动时生成示例配置"""

    # Docker环境默认配置
    DOCKER_DEFAULT_TUNNELS = [
        {
            "name": "示例-SOCKS5代理",
            "ssh_host": "your-ssh-server.com",
            "ssh_port": 22,
            "ssh_username": "your-username",
            "ssh_password": "",
            "ssh_key_file": "",
            "local_host": "0.0.0.0",
            "local_port": 1080,
            "remote_host": "127.0.0.1",
            "remote_port": 80,
            "tunnel_type": "socks5",
            "socks5_bind_address": "0.0.0.0",
            "socks5_auth_enabled": False,
            "socks5_username": "",
            "socks5_password": "",
            "max_connections": 5,
            "auto_reconnect": True,
            "reconnect_max_retries": 10,
            "reconnect_base_delay": 1.0,
            "reconnect_max_delay": 60.0
        },
        {
            "name": "示例-HTTP代理",
            "ssh_host": "your-ssh-server.com",
            "ssh_port": 22,
            "ssh_username": "your-username",
            "ssh_password": "",
            "ssh_key_file": "",
            "local_host": "0.0.0.0",
            "local_port": 8080,
            "remote_host": "127.0.0.1",
            "remote_port": 80,
            "tunnel_type": "http",
            "socks5_bind_address": "127.0.0.1",
            "socks5_auth_enabled": False,
            "socks5_username": "",
            "socks5_password": "",
            "http_proxy_port": 8080,
            "http_auth_enabled": False,
            "http_username": "",
            "http_password": "",
            "max_connections": 5,
            "auto_reconnect": True,
            "reconnect_max_retries": 10,
            "reconnect_base_delay": 1.0,
            "reconnect_max_delay": 60.0
        },
        {
            "name": "示例-本地端口转发",
            "ssh_host": "your-ssh-server.com",
            "ssh_port": 22,
            "ssh_username": "your-username",
            "ssh_password": "",
            "ssh_key_file": "",
            "local_host": "127.0.0.1",
            "local_port": 3306,
            "remote_host": "127.0.0.1",
            "remote_port": 3306,
            "tunnel_type": "local",
            "socks5_bind_address": "127.0.0.1",
            "socks5_auth_enabled": False,
            "socks5_username": "",
            "socks5_password": "",
            "max_connections": 5,
            "auto_reconnect": False,
            "reconnect_max_retries": 3,
            "reconnect_base_delay": 1.0,
            "reconnect_max_delay": 30.0
        }
    ]

    # 开发环境默认配置（使用本地端口，支持局域网）
    DEV_DEFAULT_TUNNELS = [
        {
            "name": "开发环境-SOCKS5代理",
            "ssh_host": "localhost",
            "ssh_port": 22,
            "ssh_username": "user",
            "ssh_password": "",
            "ssh_key_file": "",
            "local_host": "0.0.0.0",  # 绑定0.0.0.0支持局域网
            "local_port": 1080,
            "remote_host": "127.0.0.1",
            "remote_port": 80,
            "tunnel_type": "socks5",
            "socks5_bind_address": "0.0.0.0",  # 支持局域网访问
            "socks5_auth_enabled": False,
            "socks5_username": "",
            "socks5_password": "",
            "max_connections": 5,
            "auto_reconnect": False,
            "reconnect_max_retries": 3,
            "reconnect_base_delay": 1.0,
            "reconnect_max_delay": 30.0
        },
        {
            "name": "开发环境-HTTP代理",
            "ssh_host": "localhost",
            "ssh_port": 22,
            "ssh_username": "user",
            "ssh_password": "",
            "ssh_key_file": "",
            "local_host": "0.0.0.0",  # 绑定0.0.0.0支持局域网
            "local_port": 8080,
            "remote_host": "127.0.0.1",
            "remote_port": 80,
            "tunnel_type": "http",
            "socks5_bind_address": "127.0.0.1",
            "socks5_auth_enabled": False,
            "socks5_username": "",
            "socks5_password": "",
            "http_proxy_port": 8080,
            "http_auth_enabled": False,
            "http_username": "",
            "http_password": "",
            "max_connections": 5,
            "auto_reconnect": False,
            "reconnect_max_retries": 3,
            "reconnect_base_delay": 1.0,
            "reconnect_max_delay": 30.0
        }
    ]

    def __init__(self, config_manager: ConfigManager):
        self.config_manager = config_manager

    def is_docker_environment(self) -> bool:
        """检测是否在Docker环境中运行"""
        # 检查常见的Docker环境变量
        docker_indicators = [
            os.environ.get("DOCKER_CONTAINER", ""),
            os.environ.get("DOCKER_ENV", ""),
            os.environ.get("DOCKER_IMAGE", ""),
            os.environ.get("HOSTNAME", ""),  # Docker容器通常有短ID主机名
        ]
        # 检查/proc/1/cgroup中是否有docker信息
        try:
            with open("/proc/1/cgroup", "r") as f:
                cgroup_content = f.read()
                if "docker" in cgroup_content.lower():
                    return True
        except Exception as e:
            logger.debug(f"检测Docker环境失败: {e}")
        return False

    def is_first_run(self) -> bool:
        """检查是否是首次运行（无配置文件或配置文件为空）"""
        config_file = self.config_manager.config_file
        if not os.path.exists(config_file):
            return True
        try:
            with open(config_file, 'r', encoding='utf-8') as f:
                content = f.read().strip()
                if not content:
                    return True
                import json
                data = json.loads(content)
                tunnels = data.get("tunnels", [])
                # 如果没有隧道配置，认为是首次运行
                return len(tunnels) == 0
        except json.JSONDecodeError as e:
            logger.warning(f"配置文件JSON解析失败: {e}，视为首次运行")
            return True
        except Exception as e:
            logger.warning(f"检查首次运行状态失败: {e}，视为首次运行")
            return True

    def generate_default_config(self) -> Dict[str, Any]:
        """生成默认配置"""
        if self.is_docker_environment():
            default_tunnels = self.DOCKER_DEFAULT_TUNNELS
        else:
            default_tunnels = self.DEV_DEFAULT_TUNNELS

        return {
            "tunnels": default_tunnels,
            "settings": {
                "auto_start": False,
                "minimize_to_tray": True,
                "check_interval": 5,
                "window_width": 1000,
                "window_height": 700,
                "first_run": True  # 标记首次运行，用于显示欢迎向导
            }
        }

    def create_default_config_if_needed(self) -> bool:
        """如果是首次运行，创建默认配置"""
        if self.is_first_run():
            config = self.generate_default_config()
            return self.config_manager.save_config(config)
        return False

    def get_sample_configs(self) -> List[Dict[str, Any]]:
        """获取示例配置列表（用于向导选择）"""
        all_samples = []

        # SOCKS5示例
        all_samples.append({
            "name": "SOCKS5代理",
            "description": "支持SSH隧道的SOCKS5代理，可用于浏览器或应用代理",
            "tunnel_type": "socks5",
            "default_local_port": 1080,
            "default_bind": "0.0.0.0"
        })

        # HTTP代理示例
        all_samples.append({
            "name": "HTTP代理",
            "description": "HTTP CONNECT 代理，支持浏览器代理访问",
            "tunnel_type": "http",
            "default_local_port": 8080,
            "default_bind": "127.0.0.1"
        })

        # 本地端口转发示例
        all_samples.append({
            "name": "本地端口转发",
            "description": "将远程服务器端口转发到本地访问",
            "tunnel_type": "local",
            "default_local_port": 3306,
            "default_remote_port": 3306,
            "default_bind": "127.0.0.1"
        })

        # 远程端口转发示例
        all_samples.append({
            "name": "远程端口转发",
            "description": "将本地端口转发到远程服务器",
            "tunnel_type": "remote",
            "default_local_port": 8080,
            "default_remote_port": 80,
            "default_bind": "127.0.0.1"
        })

        return all_samples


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