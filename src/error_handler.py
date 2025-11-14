#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
错误处理和恢复工具

提供统一的错误处理、重试机制和错误恢复功能。
"""

import time
import functools
import logging
import traceback
from typing import Callable, Any, Optional, Dict, Type, Union
from enum import Enum


class ErrorSeverity(Enum):
    """错误严重程度"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class RetryPolicy:
    """重试策略"""
    
    def __init__(
        self,
        max_attempts: int = 3,
        base_delay: float = 1.0,
        max_delay: float = 60.0,
        exponential_base: float = 2.0,
        jitter: bool = True
    ):
        self.max_attempts = max_attempts
        self.base_delay = base_delay
        self.max_delay = max_delay
        self.exponential_base = exponential_base
        self.jitter = jitter
    
    def get_delay(self, attempt: int) -> float:
        """计算重试延迟"""
        delay = self.base_delay * (self.exponential_base ** (attempt - 1))
        delay = min(delay, self.max_delay)
        
        if self.jitter:
            # 添加随机抖动，避免雷群效应
            import random
            delay *= (0.5 + random.random() * 0.5)
        
        return delay


class CircuitBreaker:
    """熔断器"""
    
    def __init__(
        self,
        failure_threshold: int = 5,
        recovery_timeout: float = 60.0,
        expected_exception: Type[Exception] = Exception
    ):
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.expected_exception = expected_exception
        
        self.failure_count = 0
        self.last_failure_time = None
        self.state = "CLOSED"  # CLOSED, OPEN, HALF_OPEN
    
    def __call__(self, func: Callable) -> Callable:
        """装饰器"""
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            if self.state == "OPEN":
                if self._should_attempt_reset():
                    self.state = "HALF_OPEN"
                else:
                    raise Exception("Circuit breaker is OPEN")
            
            try:
                result = func(*args, **kwargs)
                self._on_success()
                return result
            except self.expected_exception as e:
                self._on_failure()
                raise e
        
        return wrapper
    
    def _should_attempt_reset(self) -> bool:
        """是否应该尝试重置熔断器"""
        return (
            self.last_failure_time and
            time.time() - self.last_failure_time >= self.recovery_timeout
        )
    
    def _on_success(self):
        """成功时的处理"""
        self.failure_count = 0
        self.state = "CLOSED"
    
    def _on_failure(self):
        """失败时的处理"""
        self.failure_count += 1
        self.last_failure_time = time.time()
        
        if self.failure_count >= self.failure_threshold:
            self.state = "OPEN"


class ErrorHandler:
    """统一错误处理器"""
    
    def __init__(self, logger: Optional[logging.Logger] = None):
        self.logger = logger or logging.getLogger(__name__)
        self.error_handlers: Dict[Type[Exception], Callable] = {}
        self.error_stats: Dict[str, int] = {}
    
    def register_handler(self, exception_type: Type[Exception], handler: Callable):
        """注册错误处理器"""
        self.error_handlers[exception_type] = handler
    
    def handle_error(
        self,
        error: Exception,
        context: str = "",
        severity: ErrorSeverity = ErrorSeverity.MEDIUM,
        reraise: bool = True
    ) -> Optional[Any]:
        """处理错误"""
        error_type = type(error).__name__
        error_msg = str(error)
        
        # 记录错误统计
        self.error_stats[error_type] = self.error_stats.get(error_type, 0) + 1
        
        # 记录错误日志
        log_message = f"{context}: {error_type}: {error_msg}"
        
        if severity == ErrorSeverity.CRITICAL:
            self.logger.critical(log_message, exc_info=True)
        elif severity == ErrorSeverity.HIGH:
            self.logger.error(log_message, exc_info=True)
        elif severity == ErrorSeverity.MEDIUM:
            self.logger.warning(log_message)
        else:
            self.logger.info(log_message)
        
        # 尝试使用注册的处理器
        handler = self.error_handlers.get(type(error))
        if handler:
            try:
                return handler(error, context)
            except Exception as handler_error:
                self.logger.error(f"Error handler failed: {handler_error}")
        
        if reraise:
            raise error
        
        return None
    
    def get_error_stats(self) -> Dict[str, int]:
        """获取错误统计"""
        return self.error_stats.copy()


# 全局错误处理器实例
global_error_handler = ErrorHandler()


def retry(
    policy: Optional[RetryPolicy] = None,
    exceptions: Union[Type[Exception], tuple] = Exception,
    on_retry: Optional[Callable[[Exception, int], None]] = None
):
    """重试装饰器"""
    if policy is None:
        policy = RetryPolicy()
    
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            last_exception = None
            
            for attempt in range(1, policy.max_attempts + 1):
                try:
                    return func(*args, **kwargs)
                except exceptions as e:
                    last_exception = e
                    
                    if attempt == policy.max_attempts:
                        # 最后一次尝试失败
                        global_error_handler.handle_error(
                            e,
                            f"{func.__name__} (final attempt {attempt})",
                            ErrorSeverity.HIGH,
                            reraise=False
                        )
                        raise e
                    
                    # 记录重试
                    delay = policy.get_delay(attempt)
                    global_error_handler.logger.warning(
                        f"{func.__name__} failed (attempt {attempt}/{policy.max_attempts}), "
                        f"retrying in {delay:.2f}s: {e}"
                    )
                    
                    if on_retry:
                        on_retry(e, attempt)
                    
                    time.sleep(delay)
            
            # 理论上不会到达这里
            if last_exception:
                raise last_exception
        
        return wrapper
    return decorator


def safe_execute(
    func: Callable,
    *args,
    default_return: Any = None,
    context: str = "",
    severity: ErrorSeverity = ErrorSeverity.MEDIUM,
    **kwargs
) -> Any:
    """安全执行函数"""
    try:
        return func(*args, **kwargs)
    except Exception as e:
        global_error_handler.handle_error(e, context or func.__name__, severity, reraise=False)
        return default_return


def circuit_breaker(
    failure_threshold: int = 5,
    recovery_timeout: float = 60.0,
    expected_exception: Type[Exception] = Exception
):
    """熔断器装饰器"""
    cb = CircuitBreaker(failure_threshold, recovery_timeout, expected_exception)
    return cb


def handle_errors(
    context: str = "",
    severity: ErrorSeverity = ErrorSeverity.MEDIUM,
    default_return: Any = None,
    reraise: bool = False
):
    """错误处理装饰器"""
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            try:
                return func(*args, **kwargs)
            except Exception as e:
                if reraise:
                    raise e
                return global_error_handler.handle_error(
                    e, context or func.__name__, severity, reraise=False
                ) or default_return
        return wrapper
    return decorator


class ErrorContext:
    """错误上下文管理器"""
    
    def __init__(
        self,
        context: str,
        severity: ErrorSeverity = ErrorSeverity.MEDIUM,
        reraise: bool = True
    ):
        self.context = context
        self.severity = severity
        self.reraise = reraise
    
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        if exc_type is not None:
            global_error_handler.handle_error(
                exc_val, self.context, self.severity, self.reraise
            )
        return not self.reraise  # 如果不重新抛出异常，返回True抑制异常


# 便捷函数
def safe_socket_operation(operation: Callable, *args, **kwargs):
    """安全的socket操作"""
    return safe_execute(
        operation,
        *args,
        context="Socket operation",
        severity=ErrorSeverity.MEDIUM,
        **kwargs
    )


def safe_ssh_operation(operation: Callable, *args, **kwargs):
    """安全的SSH操作"""
    return safe_execute(
        operation,
        *args,
        context="SSH operation",
        severity=ErrorSeverity.HIGH,
        **kwargs
    )


def safe_file_operation(operation: Callable, *args, **kwargs):
    """安全的文件操作"""
    return safe_execute(
        operation,
        *args,
        context="File operation",
        severity=ErrorSeverity.MEDIUM,
        **kwargs
    )


# 注册默认错误处理器
def _register_default_handlers():
    """注册默认错误处理器"""
    
    def handle_connection_error(error: Exception, context: str):
        """处理连接错误"""
        return {
            "error_type": "connection_error",
            "message": str(error),
            "retry_suggested": True
        }
    
    def handle_timeout_error(error: Exception, context: str):
        """处理超时错误"""
        return {
            "error_type": "timeout_error",
            "message": str(error),
            "retry_suggested": True
        }
    
    def handle_permission_error(error: Exception, context: str):
        """处理权限错误"""
        return {
            "error_type": "permission_error",
            "message": str(error),
            "retry_suggested": False
        }
    
    global_error_handler.register_handler(ConnectionError, handle_connection_error)
    global_error_handler.register_handler(TimeoutError, handle_timeout_error)
    global_error_handler.register_handler(PermissionError, handle_permission_error)


# 自动注册默认处理器
_register_default_handlers()