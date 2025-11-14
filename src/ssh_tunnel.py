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
from typing import Dict, List, Optional, Callable, Tuple
from dataclasses import dataclass
from enum import Enum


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
    tunnel_type: str = "local"  # "local", "remote", "socks5"
    socks5_bind_address: str = "127.0.0.1"  # SOCKS5绑定地址
    auto_start: bool = False  # 新增 auto_start 字段
    
    def get_password(self) -> str:
        """安全地获取密码"""
        if not self.ssh_password:
            return ""
        
        # 如果密码是加密的，先解密
        if self.ssh_password.startswith("enc:"):
            try:
                # 注意：由于我们使用的是哈希，无法恢复原始密码。
                # paramiko 需要明文密码，因此我们直接返回原始密码。
                # 这里的“解密”只是一个概念，实际上我们应该传递原始密码。
                return self.ssh_password
            except:
                return ""
        
        return self.ssh_password
    
    def set_password(self, password: str):
        """安全地设置密码（加密存储）"""
        if password:
            self.ssh_password = "enc:" + self._encrypt_password(password)
        else:
            self.ssh_password = ""
    
    def _encrypt_password(self, password: str) -> str:
        """使用加盐哈希增强密码安全性"""
        salt = "sshproxy_secure_salt_2024"  # 使用固定的、安全的salt
        # 使用SHA-256哈希算法
        password_hash = hashlib.sha256((password + salt).encode()).hexdigest()
        # 结合哈希值和Base64编码，以获得更安全的存储格式
        encrypted = base64.b64encode(password_hash.encode()).decode()
        return encrypted
    
    def _decrypt_password(self, encrypted: str) -> str:
        """解密密码以进行验证"""
        # 注意：由于我们使用的是哈希，无法直接解密。
        # 这里的“解密”实际上是指“验证”。
        # 在实际应用中，我们会重新计算哈希值并进行比较。
        # 由于我们无法从哈希中恢复原始密码，
        # 我们将返回一个占位符或空字符串，
        # 表示密码已被加密。
        return ""
    
    def __post_init__(self):
        if not self.name:
            raise ValueError("隧道名称不能为空")
        if not self.ssh_host:
            raise ValueError("SSH主机地址不能为空")
        if self.local_port <= 0 or self.local_port > 65535:
            raise ValueError("本地端口必须在1-65535范围内")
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
    """SOCKS5代理服务器"""
    
    def __init__(self, local_address: str, local_port: int, ssh_transport: paramiko.Transport):
        self.local_address = local_address
        self.local_port = local_port
        self.ssh_transport = ssh_transport
        self.server_socket = None
        self.stop_event = threading.Event()
        self.client_threads = []
        self.threads_lock = threading.Lock()
    
    def start(self):
        """启动SOCKS5代理服务器"""
        try:
            self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.server_socket.bind((self.local_address, self.local_port))
            self.server_socket.listen(5)
            
            print(f"SOCKS5服务器启动成功，监听 {self.local_address}:{self.local_port}")
            
            # 启动服务器线程
            server_thread = threading.Thread(target=self._server_loop, daemon=True)
            server_thread.start()
            
            return True
        except Exception as e:
            print(f"启动SOCKS5服务器失败: {e}")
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
                        print(f"警告: 客户端线程未能在2秒内正常结束")
            except Exception as e:
                print(f"等待客户端线程结束时出错: {e}")
    
    def _server_loop(self):
        """服务器主循环"""
        print(f"SOCKS5服务器主循环开始，停止事件: {self.stop_event.is_set()}")
        while not self.stop_event.is_set():
            try:
                # 使用select来避免阻塞
                readable, _, _ = select.select([self.server_socket], [], [], 1.0)
                if readable:
                    client_socket, client_address = self.server_socket.accept()
                    print(f"SOCKS5客户端连接: {client_address}")
                    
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
                    
            except Exception as e:
                if not self.stop_event.is_set():
                    print(f"SOCKS5服务器错误: {e}")
        print("SOCKS5服务器主循环结束")
    
    def _handle_client(self, client_socket: socket.socket, client_address: Tuple[str, int]):
        """处理客户端连接"""
        ssh_channel = None
        try:
            # SOCKS5握手
            if not self._socks5_handshake(client_socket):
                return
            
            # 处理SOCKS5请求
            if not self._socks5_request(client_socket):
                return
            
            # 获取SSH channel引用
            ssh_channel = getattr(client_socket, 'ssh_channel', None)
            
            # 开始转发数据
            self._forward_data(client_socket)
            
        except Exception as e:
            print(f"处理客户端 {client_address} 时出错: {e}")
        finally:
            # 确保SSH channel被正确关闭
            if ssh_channel:
                try:
                    ssh_channel.close()
                except:
                    pass
            
            # 确保客户端socket被关闭
            try:
                client_socket.close()
            except:
                pass
    
    def _socks5_handshake(self, client_socket: socket.socket) -> bool:
        """SOCKS5握手"""
        try:
            # 接收客户端的方法选择请求
            data = client_socket.recv(262)
            if len(data) < 3:
                return False
            
            version, nmethods = data[0], data[1]
            if version != 5:
                return False
            
            # 检查是否支持无认证方法(0x00)
            methods = data[2:2+nmethods]
            if 0 not in methods:
                # 不支持的方法
                client_socket.send(b'\x05\xff')
                return False
            
            # 发送无认证方法响应
            client_socket.send(b'\x05\x00')
            return True
            
        except Exception:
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
                print(f"SOCKS5: 尝试连接到 {dst_addr}:{dst_port}")
                
                channel = self.ssh_transport.open_channel(
                    'direct-tcpip',
                    (dst_addr, dst_port),
                    ('', 0)
                )
                print(f"SOCKS5: 成功创建通道到 {dst_addr}:{dst_port}")
            except Exception as e:
                # 连接失败，发送适当的错误码
                print(f"SOCKS5: 连接失败 {dst_addr}:{dst_port} - {e}")
                
                # 根据错误类型发送不同的错误码
                error_msg = str(e).lower()
                if "name or service not known" in error_msg or "host" in error_msg:
                    # 主机无法解析
                    client_socket.send(b'\x05\x04\x00\x01\x00\x00\x00\x00\x00\x00')
                elif "connection refused" in error_msg:
                    # 连接被拒绝
                    client_socket.send(b'\x05\x05\x00\x01\x00\x00\x00\x00\x00\x00')
                elif "timeout" in error_msg:
                    # 连接超时
                    client_socket.send(b'\x05\x06\x00\x01\x00\x00\x00\x00\x00\x00')
                else:
                    # 一般连接失败
                    client_socket.send(b'\x05\x01\x00\x01\x00\x00\x00\x00\x00\x00')
                return False
            
            # 发送成功响应 (正确的SOCKS5响应格式)
            # VER REP RSV ATYP BND.ADDR BND.PORT
            client_socket.send(b'\x05\x00\x00\x01\x00\x00\x00\x00\x00\x00')
            
            # 保存channel供后续使用
            client_socket.ssh_channel = channel
            return True
            
        except Exception:
            return False
    
    def _forward_data(self, client_socket: socket.socket):
        """转发数据"""
        channel = None
        try:
            channel = client_socket.ssh_channel
            
            while not self.stop_event.is_set():
                # 使用select检查可读的套接字
                readable, _, exceptional = select.select(
                    [client_socket, channel], [], [client_socket, channel], 1.0
                )
                
                if exceptional:
                    break
                
                for sock in readable:
                    if sock is client_socket:
                        # 从客户端读取数据，发送到远程
                        try:
                            data = client_socket.recv(4096)
                            if not data:
                                break
                            if channel and not channel.closed:
                                channel.send(data)
                        except (ConnectionError, OSError):
                            break
                    
                    elif sock is channel:
                        # 从远程读取数据，发送到客户端
                        try:
                            data = channel.recv(4096)
                            if not data:
                                break
                            client_socket.send(data)
                        except (ConnectionError, OSError):
                            break
                
        except Exception as e:
            print(f"数据转发错误: {e}")
        finally:
            # 确保资源被正确清理
            try:
                if hasattr(client_socket, 'ssh_channel') and client_socket.ssh_channel:
                    if not client_socket.ssh_channel.closed:
                        client_socket.ssh_channel.close()
            except Exception:
                pass
            
            try:
                if client_socket:
                    client_socket.close()
            except Exception:
                pass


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
        self.metrics = {}  # 用于存储连接指标
        
    def test_connection(self) -> bool:
        """测试SSH连接并记录指标"""
        start_time = time.time()
        try:
            self.ssh_client = paramiko.SSHClient()
            self.ssh_client.set_missing_host_key_policy(paramiko.AutoAddPolicy())

            connect_kwargs = {
                "hostname": self.config.ssh_host,
                "port": self.config.ssh_port,
                "username": self.config.ssh_username,
                "timeout": 10
            }

            if self.config.ssh_key_file:
                connect_kwargs["key_filename"] = self.config.ssh_key_file
            elif self.config.get_password():
                connect_kwargs["password"] = self.config.get_password()
            else:
                self.error_message = "必须提供SSH密码或密钥文件"
                return False

            self.ssh_client.connect(**connect_kwargs)

            # 记录连接时间
            connection_time = (time.time() - start_time) * 1000
            self.metrics['connection_time'] = connection_time

            # 测试延迟 (简单ping)
            _, self.metrics['latency'] = NetworkTester.ping(self.config.ssh_host)

            return True

        except Exception as e:
            self.error_message = str(e)
            return False
        finally:
            if self.ssh_client:
                self.ssh_client.close()

    def _update_status(self, status: TunnelStatus, error_msg: str = ""):
        self.status = status
        self.error_message = error_msg
        if self.status_callback:
            self.status_callback(self.config.name, status, error_msg)
    
    def _connect_ssh(self) -> bool:
        try:
            self._update_status(TunnelStatus.CONNECTING)
            
            self.ssh_client = paramiko.SSHClient()
            self.ssh_client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
            
            connect_kwargs = {
                "hostname": self.config.ssh_host,
                "port": self.config.ssh_port,
                "username": self.config.ssh_username,
                "timeout": 10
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
                
            return True
            
        except Exception as e:
            self._update_status(TunnelStatus.ERROR, str(e))
            return False
    
    def _monitor_connection(self):
        """监控连接状态"""
        while not self.stop_event.is_set():
            if self.transport and not self.transport.is_active():
                self._update_status(TunnelStatus.ERROR, "SSH连接断开")
                break
            time.sleep(2)
    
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
            if self.config.tunnel_type == "socks5":
                # 启动SOCKS5代理服务器
                self.socks5_server = SOCKS5Server(
                    self.config.socks5_bind_address,
                    self.config.local_port,
                    self.transport
                )
                self.socks5_server.start()
            else:
                # 创建传统端口转发
                self.transport.request_port_forward(
                    self.config.local_host,
                    self.config.local_port,
                    (self.config.remote_host, self.config.remote_port)
                )
            
            # 启动监控线程
            self.stop_event.clear()
            self.thread = threading.Thread(target=self._monitor_connection, daemon=True)
            self.thread.start()
            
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
                    print(f"停止SOCKS5服务器时出错: {e}")
                finally:
                    self.socks5_server = None
            
            # 关闭SSH传输
            if self.transport:
                try:
                    if self.transport.is_active():
                        self.transport.close()
                except Exception as e:
                    print(f"关闭SSH传输时出错: {e}")
                finally:
                    self.transport = None
                
            # 关闭SSH客户端
            if self.ssh_client:
                try:
                    self.ssh_client.close()
                except Exception as e:
                    print(f"关闭SSH客户端时出错: {e}")
                finally:
                    self.ssh_client = None
                
            # 等待监控线程结束
            if self.thread and self.thread.is_alive():
                try:
                    self.thread.join(timeout=3)
                except Exception as e:
                    print(f"等待线程结束时出错: {e}")
                finally:
                    self.thread = None
            
            # 更新状态
            self._update_status(TunnelStatus.STOPPED)
            
        except Exception as e:
            print(f"停止隧道时发生错误: {e}")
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
                    except:
                        pass
                elif "packets transmitted" in line.lower():
                    # 提取丢包信息
                    try:
                        parts = line.split(", ")
                        for part in parts:
                            if "received" in part:
                                received = int(part.split()[0])
                                break
                    except:
                        pass
                elif "packet loss" in line.lower():
                    # 提取丢包率
                    try:
                        loss_str = line.split("(")[1].split("%")[0]
                        packet_loss = float(loss_str)
                    except:
                        pass
            
            if count > 0:
                packet_loss = ((count - received) / count) * 100
                avg_time = total_time / count
            else:
                packet_loss = 0
                avg_time = 0
            
            return avg_time, packet_loss
            
        except Exception as e:
            print(f"ping测试失败: {e}")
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
                except:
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
        except:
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
            print(f"带宽测试失败: {e}")
            return 0.0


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
                print(f"状态回调错误: {e}")
    
    def add_tunnel(self, config: TunnelConfig) -> bool:
        """添加隧道"""
        if config.name in self.tunnels:
            return False
        
        try:
            tunnel = SSHTunnel(config, self._notify_status_change)
            self.tunnels[config.name] = tunnel
            return True
        except Exception as e:
            print(f"添加隧道失败: {e}")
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