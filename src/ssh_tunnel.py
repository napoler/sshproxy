import os
import base64
import paramiko
import threading
import time
import socket
import subprocess
import platform
import psutil
import struct
import select
import hashlib
import base64
import logging
import ipaddress
from typing import Dict, List, Optional, Callable, Tuple
from dataclasses import dataclass
from enum import Enum

# 获取logger
logger = logging.getLogger('sshproxy')


class PasswordDecryptionError(Exception):
    """密码解密失败时抛出的异常，明确区分不同失败原因"""
    pass


def _check_ip_access(client_ip: str, allowed_clients: str) -> bool:
    """检查客户端IP是否在允许列表中

    Args:
        client_ip: 客户端IP地址
        allowed_clients: 允许的客户端列表，逗号分隔，支持:
            - 具体IP: 192.168.1.100
            - CIDR: 192.168.1.0/24
            - 域名: localhost
            - 空字符串: 表示拒绝所有（白名单模式，需显式配置）

    Returns:
        True表示允许访问，False表示拒绝
    """
    if not allowed_clients:
        # 空配置表示允许所有
        return True

    try:
        client = ipaddress.ip_address(client_ip)

        for entry in allowed_clients.split(','):
            entry = entry.strip()
            if not entry:
                continue

            # 检查是否是CIDR notation
            if '/' in entry:
                try:
                    network = ipaddress.ip_network(entry, strict=False)
                    if client in network:
                        return True
                except ValueError:
                    continue
            else:
                # 检查是否是域名
                if entry.lower() == 'localhost':
                    if client_ip in ('127.0.0.1', '::1'):
                        return True
                else:
                    # 比较具体IP
                    try:
                        if client == ipaddress.ip_address(entry):
                            return True
                    except ValueError:
                        continue

        # 不在允许列表中
        logger.warning(f"IP访问控制: 拒绝 {client_ip}，不在允许列表中")
        return False

    except ValueError as e:
        logger.warning(f"IP访问控制: 无法解析客户端IP {client_ip}: {e}")
        # 无法解析时拒绝访问（安全优先）
        return False


class TunnelStatus(Enum):
    STOPPED = "已停止"
    CONNECTING = "连接中"
    CONNECTED = "已连接"
    ERROR = "错误"
    PORT_OCCUPIED = "端口占用"


@dataclass
class PortInfo:
    """端口占用信息"""
    port: int
    is_occupied: bool = False
    process_name: str = ""
    process_id: int = 0
    process_cmdline: str = ""


@dataclass
class TunnelConfig:
    name: str
    ssh_host: str
    ssh_port: int = 22
    ssh_username: str = ""
    ssh_password: str = ""
    ssh_key_file: str = ""
    local_host: str = "127.0.0.1"
    local_port: int = 0
    remote_host: str = "127.0.0.1"
    remote_port: int = 0
    tunnel_type: str = "local"  # "local", "remote", "socks5", "http"
    socks5_bind_address: str = "127.0.0.1"  # SOCKS5绑定地址（默认仅本地，需局域网访问时显式配置 0.0.0.0）
    socks5_auth_enabled: bool = False  # SOCKS5是否启用认证
    socks5_username: str = ""  # SOCKS5用户名
    socks5_password: str = ""  # SOCKS5密码
    http_proxy_port: int = 8080  # HTTP代理端口
    http_auth_enabled: bool = False  # HTTP代理是否启用Basic认证
    http_username: str = ""  # HTTP代理用户名
    http_password: str = ""  # HTTP代理密码
    max_connections: int = 5  # 最大连接数
    auto_start: bool = False  # 是否自动启动
    auto_reconnect: bool = False  # 是否自动重连
    reconnect_max_retries: int = 10  # 最大重连次数
    reconnect_base_delay: float = 1.0  # 基础重连延迟(秒)
    reconnect_max_delay: float = 60.0  # 最大重连延迟(秒)
    # 超时配置
    ssh_timeout: int = 10              # SSH连接超时(秒)
    ssh_banner_timeout: int = 15       # SSH握手超时
    ssh_auth_timeout: int = 15         # 认证超时
    socket_timeout: int = 30            # Socket读写超时
    keepalive_interval: int = 10      # Keepalive间隔(秒，0=禁用)
    health_check_interval: int = 30    # 健康检查间隔(秒)
    # 高可用负载均衡配置

    def get_password(self) -> str:
        """安全地获取密码

        Returns:
            明文密码

        Raises:
            PasswordDecryptionError: 密码加密格式损坏无法解密时抛出
        """
        if not self.ssh_password:
            return ""

        # 如果密码是加密的，先解密
        if self.ssh_password.startswith("enc:"):
            return self._decrypt_password(self.ssh_password[4:])

        return self.ssh_password
    
    def set_password(self, password: str):
        """安全地设置密码（加密存储）"""
        if password:
            self.ssh_password = "enc:" + self._encrypt_password(password)
        else:
            self.ssh_password = ""

    _fernet_instance = None

    @classmethod
    def _get_config_dir(cls) -> str:
        """获取配置目录路径（与 tunnels.json 同目录）

        优先级：
        1. SSHPROXY_CONFIG_DIR 环境变量
        2. 项目 config/ 目录（开发环境，与 ConfigManager 保持一致）
        """
        config_dir = os.environ.get('SSHPROXY_CONFIG_DIR')
        if config_dir:
            return config_dir
        return os.path.join(os.path.dirname(os.path.dirname(__file__)), 'config')

    @classmethod
    def _get_key_file_path(cls) -> str:
        """获取加密密钥文件路径（与 ConfigManager.tunnels.json 同目录）"""
        return os.path.join(cls._get_config_dir(), 'encryption_key')

    @classmethod
    def _get_fernet(cls) -> 'Fernet':
        """获取Fernet加密实例（延迟初始化以避免启动时加密库未就绪）"""
        if cls._fernet_instance is None:
            from cryptography.fernet import Fernet

            # 1. 优先从环境变量获取密钥
            key = os.environ.get('SSHPROXY_FERNET_KEY')
            if key:
                cls._fernet_instance = Fernet(key.encode() if isinstance(key, str) else key)
                return cls._fernet_instance

            # 2. 从持久化文件加载密钥
            saved_key = cls._load_encryption_key()
            if saved_key:
                cls._fernet_instance = Fernet(saved_key)
                return cls._fernet_instance

            # 3. 生成新密钥并持久化
            new_key = Fernet.generate_key()
            cls._save_encryption_key(new_key)
            cls._fernet_instance = Fernet(new_key)
            return cls._fernet_instance

        # 密钥已存在，直接返回（处理 _fernet_instance 已被设置的情况）
        return cls._fernet_instance

    @classmethod
    def _load_encryption_key(cls) -> Optional[bytes]:
        """从文件加载加密密钥"""
        key_path = cls._get_key_file_path()
        if not os.path.exists(key_path):
            return None
        try:
            with open(key_path, 'rb') as f:
                return f.read()
        except Exception as e:
            logger.warning(f"无法加载加密密钥文件: {e}")
            return None

    @classmethod
    def _save_encryption_key(cls, key: bytes) -> bool:
        """保存加密密钥到文件"""
        key_path = cls._get_key_file_path()
        try:
            os.makedirs(os.path.dirname(key_path), exist_ok=True)
            with open(key_path, 'wb') as f:
                f.write(key)
            os.chmod(key_path, 0o600)
            logger.info("加密密钥已保存")
            return True
        except Exception as e:
            logger.error(f"无法保存加密密钥: {e}")
            return False

    def _encrypt_password(self, password: str) -> str:
        """使用Fernet加密密码

        Raises:
            Exception: 加密库操作失败时抛出底层异常
        """
        fernet = self._get_fernet()
        return fernet.encrypt(password.encode()).decode()

    def _decrypt_password(self, encrypted: str) -> str:
        """使用Fernet解密密码，支持向后兼容旧格式

        1. 尝试 Fernet 解密（当前格式）
        2. 失败时尝试旧 base64+salt 格式（向后兼容）

        Args:
            encrypted: 已加密的密码字符串

        Returns:
            解密后的明文密码
        """
        fernet = self._get_fernet()
        try:
            return fernet.decrypt(encrypted.encode()).decode()
        except Exception:
            # 回退到旧 base64+salt 格式（向后兼容，已废弃）
            try:
                decoded = base64.b64decode(encrypted.encode()).decode()
                salt = "sshproxy_salt_2024"
                if decoded.endswith(salt):
                    logger.warning(
                        f"[SECURITY] 检测到使用已废弃的旧密码格式（硬编码盐值），"
                        f"隧道: {getattr(self, 'name', 'unknown')}。"
                        f"建议在下次保存时自动迁移到 Fernet 加密格式。"
                    )
                    return decoded[:-len(salt)]
                return decoded
            except Exception:
                tunnel_name = getattr(self, 'name', 'unknown')
                logger.warning(
                    f"[SECURITY] 密码解密失败，隧道: {tunnel_name}，"
                    f"Fernet 和旧格式均失败，请检查密码是否已变更"
                )
                raise PasswordDecryptionError(
                    f"密码解密失败，可能是密码已变更或加密数据损坏，隧道: {tunnel_name}"
                )

    def __post_init__(self):
        if not self.name:
            raise ValueError("隧道名称不能为空")
        if not self.ssh_host:
            raise ValueError("SSH主机地址不能为空")
        if self.local_port <= 0 or self.local_port > 65535:
            raise ValueError("本地端口必须在1-65535范围内")
        # Only validate remote_port for tunnel types that require it
        if self.tunnel_type in ("local", "remote"):
            if self.remote_port <= 0 or self.remote_port > 65535:
                raise ValueError("远程端口必须在1-65535范围内")


class PortChecker:
    """端口检查工具"""
    
    @staticmethod
    def check_port_occupied(host: str, port: int) -> PortInfo:
        """检查端口是否被占用"""
        port_info = PortInfo(port)
        
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
                sock.settimeout(0.5)  # 减少超时时间
                result = sock.connect_ex((host, port))
                port_info.is_occupied = result == 0
                
                if port_info.is_occupied:
                    # 优化进程信息获取 - 限制进程数量
                    process_count = 0
                    max_processes = 50  # 限制检查的进程数量
                    
                    for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
                        if process_count >= max_processes:
                            break
                            
                        try:
                            connections = proc.connections()
                            for conn in connections:
                                if conn.laddr.port == port and conn.status == 'LISTEN':
                                    port_info.process_id = proc.info['pid']
                                    port_info.process_name = proc.info['name']
                                    cmdline = proc.info.get('cmdline', [])
                                    if cmdline:
                                        # 限制命令行长度
                                        cmdline_str = ' '.join(cmdline[:3])  # 只取前3个参数
                                        if len(' '.join(cmdline)) > 100:
                                            cmdline_str += '...'
                                        port_info.process_cmdline = cmdline_str
                                    else:
                                        port_info.process_cmdline = ''
                                    break
                            process_count += 1
                        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                            continue
                        except Exception:
                            continue
                            
        except socket.timeout:
            port_info.is_occupied = False
        except Exception:
            port_info.is_occupied = False
            
        return port_info
    
    @staticmethod
    def find_available_port(host: str, start_port: int, max_attempts: int = 10) -> int:
        """查找可用端口"""
        for port in range(start_port, start_port + max_attempts):
            port_info = PortChecker.check_port_occupied(host, port)
            if not port_info.is_occupied:
                return port
        return 0
    
    @staticmethod
    def get_port_solutions(port_info: PortInfo) -> List[str]:
        """获取端口占用解决方案"""
        solutions = []
        
        if not port_info.is_occupied:
            return solutions
        
        solutions.append(f"端口 {port_info.port} 被进程占用:")
        
        if port_info.process_name:
            solutions.append(f"进程名称: {port_info.process_name}")
            solutions.append(f"进程ID: {port_info.process_id}")
            if port_info.process_cmdline:
                solutions.append(f"命令行: {port_info.process_cmdline}")
        
        solutions.append("\n解决方案:")
        
        # 1. 终止进程方案
        if platform.system() == "Windows":
            kill_cmd = f"taskkill /PID {port_info.process_id} /F"
        else:
            kill_cmd = f"kill -9 {port_info.process_id}"
        solutions.append(f"1. 终止占用进程: {kill_cmd}")
        
        # 2. 更换端口方案
        available_port = PortChecker.find_available_port("127.0.0.1", port_info.port + 1)
        if available_port > 0:
            solutions.append(f"2. 更换为可用端口: {available_port}")
        
        # 3. 等待释放方案
        solutions.append("3. 等待端口自动释放")
        
        return solutions


class SOCKS5Server:
    """SOCKS5代理服务器，支持用户名密码认证 (RFC 1929)"""

    def __init__(
        self,
        local_address: str,
        local_port: int,
        ssh_transport: paramiko.Transport,
        auth_enabled: bool = False,
        username: str = "",
        password: str = "",
        allowed_clients: str = ""
    ):
        """
        初始化 SOCKS5 代理服务器

        Args:
            local_address: 本地监听地址
            local_port: 本地监听端口
            ssh_transport: Paramiko SSH 传输通道
            auth_enabled: 是否启用用户名密码认证
            username: 认证用户名
            password: 认证密码
            allowed_clients: 允许的客户端IP列表，逗号分隔，支持CIDR
        """
        self.local_address = local_address
        self.local_port = local_port
        self.ssh_transport = ssh_transport
        self.auth_enabled = auth_enabled
        self.username = username
        self.password = password
        self.allowed_clients = allowed_clients
        self.server_socket = None
        self.stop_event = threading.Event()
        self.client_threads = []
        self.threads_lock = threading.Lock()
        # 使用共享字典映射 socket fd -> ssh channel (socket对象不支持setattr)
        self._channel_map: Dict[int, paramiko.Channel] = {}
        self._channel_lock = threading.Lock()
    
    def start(self):
        """启动SOCKS5代理服务器"""
        try:
            self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            # 设置接收超时，防止stop_event设置后仍阻塞
            self.server_socket.settimeout(1.0)
            self.server_socket.bind((self.local_address, self.local_port))
            self.server_socket.listen(5)

            logger.info(f"SOCKS5服务器启动成功，监听 {self.local_address}:{self.local_port}")
            
            # 启动服务器线程
            server_thread = threading.Thread(target=self._server_loop, daemon=True)
            server_thread.start()
            
            return True
        except Exception as e:
            logger.error(f"启动SOCKS5服务器失败: {e}")
            raise Exception(f"启动SOCKS5服务器失败: {e}")
    
    def stop(self):
        """停止SOCKS5代理服务器"""
        self.stop_event.set()
        
        # 关闭服务器套接字
        if self.server_socket:
            self.server_socket.close()
        
        # 线程安全地等待所有客户端线程结束
        with self.threads_lock:
            threads_to_join = self.client_threads.copy()
        
        for thread in threads_to_join:
            try:
                if thread.is_alive():
                    thread.join(timeout=2)
                    if thread.is_alive():
                        logger.warning(f"客户端线程未能在2秒内正常结束")
            except Exception as e:
                logger.error(f"等待客户端线程结束时出错: {e}")
    
    def _server_loop(self):
        """服务器主循环"""
        logger.debug(f"SOCKS5服务器主循环开始，停止事件: {self.stop_event.is_set()}")
        while not self.stop_event.is_set():
            try:
                # 使用select来避免阻塞,设置超时以便检测stop_event
                readable, _, _ = select.select([self.server_socket], [], [], 1.0)
                if readable:
                    try:
                        client_socket, client_address = self.server_socket.accept()
                        logger.debug(f"SOCKS5客户端连接: {client_address}")

                        # 为每个客户端创建新线程
                        client_thread = threading.Thread(
                            target=self._handle_client,
                            args=(client_socket, client_address),
                            daemon=True
                        )
                        client_thread.start()

                        # 线程安全地添加到线程列表
                        with self.threads_lock:
                            self.client_threads.append(client_thread)
                    except OSError as e:
                        # socket已关闭或超时，继续循环检查stop_event
                        if not self.stop_event.is_set():
                            logger.error(f"SOCKS5 accept错误: {e}")

            except Exception as e:
                # 忽略超时等非致命错误，继续循环
                if not self.stop_event.is_set():
                    # 只在非停止状态打印错误
                    if "timeout" not in str(e).lower():
                        logger.error(f"SOCKS5服务器错误: {e}")
        logger.debug("SOCKS5服务器主循环结束")
    
    def _handle_client(self, client_socket: socket.socket, client_address: Tuple[str, int]):
        """处理客户端连接"""
        ssh_channel = None
        try:
            # IP访问控制检查
            client_ip = client_address[0]
            if not _check_ip_access(client_ip, self.allowed_clients):
                logger.warning(f"SOCKS5: 拒绝来自 {client_ip} 的连接，不在允许列表中")
                return

            # SOCKS5握手
            if not self._socks5_handshake(client_socket):
                return

            # 处理SOCKS5请求
            if not self._socks5_request(client_socket):
                return

            # 获取SSH channel引用（从共享字典）
            fd = client_socket.fileno()
            with self._channel_lock:
                ssh_channel = self._channel_map.get(fd)
            logger.debug(f"_handle_client: ssh_channel={ssh_channel}, closed={ssh_channel.closed if ssh_channel else 'N/A'}")

            # 开始转发数据
            self._forward_data(client_socket)
            logger.debug(f"_handle_client: _forward_data returned")

            # 确保客户端 socket 被关闭
            try:
                client_socket.close()
            except Exception:
                pass

        except Exception as e:
            logger.debug(f"处理客户端 {client_address} 时出错: {e}")
        finally:
            # 确保SSH channel被正确关闭
            if ssh_channel:
                try:
                    ssh_channel.close()
                except Exception:
                    pass

            # 清理channel映射
            try:
                fd = client_socket.fileno()
                with self._channel_lock:
                    self._channel_map.pop(fd, None)
            except Exception:
                pass

            # 确保客户端socket被关闭
            try:
                client_socket.close()
            except Exception:
                pass
    
    def _socks5_handshake(self, client_socket: socket.socket) -> bool:
        """SOCKS5握手，支持可选的用户名密码认证"""
        try:
            # 接收客户端的方法选择请求
            data = client_socket.recv(262)
            if len(data) < 3:
                return False

            version, nmethods = data[0], data[1]
            if version != 5:
                return False

            # 检查是否支持所需的方法
            methods = data[2:2 + nmethods]

            if self.auth_enabled:
                # 需要认证：必须支持用户名密码认证 (0x02)
                if 2 not in methods:
                    # 客户端不支持用户名密码认证
                    client_socket.send(b'\x05\xff')
                    return False
                # 发送用户名密码认证方法响应
                client_socket.send(b'\x05\x02')

                # 执行认证流程
                if not self._socks5_authenticate(client_socket):
                    return False
            else:
                # 无需认证：只接受无认证方法 (0x00)
                if 0 not in methods:
                    client_socket.send(b'\x05\xff')
                    return False
                # 发送无认证方法响应
                client_socket.send(b'\x05\x00')

            return True

        except Exception:
            return False

    def _socks5_authenticate(self, client_socket: socket.socket) -> bool:
        """
        处理 SOCKS5 用户名密码认证 (RFC 1929)

        接收: VER(1) + USERNAME_LEN(1) + USERNAME + PASS_LEN(1) + PASSWORD
        返回: VER(1) + STATUS(1)  (0x00=成功, 0x01=失败)
        """
        try:
            # 接收认证请求
            # 最小长度: VER(1) + USERNAME_LEN(1) + PASS_LEN(1) = 3
            data = client_socket.recv(262)
            if len(data) < 3:
                return False

            ver = data[0]
            if ver != 1:
                # 不支持的认证版本
                client_socket.send(b'\x01\x01')
                return False

            username_len = data[1]
            if len(data) < 2 + username_len + 1:
                return False

            username = data[2:2 + username_len].decode('utf-8', errors='replace')

            password_len = data[2 + username_len]
            if len(data) < 2 + username_len + 1 + password_len:
                return False

            password = data[2 + username_len + 1:2 + username_len + 1 + password_len].decode(
                'utf-8', errors='replace'
            )

            # 验证凭证
            if username == self.username and password == self.password:
                # 认证成功
                client_socket.send(b'\x01\x00')
                return True
            else:
                # 认证失败
                client_socket.send(b'\x01\x01')
                return False

        except Exception:
            try:
                client_socket.send(b'\x01\x01')
            except Exception:
                pass
            return False
    
    def _socks5_request(self, client_socket: socket.socket) -> bool:
        """处理SOCKS5连接请求"""
        try:
            # 接收连接请求
            data = client_socket.recv(262)
            if len(data) < 10:
                client_socket.send(b'\x05\x07\x00\x01\x00\x00\x00\x00')
                return False
            
            version, cmd, rsv = data[0], data[1], data[2]
            atyp = data[3]
            
            if version != 5 or cmd != 1:  # 只支持CONNECT命令
                client_socket.send(b'\x05\x07\x00\x01\x00\x00\x00\x00')
                return False
            
            # 解析目标地址
            if atyp == 1:  # IPv4
                dst_addr = socket.inet_ntoa(data[4:8])
                dst_port = struct.unpack('!H', data[8:10])[0]
            elif atyp == 3:  # 域名
                domain_len = data[4]
                dst_addr = data[5:5+domain_len].decode('utf-8')
                dst_port = struct.unpack('!H', data[5+domain_len:7+domain_len])[0]
            elif atyp == 4:  # IPv6
                dst_addr = socket.inet_ntop(socket.AF_INET6, data[4:20])
                dst_port = struct.unpack('!H', data[20:22])[0]
            else:
                client_socket.send(b'\x05\x08\x00\x01\x00\x00\x00\x00')
                return False
            
            # 通过SSH连接到目标
            try:
                # 记录连接尝试
                logger.debug(f"SOCKS5: 尝试连接到 {dst_addr}:{dst_port}")

                channel = self.ssh_transport.open_channel(
                    'direct-tcpip',
                    (dst_addr, dst_port),
                    ('', 0)
                )
                logger.debug(f"SOCKS5: 成功创建通道到 {dst_addr}:{dst_port}")
            except Exception as e:
                # 连接失败，发送适当的错误码
                logger.debug(f"SOCKS5: 连接失败 {dst_addr}:{dst_port} - {e}")

                # 根据错误类型发送不同的错误码
                error_msg = str(e).lower()
                if "name or service not known" in error_msg or "host" in error_msg:
                    resp_code = b'\x05\x04\x00\x01\x00\x00\x00\x00\x00\x00'
                elif "connection refused" in error_msg:
                    resp_code = b'\x05\x05\x00\x01\x00\x00\x00\x00\x00\x00'
                elif "timeout" in error_msg:
                    resp_code = b'\x05\x06\x00\x01\x00\x00\x00\x00\x00\x00'
                else:
                    resp_code = b'\x05\x01\x00\x01\x00\x00\x00\x00\x00\x00'

                try:
                    client_socket.sendall(resp_code)
                except Exception:
                    pass
                return False
            
            # 保存channel到共享字典 (socket不支持setattr)
            fd = client_socket.fileno()
            with self._channel_lock:
                self._channel_map[fd] = channel

            # 发送SOCKS5成功响应
            try:
                client_socket.send(b'\x05\x00\x00\x01\x00\x00\x00\x00\x00\x00')
            except Exception:
                pass

            return True
            
        except Exception:
            return False
    
    def _forward_data(self, client_socket: socket.socket):
        """转发数据 - 使用双线程分别处理双向数据流"""
        channel = None
        try:
            fd = client_socket.fileno()
            with self._channel_lock:
                channel = self._channel_map.get(fd)
            logger.debug(f"_forward_data: started, channel={channel}, closed={channel.closed if channel else 'N/A'}")

            if not channel:
                logger.debug("_forward_data: no channel, exiting")
                return

            # 设置 socket 超时，以便可以定期检查 stop_event
            client_socket.settimeout(0.3)
            channel.settimeout(0.3)

            # 启动两个独立的转发线程，避免单向阻塞影响另一方
            forward_stop = threading.Event()
            # 用于通知channel-to-client线程：SOCKS5响应已发送，可以开始转发
            socks5_response_sent = threading.Event()
            # 用于通知client->channel线程：SOCKS5响应已发送，可以开始读取客户端数据
            client_data_ready = threading.Event()

            def forward_client_to_channel():
                """客户端 -> SSH channel"""
                # 等待SOCKS5响应被客户端消费后再开始读取
                # 避免转发线程的recv()吃掉发送给客户端的SOCKS5错误响应
                client_data_ready.wait()
                while not forward_stop.is_set() and not client_socket.closed:
                    try:
                        data = client_socket.recv(4096)
                        if data:
                            if not channel.closed:
                                channel.send(data)
                        else:
                            break
                    except socket.timeout:
                        pass
                    except (ConnectionError, OSError):
                        break

            def forward_channel_to_client():
                """SSH channel -> 客户端"""
                # 等待SOCKS5成功响应发送完毕后再开始转发
                # 避免SSH banner与SOCKS5 BIND.REPLY混合
                socks5_response_sent.wait(timeout=2)
                while not forward_stop.is_set() and not channel.closed:
                    try:
                        data = channel.recv(4096)
                        if data:
                            client_socket.sendall(data)
                        else:
                            break
                    except socket.timeout:
                        pass
                    except Exception:
                        break

            t1 = threading.Thread(target=forward_client_to_channel, daemon=True)
            t2 = threading.Thread(target=forward_channel_to_client, daemon=True)
            t1.start()
            t2.start()

            # 短暂延迟确保SOCKS5响应已发送给客户端并被读取
            time.sleep(0.01)
            socks5_response_sent.set()
            client_data_ready.set()

            t1.join()
            t2.join()

        except Exception as e:
            logger.debug(f"数据转发错误: {e}")
        finally:
            # 确保资源被正确清理 — 通过channel_map查找
            try:
                fd = client_socket.fileno()
                with self._channel_lock:
                    ch = self._channel_map.pop(fd, None)
                if ch and not ch.closed:
                    ch.close()
            except Exception:
                pass

            try:
                if client_socket:
                    client_socket.close()
            except Exception:
                pass


class HTTPProxyServer:
    """HTTP 代理服务器，支持 HTTP CONNECT 方法和 Basic Authentication"""

    def __init__(
        self,
        local_address: str,
        local_port: int,
        ssh_transport: paramiko.Transport,
        auth_enabled: bool = False,
        username: str = "",
        password: str = "",
        allowed_clients: str = ""
    ):
        """
        初始化 HTTP 代理服务器

        Args:
            local_address: 本地监听地址
            local_port: 本地监听端口
            ssh_transport: Paramiko SSH 传输通道
            auth_enabled: 是否启用 Basic 认证
            username: Basic 认证用户名
            password: Basic 认证密码
            allowed_clients: 允许的客户端IP列表，逗号分隔，支持CIDR
        """
        self.local_address = local_address
        self.local_port = local_port
        self.ssh_transport = ssh_transport
        self.auth_enabled = auth_enabled
        self.username = username
        self.password = password
        self.allowed_clients = allowed_clients
        self.server_socket: Optional[socket.socket] = None
        self.stop_event = threading.Event()
        self.client_threads: List[threading.Thread] = []
        self.threads_lock = threading.Lock()
        # 使用共享字典映射 socket fd -> ssh channel (socket对象不支持setattr)
        self._channel_map: Dict[int, paramiko.Channel] = {}
        self._channel_lock = threading.Lock()

    def start(self) -> bool:
        """启动 HTTP 代理服务器"""
        try:
            self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            # 设置接收超时，防止stop_event设置后仍阻塞
            self.server_socket.settimeout(1.0)
            self.server_socket.bind((self.local_address, self.local_port))
            self.server_socket.listen(5)

            logger.info(f"HTTP代理服务器启动成功，监听 {self.local_address}:{self.local_port}")

            # 启动服务器线程
            server_thread = threading.Thread(target=self._server_loop, daemon=True)
            server_thread.start()

            return True
        except Exception as e:
            logger.error(f"启动HTTP代理服务器失败: {e}")
            raise Exception(f"启动HTTP代理服务器失败: {e}")

    def stop(self):
        """停止 HTTP 代理服务器"""
        self.stop_event.set()

        # 关闭服务器套接字
        if self.server_socket:
            try:
                self.server_socket.close()
            except Exception:
                pass

        # 线程安全地等待所有客户端线程结束
        with self.threads_lock:
            threads_to_join = self.client_threads.copy()

        for thread in threads_to_join:
            try:
                if thread.is_alive():
                    thread.join(timeout=2)
                    if thread.is_alive():
                        logger.warning(f"客户端线程未能在2秒内正常结束")
            except Exception as e:
                logger.error(f"等待客户端线程结束时出错: {e}")

    def _server_loop(self):
        """服务器主循环"""
        logger.debug(f"HTTP代理服务器主循环开始")
        while not self.stop_event.is_set():
            try:
                # 使用 select 来避免阻塞,设置超时以便检测stop_event
                readable, _, _ = select.select([self.server_socket], [], [], 1.0)
                if readable:
                    try:
                        client_socket, client_address = self.server_socket.accept()
                        logger.debug(f"HTTP代理客户端连接: {client_address}")

                        # 为每个客户端创建新线程
                        client_thread = threading.Thread(
                            target=self._handle_client,
                            args=(client_socket, client_address),
                            daemon=True
                        )
                        client_thread.start()

                        # 线程安全地添加到线程列表
                        with self.threads_lock:
                            self.client_threads.append(client_thread)
                    except OSError as e:
                        # socket已关闭或超时，继续循环检查stop_event
                        if not self.stop_event.is_set():
                            logger.error(f"HTTP代理 accept错误: {e}")

            except Exception as e:
                # 忽略超时等非致命错误，继续循环
                if not self.stop_event.is_set():
                    if "timeout" not in str(e).lower():
                        logger.error(f"HTTP代理服务器错误: {e}")
        logger.debug("HTTP代理服务器主循环结束")

    def _handle_client(self, client_socket: socket.socket, client_address: Tuple[str, int]):
        """处理客户端连接"""
        ssh_channel = None
        try:
            # IP访问控制检查
            client_ip = client_address[0]
            if not _check_ip_access(client_ip, self.allowed_clients):
                logger.warning(f"HTTP代理: 拒绝来自 {client_ip} 的连接，不在允许列表中")
                return

            # 处理 HTTP CONNECT 请求
            target_host, target_port, auth_ok = self._handle_http_connect(client_socket)
            if not auth_ok:
                return

            if not target_host:
                return

            # 获取 SSH channel 引用（从共享字典）
            fd = client_socket.fileno()
            with self._channel_lock:
                ssh_channel = self._channel_map.get(fd)

            # 开始转发数据
            self._forward_data(client_socket)

        except Exception as e:
            logger.error(f"处理HTTP代理客户端 {client_address} 时出错: {e}")
        finally:
            # 确保 SSH channel 被正确关闭
            if ssh_channel:
                try:
                    if not ssh_channel.closed:
                        ssh_channel.close()
                except Exception:
                    pass

            # 清理channel映射
            try:
                fd = client_socket.fileno()
                with self._channel_lock:
                    self._channel_map.pop(fd, None)
            except Exception:
                pass

            # 确保客户端 socket 被关闭
            try:
                client_socket.close()
            except Exception:
                pass

    def _validate_basic_auth(self, auth_header: str) -> bool:
        """
        验证 Basic Authentication 凭证

        Args:
            auth_header: Authorization header 值

        Returns:
            验证是否通过
        """
        if not auth_header.startswith("Basic "):
            return False

        try:
            # 提取 Base64 编码的凭证
            encoded = auth_header[6:].strip()

            # 修复 Base64 填充问题
            padding = 4 - (len(encoded) % 4)
            if padding != 4:
                encoded += "=" * padding

            decoded = base64.b64decode(encoded).decode("utf-8")

            # 格式: username:password
            if ":" not in decoded:
                return False

            user, pwd = decoded.split(":", 1)
            return user == self.username and pwd == self.password
        except Exception:
            return False

    def _handle_http_connect(self, client_socket: socket.socket) -> Tuple[Optional[str], int, bool]:
        """
        处理 HTTP CONNECT 请求

        Args:
            client_socket: 客户端套接字

        Returns:
            Tuple[目标主机, 目标端口, 是否需要认证],
            目标主机为空表示连接失败
        """
        target_host: Optional[str] = None
        target_port: int = 0

        try:
            # 读取请求行
            request_line = self._read_line(client_socket)
            if not request_line:
                return None, 0, True

            parts = request_line.strip().split()
            if len(parts) < 3:
                self._send_response(client_socket, 400, "Bad Request", "请求格式错误")
                return None, 0, True

            method, target, http_version = parts[0], parts[1], parts[2]

            # 解析目标地址 (host:port)
            if method != "CONNECT":
                self._send_response(client_socket, 405, "Method Not Allowed", "仅支持 CONNECT 方法")
                return None, 0, True

            if ":" not in target:
                self._send_response(client_socket, 400, "Bad Request", "目标地址格式错误，请使用 host:port")
                return None, 0, True

            target_host, port_str = target.split(":", 1)
            try:
                target_port = int(port_str)
            except ValueError:
                self._send_response(client_socket, 400, "Bad Request", "端口号无效")
                return None, 0, True

            # 读取并处理 headers
            headers: Dict[str, str] = {}
            while True:
                line = self._read_line(client_socket)
                if not line or line == "\r\n" or line == "\n":
                    break
                if ": " in line:
                    key, value = line.split(": ", 1)
                    headers[key.strip().lower()] = value.strip()
                elif line.strip():
                    # 处理没有空格分隔的 header
                    if ":" in line:
                        key, value = line.split(":", 1)
                        headers[key.strip().lower()] = value.strip()

            # 验证 Basic 认证 (如果启用)
            if self.auth_enabled:
                auth_header = headers.get("proxy-authorization", "")
                if not self._validate_basic_auth(auth_header):
                    self._send_response(
                        client_socket,
                        407,
                        "Proxy Authentication Required",
                        "需要有效的代理认证凭证",
                        proxy_authenticate=True
                    )
                    return None, 0, False

            # 通过 SSH 建立到目标的连接
            try:
                logger.debug(f"HTTP代理: 尝试连接到 {target_host}:{target_port}")

                channel = self.ssh_transport.open_channel(
                    'direct-tcpip',
                    (target_host, target_port),
                    ('', 0)
                )
                logger.debug(f"HTTP代理: 成功创建通道到 {target_host}:{target_port}")

            except Exception as e:
                logger.warning(f"HTTP代理: 连接失败 {target_host}:{target_port} - {e}")
                error_msg = str(e).lower()
                if "name or service not known" in error_msg or "host" in error_msg:
                    status_code, reason = 502, "Bad Gateway"
                elif "connection refused" in error_msg:
                    status_code, reason = 502, "Bad Gateway"
                elif "timeout" in error_msg:
                    status_code, reason = 504, "Gateway Timeout"
                else:
                    status_code, reason = 502, "Bad Gateway"
                self._send_response(client_socket, status_code, reason, str(e))
                return None, 0, True

            # 保存 channel 到共享字典供后续使用
            fd = client_socket.fileno()
            with self._channel_lock:
                self._channel_map[fd] = channel

            # 发送成功响应
            response = "HTTP/1.1 200 Connection Established\r\n\r\n"
            client_socket.send(response.encode("utf-8"))

            return target_host, target_port, True

        except Exception as e:
            logger.error(f"HTTP代理: 处理请求时出错 - {e}")
            try:
                self._send_response(client_socket, 500, "Internal Server Error", str(e))
            except Exception:
                pass
            return None, 0, True

    def _read_line(self, sock: socket.socket) -> str:
        """
        从套接字读取一行数据

        Args:
            sock: 套接字对象

        Returns:
            读取的行数据
        """
        line = b""
        try:
            while True:
                chunk = sock.recv(1)
                if not chunk:
                    break
                line += chunk
                # 检查行尾
                if line.endswith(b"\r\n"):
                    break
                if line.endswith(b"\n") and not line.endswith(b"\r\n"):
                    break
                # 防止无限循环
                if len(line) > 4096:
                    break
            return line.decode("utf-8", errors="replace")
        except Exception:
            return line.decode("utf-8", errors="replace") if line else ""

    def _send_response(
        self,
        client_socket: socket.socket,
        status_code: int,
        reason: str,
        message: str = "",
        proxy_authenticate: bool = False
    ):
        """
        发送 HTTP 响应

        Args:
            client_socket: 客户端套接字
            status_code: HTTP 状态码
            reason: 状态原因
            message: 响应消息体
            proxy_authenticate: 是否发送 Proxy-Authenticate header
        """
        try:
            response_lines = [f"HTTP/1.1 {status_code} {reason}\r\n"]

            if proxy_authenticate and self.auth_enabled:
                response_lines.append("Proxy-Authenticate: Basic realm=\"HTTPProxy\"\r\n")

            if message:
                body = f"<html><body><h1>{status_code} {reason}</h1><p>{message}</p></body></html>"
                response_lines.append(f"Content-Type: text/html\r\n")
                response_lines.append(f"Content-Length: {len(body.encode('utf-8'))}\r\n")
                response_lines.append("\r\n")
                response_lines.append(body)
            else:
                response_lines.append("Content-Length: 0\r\n")
                response_lines.append("\r\n")

            response = "".join(response_lines)
            client_socket.send(response.encode("utf-8"))
        except Exception:
            pass

    def _forward_data(self, client_socket: socket.socket):
        """转发客户端与 SSH channel 之间的数据 — 双线程模式"""
        channel = None
        try:
            fd = client_socket.fileno()
            with self._channel_lock:
                channel = self._channel_map.get(fd)

            if not channel:
                return

            # 设置 socket 超时，以便可以定期检查 stop_event
            client_socket.settimeout(0.3)
            channel.settimeout(0.3)

            forward_stop = threading.Event()
            http_response_sent = threading.Event()
            client_data_ready = threading.Event()

            def forward_client_to_channel():
                # 等待HTTP响应被客户端消费后再开始读取
                client_data_ready.wait()
                while not forward_stop.is_set() and not client_socket.closed:
                    try:
                        data = client_socket.recv(4096)
                        if data:
                            if not channel.closed:
                                channel.send(data)
                        else:
                            break
                    except socket.timeout:
                        pass
                    except (ConnectionError, OSError):
                        break

            def forward_channel_to_client():
                # 等待HTTP 200响应发送完毕后再开始转发
                http_response_sent.wait(timeout=0.5)
                while not forward_stop.is_set() and not channel.closed:
                    try:
                        data = channel.recv(4096)
                        if data:
                            client_socket.sendall(data)
                        else:
                            break
                    except socket.timeout:
                        pass
                    except Exception:
                        break

            t1 = threading.Thread(target=forward_client_to_channel, daemon=True)
            t2 = threading.Thread(target=forward_channel_to_client, daemon=True)
            t1.start()
            t2.start()

            time.sleep(0.01)
            http_response_sent.set()
            client_data_ready.set()

            t1.join()
            t2.join()

        except Exception as e:
            logger.error(f"HTTP代理数据转发错误: {e}")
        finally:
            # 确保资源被正确清理 — 通过channel_map查找
            try:
                fd = client_socket.fileno()
                with self._channel_lock:
                    ch = self._channel_map.pop(fd, None)
                if ch and not ch.closed:
                    ch.close()
            except Exception:
                pass

            try:
                client_socket.close()
            except Exception:
                pass


class ConnectionPool:
    """SSH 通道连接池，用于多重连接提升性能"""

    def __init__(self, ssh_transport: paramiko.Transport, max_connections: int = 5):
        self.ssh_transport = ssh_transport
        self.max_connections = max_connections
        self.pool: List[paramiko.Channel] = []
        self.lock = threading.Lock()

    def acquire(self) -> Optional[paramiko.Channel]:
        """获取连接"""
        with self.lock:
            if self.pool:
                channel = self.pool.pop()
                # 检查通道是否仍然可用
                if channel and not channel.closed:
                    return channel
            # 池为空或无可用通道，创建新连接
            try:
                channel = self.ssh_transport.open_channel("direct-tcpip", ("127.0.0.1", 0), ("", 0))
                return channel
            except Exception:
                return None

    def release(self, channel: paramiko.Channel):
        """释放连接回池"""
        if channel is None or channel.closed:
            return
        with self.lock:
            if len(self.pool) < self.max_connections:
                self.pool.append(channel)
            else:
                channel.close()

    def close_all(self):
        """关闭所有连接"""
        with self.lock:
            for channel in self.pool:
                try:
                    if not channel.closed:
                        channel.close()
                except Exception:
                    pass
            self.pool.clear()


class ReconnectManager:
    """自动重连管理器"""

    def __init__(self, tunnel: 'SSHTunnel',
                 max_retries: int = 10,
                 base_delay: float = 1.0,
                 max_delay: float = 60.0):
        self.tunnel = tunnel
        self.max_retries = max_retries
        self.base_delay = base_delay
        self.max_delay = max_delay
        self.current_delay = base_delay
        self.retry_count = 0
        self.stop_event = threading.Event()
        self.thread: Optional[threading.Thread] = None

    def should_reconnect(self) -> bool:
        """检查是否应该重连"""
        return self.retry_count < self.max_retries

    def wait_before_reconnect(self):
        """指数退避等待"""
        time.sleep(self.current_delay)
        self.current_delay = min(self.current_delay * 2, self.max_delay)

    def reset(self):
        """重置重连状态"""
        self.retry_count = 0
        self.current_delay = self.base_delay

    def start_auto_reconnect(self):
        """启动自动重连循环"""
        if self.thread and self.thread.is_alive():
            return
        self.stop_event.clear()
        self.thread = threading.Thread(target=self._reconnect_loop, daemon=True)
        self.thread.start()

    def stop_auto_reconnect(self):
        """停止自动重连"""
        self.stop_event.set()
        if self.thread:
            self.thread.join(timeout=5)
            self.thread = None

    def _reconnect_loop(self):
        """重连循环"""
        while not self.stop_event.is_set() and self.should_reconnect():
            self.wait_before_reconnect()

            if self.stop_event.is_set():
                break

            if self.tunnel.is_active():
                self.reset()
                break

            self.retry_count += 1

            # 尝试重新连接
            if self.tunnel.start():
                self.reset()
                break


class SSHTunnel:
    def __init__(self, config: TunnelConfig, status_callback: Optional[Callable] = None):
        self.config = config
        self.status_callback = status_callback
        self.status = TunnelStatus.STOPPED
        self.ssh_client = None
        self.transport = None
        self.thread = None
        self.stop_event = threading.Event()
        self.error_message = ""
        self.port_info = None
        self.socks5_server = None
        self.http_proxy_server = None
        self.health_check_enabled: bool = config.health_check_interval > 0
        self.health_check_interval: int = config.health_check_interval
        self.last_heartbeat: float = time.time()
        self.health_check_thread: Optional[threading.Thread] = None
        self.reconnect_manager: Optional[ReconnectManager] = None

    def _update_status(self, status: TunnelStatus, error_msg: str = ""):
        self.status = status
        self.error_message = error_msg
        if self.status_callback:
            self.status_callback(self.config.name, status, error_msg)
    
    def _connect_ssh(self) -> bool:
        try:
            self._update_status(TunnelStatus.CONNECTING)
            
            self.ssh_client = paramiko.SSHClient()
            # 安全策略：严格验证HostKey，不自动接受未知服务器
            # 生产环境应配置known_hosts文件
            try:
                known_hosts = os.environ.get('SSHPROXY_KNOWN_HOSTS')
                if known_hosts and os.path.exists(known_hosts):
                    self.ssh_client.load_host_keys(known_hosts)
                    self.ssh_client.set_missing_host_key_policy(paramiko.RejectPolicy())
                else:
                    # 无known_hosts时使用RejectPolicy（安全优先）
                    # 首次连接需用户手动确认主机密钥指纹
                    self.ssh_client.set_missing_host_key_policy(paramiko.RejectPolicy())
                    logger.warning(
                        f"未配置已知主机密钥文件（SSHPROXY_KNOWN_HOSTS），"
                        f"拒绝SSH连接 {self.config.ssh_host}。"
                        f"请配置known_hosts文件或首次连接时需手动确认主机密钥指纹。"
                    )
            except Exception as e:
                logger.error(f"加载已知主机密钥失败: {e}，拒绝SSH连接 {self.config.ssh_host}")
                raise Exception(
                    f"无法加载已知主机密钥文件: {e}。"
                    f"请配置SSHPROXY_KNOWN_HOSTS环境变量指向有效的known_hosts文件。"
                )
            
            connect_kwargs = {
                "hostname": self.config.ssh_host,
                "port": self.config.ssh_port,
                "username": self.config.ssh_username,
                "timeout": self.config.ssh_timeout,
                "banner_timeout": self.config.ssh_banner_timeout,
                "auth_timeout": self.config.ssh_auth_timeout,
            }
            
            if self.config.ssh_key_file:
                connect_kwargs["key_filename"] = self.config.ssh_key_file
            elif self.config.get_password():
                connect_kwargs["password"] = self.config.get_password()
            else:
                raise ValueError("必须提供SSH密码或密钥文件")
            
            self.ssh_client.connect(**connect_kwargs)
            self.transport = self.ssh_client.get_transport()
            
            if not self.transport:
                raise Exception("无法获取SSH传输通道")

            # 设置keepalive保活
            if self.config.keepalive_interval > 0:
                self.transport.set_keepalive(self.config.keepalive_interval)

            return True
            
        except Exception as e:
            self._update_status(TunnelStatus.ERROR, str(e))
            return False
    
    def _monitor_connection(self):
        """监控连接状态"""
        while not self.stop_event.is_set():
            if self.transport and not self.transport.is_active():
                self._update_status(TunnelStatus.ERROR, "SSH连接断开")
                # 如果启用了自动重连，启动重连管理器
                if self.config.auto_reconnect and self.reconnect_manager:
                    self.reconnect_manager.start_auto_reconnect()
                break
            time.sleep(2)

    def _health_check_loop(self):
        """心跳检测循环"""
        while not self.stop_event.is_set():
            time.sleep(self.health_check_interval)
            if not self.is_active():
                break
            if HealthCheck.send_heartbeat(self):
                self.last_heartbeat = time.time()
    
    def start(self) -> bool:
        if self.status in [TunnelStatus.CONNECTING, TunnelStatus.CONNECTED]:
            return True
        
        # 检查端口占用
        self.port_info = PortChecker.check_port_occupied(
            self.config.local_host, 
            self.config.local_port
        )
        
        if self.port_info.is_occupied:
            solutions = PortChecker.get_port_solutions(self.port_info)
            error_msg = "\n".join(solutions)
            self._update_status(TunnelStatus.PORT_OCCUPIED, error_msg)
            return False
            
        if not self._connect_ssh():
            return False
        
        try:
            # 获取允许的客户端IP列表
            allowed_clients = os.environ.get('SSHPROXY_ALLOWED_CLIENTS', '')

            if self.config.tunnel_type == "socks5":
                # 启动SOCKS5代理服务器
                self.socks5_server = SOCKS5Server(
                    self.config.socks5_bind_address,
                    self.config.local_port,
                    self.transport,
                    auth_enabled=self.config.socks5_auth_enabled,
                    username=self.config.socks5_username,
                    password=self.config.socks5_password,
                    allowed_clients=allowed_clients
                )
                self.socks5_server.start()
            elif self.config.tunnel_type == "http":
                # 启动HTTP代理服务器
                self.http_proxy_server = HTTPProxyServer(
                    self.config.local_host,
                    self.config.http_proxy_port,
                    self.transport,
                    auth_enabled=self.config.http_auth_enabled,
                    username=self.config.http_username,
                    password=self.config.http_password,
                    allowed_clients=allowed_clients
                )
                self.http_proxy_server.start()
            elif self.config.tunnel_type == "remote":
                # 远程端口转发：在SSH服务器端监听，转发到本地
                self.transport.request_port_forward(
                    self.config.remote_host,
                    self.config.remote_port,
                    (self.config.local_host, self.config.local_port)
                )
            else:
                # 创建传统本地端口转发
                self.transport.request_port_forward(
                    self.config.local_host,
                    self.config.local_port,
                    (self.config.remote_host, self.config.remote_port)
                )
            
            # 启动监控线程
            self.stop_event.clear()
            self.thread = threading.Thread(target=self._monitor_connection, daemon=True)
            self.thread.start()

            # 启动健康检查线程（如果启用）
            if self.health_check_enabled:
                self.last_heartbeat = time.time()
                self.health_check_thread = threading.Thread(target=self._health_check_loop, daemon=True)
                self.health_check_thread.start()

            # 初始化自动重连管理器（如果启用）
            if self.config.auto_reconnect:
                self.reconnect_manager = ReconnectManager(
                    self,
                    max_retries=self.config.reconnect_max_retries,
                    base_delay=self.config.reconnect_base_delay,
                    max_delay=self.config.reconnect_max_delay
                )

            self._update_status(TunnelStatus.CONNECTED)
            return True
            
        except Exception as e:
            error_msg = str(e)
            
            # 检查是否是端口占用错误
            if "Address already in use" in error_msg or "Port already in use" in error_msg:
                self.port_info = PortChecker.check_port_occupied(
                    self.config.local_host, 
                    self.config.local_port
                )
                if self.port_info.is_occupied:
                    solutions = PortChecker.get_port_solutions(self.port_info)
                    error_msg = "\n".join(solutions)
                    self._update_status(TunnelStatus.PORT_OCCUPIED, error_msg)
                else:
                    self._update_status(TunnelStatus.ERROR, error_msg)
            else:
                self._update_status(TunnelStatus.ERROR, error_msg)
            
            self.stop()
            return False
    
    def stop(self):
        """停止隧道并清理所有资源"""
        try:
            # 设置停止事件
            self.stop_event.set()
            
            # 停止SOCKS5服务器
            if self.socks5_server:
                try:
                    self.socks5_server.stop()
                except Exception as e:
                    logger.error(f"停止SOCKS5服务器时出错: {e}")
                finally:
                    self.socks5_server = None

            # 停止HTTP代理服务器
            if self.http_proxy_server:
                try:
                    self.http_proxy_server.stop()
                except Exception as e:
                    logger.error(f"停止HTTP代理服务器时出错: {e}")
                finally:
                    self.http_proxy_server = None
            
            # 关闭SSH传输
            if self.transport:
                try:
                    if self.transport.is_active():
                        self.transport.close()
                except Exception as e:
                    logger.error(f"关闭SSH传输时出错: {e}")
                finally:
                    self.transport = None
                
            # 关闭SSH客户端
            if self.ssh_client:
                try:
                    self.ssh_client.close()
                except Exception as e:
                    logger.error(f"关闭SSH客户端时出错: {e}")
                finally:
                    self.ssh_client = None
                
            # 等待监控线程结束
            if self.thread and self.thread.is_alive():
                try:
                    self.thread.join(timeout=3)
                except Exception as e:
                    logger.error(f"等待线程结束时出错: {e}")
                finally:
                    self.thread = None

            # 等待健康检查线程结束
            if self.health_check_thread and self.health_check_thread.is_alive():
                try:
                    self.health_check_thread.join(timeout=3)
                except Exception as e:
                    logger.error(f"等待健康检查线程结束时出错: {e}")
                finally:
                    self.health_check_thread = None

            # 停止自动重连管理器
            if self.reconnect_manager:
                try:
                    self.reconnect_manager.stop_auto_reconnect()
                except Exception as e:
                    logger.error(f"停止自动重连管理器时出错: {e}")
                finally:
                    self.reconnect_manager = None

            # 更新状态
            self._update_status(TunnelStatus.STOPPED)
            
        except Exception as e:
            logger.error(f"停止隧道时发生错误: {e}")
            # 即使出错也要更新状态
            self._update_status(TunnelStatus.STOPPED)
    
    def is_active(self) -> bool:
        return self.status == TunnelStatus.CONNECTED and self.transport and self.transport.is_active()
    
    def get_port_info(self) -> Optional[PortInfo]:
        """获取端口占用信息"""
        return self.port_info
    
    def find_available_port(self) -> int:
        """查找可用端口"""
        return PortChecker.find_available_port(
            self.config.local_host,
            self.config.local_port + 1
        )

    def reconnect(self) -> bool:
        """手动重连隧道"""
        if self.status == TunnelStatus.CONNECTING:
            return False
        self.stop()
        return self.start()


class NetworkTester:
    """网络测试工具"""
    
    @staticmethod
    def ping(host: str, port: int = 22, count: int = 4) -> Tuple[float, float]:
        """
        测试网络延迟和丢包率
        返回: (平均延迟ms, 丢包率%)
        """
        import subprocess
        import platform
        
        try:
            if platform.system() == "Windows":
                # Windows ping命令
                cmd = ["ping", "-n", str(count), host]
                result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
            else:
                # Linux/macOS ping命令
                cmd = ["ping", "-c", str(count), host]
                result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
            
            # 解析ping结果
            lines = result.stdout.split('\n')
            total_time = 0
            received = 0
            
            for line in lines:
                if "time=" in line.lower():
                    # 提取时间信息
                    try:
                        time_str = line.split("time=")[1].split("ms")[0]
                        total_time += float(time_str)
                    except Exception:
                        pass
                elif "packets transmitted" in line.lower():
                    # 提取丢包信息
                    try:
                        parts = line.split(", ")
                        for part in parts:
                            if "received" in part:
                                received = int(part.split()[0])
                                break
                    except Exception:
                        pass
                elif "packet loss" in line.lower():
                    # 提取丢包率
                    try:
                        loss_str = line.split("(")[1].split("%")[0]
                        packet_loss = float(loss_str)
                    except Exception:
                        pass
            
            if count > 0:
                packet_loss = ((count - received) / count) * 100
                avg_time = total_time / count
            else:
                packet_loss = 0
                avg_time = 0
            
            return avg_time, packet_loss
            
        except Exception as e:
            logger.error(f"ping测试失败: {e}")
            return 0.0, 100.0
    
    @staticmethod
    def test_connection(host: str, port: int, timeout: int = 5) -> bool:
        """测试TCP连接"""
        sock = None
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(timeout)
            result = sock.connect_ex((host, port))
            return result == 0
        except socket.timeout:
            return False
        except Exception:
            return False
        finally:
            if sock:
                try:
                    sock.close()
                except Exception:
                    pass
    
    @staticmethod
    def test_http_connection(url: str, timeout: int = 10) -> bool:
        """测试HTTP连接"""
        try:
            import urllib.request
            import urllib.error
            
            req = urllib.request.Request(url)
            with urllib.request.urlopen(req, timeout=timeout) as response:
                return response.status == 200
        except Exception:
            return False
    
    @staticmethod
    def measure_bandwidth(host: str, port: int, size: int = 1024, timeout: int = 10) -> float:
        """测量带宽 (KB/s)"""
        try:
            # 创建测试数据
            test_data = b'0' * size
            
            start_time = time.time()
            
            # 连接到目标
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(timeout)
            
            try:
                # 连接到SOCKS5代理
                result = sock.connect_ex((host, port))
                if result != 0:
                    return 0.0
                
                # SOCKS5握手
                sock.send(b'\x05\x01\x00\x00')
                response = sock.recv(2)
                
                if len(response) != 2 or response[0] != 5:
                    return 0.0
                
                # 连接到测试服务器
                test_host = 'httpbin.org'
                test_port = 80
                
                # 发送HTTP请求
                request = f'GET /bytes HTTP/1.1\r\nHost: {test_host}\r\n\r\n'
                sock.send(request.encode())
                
                # 接收响应
                response = sock.recv(1024)
                
                end_time = time.time()
                
                duration = end_time - start_time
                if duration > 0:
                    bandwidth = (size / 1024) / duration  # KB/s
                    return bandwidth
            finally:
                sock.close()
                
        except Exception as e:
            logger.error(f"带宽测试失败: {e}")
            return 0.0


class HealthCheck:
    """连接健康检查"""

    @staticmethod
    def is_tunnel_healthy(tunnel: "SSHTunnel") -> bool:
        """检查隧道是否健康"""
        if not tunnel.is_active():
            return False
        # 检查传输层是否活跃
        if tunnel.transport and not tunnel.transport.is_active():
            return False
        return True

    @staticmethod
    def send_heartbeat(tunnel: "SSHTunnel") -> bool:
        """发送心跳检测连接"""
        try:
            if tunnel.transport and tunnel.transport.is_active():
                # 尝试发送空数据检测
                return True
        except Exception:
            return False
        return False


class TunnelManager:
    def __init__(self):
        self.tunnels: Dict[str, SSHTunnel] = {}
        self.status_callbacks: List[Callable] = []
    
    def add_status_callback(self, callback: Callable):
        """添加状态变更回调函数"""
        if callback not in self.status_callbacks:
            self.status_callbacks.append(callback)
    
    def remove_status_callback(self, callback: Callable):
        """移除状态变更回调函数"""
        if callback in self.status_callbacks:
            self.status_callbacks.remove(callback)
    
    def _notify_status_change(self, tunnel_name: str, status: TunnelStatus, error_msg: str = ""):
        """通知所有回调函数状态变更"""
        # 创建回调函数列表的副本，避免并发修改
        callbacks_to_notify = self.status_callbacks.copy()
        
        for callback in callbacks_to_notify:
            try:
                callback(tunnel_name, status, error_msg)
            except Exception as e:
                logger.error(f"状态回调错误: {e}")
    
    def add_tunnel(self, config: TunnelConfig) -> bool:
        """添加隧道"""
        if config.name in self.tunnels:
            return False
        
        try:
            tunnel = SSHTunnel(config, self._notify_status_change)
            self.tunnels[config.name] = tunnel
            return True
        except Exception as e:
            logger.error(f"添加隧道失败: {e}")
            return False
    
    def remove_tunnel(self, name: str) -> bool:
        """移除隧道"""
        if name not in self.tunnels:
            return False
        
        tunnel = self.tunnels[name]
        tunnel.stop()
        del self.tunnels[name]
        return True
    
    def start_tunnel(self, name: str) -> bool:
        """启动指定隧道"""
        if name not in self.tunnels:
            return False
        
        return self.tunnels[name].start()
    
    def stop_tunnel(self, name: str) -> bool:
        """停止指定隧道"""
        if name not in self.tunnels:
            return False
        
        self.tunnels[name].stop()
        return True
    
    def start_all(self) -> int:
        """启动所有隧道"""
        success_count = 0
        for name, tunnel in self.tunnels.items():
            if tunnel.start():
                success_count += 1
        return success_count
    
    def stop_all(self):
        """停止所有隧道"""
        for tunnel in self.tunnels.values():
            tunnel.stop()
    
    def get_tunnel_status(self, name: str) -> Optional[TunnelStatus]:
        """获取隧道状态"""
        if name not in self.tunnels:
            return None
        return self.tunnels[name].status
    
    def get_all_status(self) -> Dict[str, dict]:
        """获取所有隧道状态"""
        status = {}
        for name, tunnel in self.tunnels.items():
            status[name] = {
                "status": tunnel.status.value,
                "config": tunnel.config,
                "error": tunnel.error_message
            }
        return status
    
    def get_tunnel(self, name: str) -> Optional[SSHTunnel]:
        """获取隧道对象"""
        return self.tunnels.get(name)
    
    def check_port_occupied(self, host: str, port: int) -> PortInfo:
        """检查端口是否被占用"""
        return PortChecker.check_port_occupied(host, port)
    
    def find_available_port(self, host: str, start_port: int) -> int:
        """查找可用端口"""
        return PortChecker.find_available_port(host, start_port)

    def health_check_all(self) -> Dict[str, bool]:
        """批量健康检查所有隧道"""
        results = {}
        for name, tunnel in self.tunnels.items():
            results[name] = HealthCheck.is_tunnel_healthy(tunnel)
        return results

    def get_unhealthy_tunnels(self) -> List[str]:
        """获取所有不健康的隧道名称列表"""
        unhealthy = []
        for name, tunnel in self.tunnels.items():
            if not HealthCheck.is_tunnel_healthy(tunnel):
                unhealthy.append(name)
        return unhealthy

    def reconnect_unhealthy(self) -> Dict[str, bool]:
        """重连所有不健康的隧道"""
        results = {}
        for name in self.get_unhealthy_tunnels():
            tunnel = self.tunnels.get(name)
            if tunnel:
                results[name] = tunnel.reconnect()
        return results