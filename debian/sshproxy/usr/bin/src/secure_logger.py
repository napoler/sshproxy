#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
安全日志过滤器

用于过滤日志中的敏感信息，如密码、密钥等。
"""

import re
import logging
from typing import Dict, List


class SensitiveDataFilter(logging.Filter):
    """敏感数据过滤器"""
    
    def __init__(self):
        super().__init__()
        # 敏感信息模式
        self.sensitive_patterns = [
            # 密码相关
            (re.compile(r'password["\']?\s*[:=]\s*["\']([^"\']+)["\']', re.IGNORECASE), 'password=***'),
            (re.compile(r'pwd["\']?\s*[:=]\s*["\']([^"\']+)["\']', re.IGNORECASE), 'pwd=***'),
            (re.compile(r'pass["\']?\s*[:=]\s*["\']([^"\']+)["\']', re.IGNORECASE), 'pass=***'),
            
            # SSH密钥相关
            (re.compile(r'ssh_key["\']?\s*[:=]\s*["\']([^"\']+)["\']', re.IGNORECASE), 'ssh_key=***'),
            (re.compile(r'key_file["\']?\s*[:=]\s*["\']([^"\']+)["\']', re.IGNORECASE), 'key_file=***'),
            (re.compile(r'private_key["\']?\s*[:=]\s*["\']([^"\']+)["\']', re.IGNORECASE), 'private_key=***'),
            
            # Token相关
            (re.compile(r'token["\']?\s*[:=]\s*["\']([^"\']+)["\']', re.IGNORECASE), 'token=***'),
            (re.compile(r'auth["\']?\s*[:=]\s*["\']([^"\']+)["\']', re.IGNORECASE), 'auth=***'),
            
            # 加密密码
            (re.compile(r'enc:([A-Za-z0-9+/=]+)'), 'enc:***'),
            
            # 文件路径中的敏感文件
            (re.compile(r'(/[^\s]*\.pem)'), '***.pem'),
            (re.compile(r'(/[^\s]*\.key)'), '***.key'),
            (re.compile(r'(/[^\s]*\.ppk)'), '***.ppk'),
            (re.compile(r'(/[^\s]*id_rsa[^\'\s]*)'), '***id_rsa*'),
        ]
    
    def filter(self, record: logging.LogRecord) -> bool:
        """过滤日志记录"""
        if hasattr(record, 'msg'):
            record.msg = self._sanitize_data(str(record.msg))
        
        if hasattr(record, 'args') and record.args:
            new_args = []
            for arg in record.args:
                if isinstance(arg, str):
                    new_args.append(self._sanitize_data(arg))
                else:
                    new_args.append(arg)
            record.args = tuple(new_args)
        
        return True
    
    def _sanitize_data(self, data: str) -> str:
        """清理敏感数据"""
        sanitized = data
        
        for pattern, replacement in self.sensitive_patterns:
            sanitized = pattern.sub(replacement, sanitized)
        
        return sanitized


def setup_secure_logging():
    """设置安全日志记录"""
    # 创建过滤器
    sensitive_filter = SensitiveDataFilter()
    
    # 为根日志记录器添加过滤器
    root_logger = logging.getLogger()
    root_logger.addFilter(sensitive_filter)
    
    return sensitive_filter


def mask_sensitive_config(config_dict: Dict) -> Dict:
    """掩码配置字典中的敏感信息"""
    masked = config_dict.copy()
    sensitive_fields = [
        'ssh_password', 'password', 'pwd', 'pass',
        'ssh_key_file', 'key_file', 'private_key',
        'token', 'auth', 'secret'
    ]
    
    for field in sensitive_fields:
        if field in masked:
            if field == 'ssh_password' and isinstance(masked[field], str):
                if masked[field].startswith('enc:'):
                    masked[field] = 'enc:***'
                else:
                    masked[field] = '***'
            else:
                masked[field] = '***'
    
    return masked


class SecureLogger:
    """安全日志记录器包装器"""
    
    def __init__(self, logger_name: str = __name__):
        self.logger = logging.getLogger(logger_name)
        self.filter = SensitiveDataFilter()
        self.logger.addFilter(self.filter)
    
    def debug(self, message: str, *args, **kwargs):
        """安全调试日志"""
        self.logger.debug(self._sanitize(message), *args, **kwargs)
    
    def info(self, message: str, *args, **kwargs):
        """安全信息日志"""
        self.logger.info(self._sanitize(message), *args, **kwargs)
    
    def warning(self, message: str, *args, **kwargs):
        """安全警告日志"""
        self.logger.warning(self._sanitize(message), *args, **kwargs)
    
    def error(self, message: str, *args, **kwargs):
        """安全错误日志"""
        self.logger.error(self._sanitize(message), *args, **kwargs)
    
    def critical(self, message: str, *args, **kwargs):
        """安全严重错误日志"""
        self.logger.critical(self._sanitize(message), *args, **kwargs)
    
    def _sanitize(self, message: str) -> str:
        """清理消息中的敏感数据"""
        return self.filter._sanitize_data(str(message))


# 全局安全日志记录器实例
secure_logger = SecureLogger(__name__)