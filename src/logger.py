import logging
import os
from datetime import datetime
from typing import Optional


class Logger:
    def __init__(self, log_dir: Optional[str] = None, log_level: Optional[int] = None):
        if log_dir is None:
            # 自动检测日志目录
            log_dir = os.environ.get("SSHPROXY_LOG_DIR")
            if not log_dir:
                # 开发环境，使用相对路径
                log_dir = "logs"

        # 如果未指定日志级别，从环境变量读取
        if log_level is None:
            log_level_str = os.environ.get("LOG_LEVEL", "INFO")
            log_level = getattr(logging, log_level_str.upper(), logging.INFO)
        assert isinstance(log_level, int), f"log_level must be int, got {type(log_level)}"

        self.log_dir = log_dir
        self.log_level = log_level
        self._ensure_log_dir()
        self._setup_logger()
    
    def _ensure_log_dir(self):
        """确保日志目录存在"""
        if not os.path.exists(self.log_dir):
            try:
                os.makedirs(self.log_dir, exist_ok=True)
            except PermissionError as e:
                # 如果没有权限创建目录，尝试使用临时目录
                import tempfile
                temp_log_dir = os.path.join(tempfile.gettempdir(), "sshproxy_logs")
                os.makedirs(temp_log_dir, exist_ok=True)
                self.log_dir = temp_log_dir
                # 使用 logging 模块输出警告（logging 已在模块顶部导入）
                logging.warning(f"无法创建系统日志目录，使用临时目录: {temp_log_dir}")
    
    def _setup_logger(self):
        """设置日志记录器"""
        # 创建logger
        self.logger = logging.getLogger('sshproxy')
        self.logger.setLevel(self.log_level)

        # 避免重复添加handler
        if self.logger.handlers:
            return

        # 添加敏感数据过滤器，防止密码/密钥等泄露到日志中
        try:
            from .secure_logger import SensitiveDataFilter
            self.logger.addFilter(SensitiveDataFilter())
        except ImportError:
            # 如果 secure_logger 不可用，跳过（不影响功能）
            pass

        # 创建文件handler
        log_file = os.path.join(self.log_dir, f"sshproxy_{datetime.now().strftime('%Y%m%d')}.log")
        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_handler.setLevel(self.log_level)

        # 创建控制台handler
        console_handler = logging.StreamHandler()
        console_handler.setLevel(self.log_level)

        # 创建formatter
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )

        file_handler.setFormatter(formatter)
        console_handler.setFormatter(formatter)

        # 添加handler到logger
        self.logger.addHandler(file_handler)
        self.logger.addHandler(console_handler)
    
    def info(self, message: str):
        """记录信息日志"""
        self.logger.info(message)
    
    def warning(self, message: str):
        """记录警告日志"""
        self.logger.warning(message)
    
    def error(self, message: str):
        """记录错误日志"""
        self.logger.error(message)
    
    def debug(self, message: str):
        """记录调试日志"""
        self.logger.debug(message)
    
    def log_tunnel_action(self, action: str, tunnel_name: str, details: str = ""):
        """记录隧道操作日志"""
        message = f"隧道[{tunnel_name}] {action}"
        if details:
            message += f" - {details}"
        self.info(message)
    
    def log_tunnel_error(self, tunnel_name: str, error: str):
        """记录隧道错误日志"""
        self.error(f"隧道[{tunnel_name}] 错误: {error}")
    
    def log_config_action(self, action: str, details: str = ""):
        """记录配置操作日志"""
        message = f"配置{action}"
        if details:
            message += f" - {details}"
        self.info(message)
    
    def get_log_files(self) -> list:
        """获取日志文件列表"""
        if not os.path.exists(self.log_dir):
            return []
        
        log_files = []
        for file_name in os.listdir(self.log_dir):
            if file_name.endswith('.log'):
                file_path = os.path.join(self.log_dir, file_name)
                log_files.append({
                    'name': file_name,
                    'path': file_path,
                    'size': os.path.getsize(file_path),
                    'modified': datetime.fromtimestamp(os.path.getmtime(file_path))
                })
        
        return sorted(log_files, key=lambda x: x['modified'], reverse=True)
    
    def read_log_file(self, file_name: str, max_lines: int = 1000) -> list:
        """读取日志文件内容"""
        file_path = os.path.join(self.log_dir, file_name)
        
        if not os.path.exists(file_path):
            return []
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                lines = f.readlines()
                
            # 返回最后max_lines行
            if len(lines) > max_lines:
                lines = lines[-max_lines:]
            
            return [line.strip() for line in lines]
        except Exception as e:
            self.error(f"读取日志文件失败: {e}")
            return []
    
    def clean_old_logs(self, days: int = 30):
        """清理旧日志文件"""
        if not os.path.exists(self.log_dir):
            return
        
        current_time = datetime.now()
        deleted_count = 0
        
        for file_name in os.listdir(self.log_dir):
            if file_name.endswith('.log'):
                file_path = os.path.join(self.log_dir, file_name)
                file_time = datetime.fromtimestamp(os.path.getmtime(file_path))
                
                if (current_time - file_time).days > days:
                    try:
                        os.remove(file_path)
                        deleted_count += 1
                    except Exception as e:
                        self.error(f"删除日志文件失败 {file_name}: {e}")
        
        if deleted_count > 0:
            self.info(f"清理了 {deleted_count} 个旧日志文件")


# 全局日志实例
logger = Logger()