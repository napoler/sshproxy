#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
SSHProxy Web管理接口

提供REST API管理界面，用于Docker环境下的隧道管理。
支持隧道CRUD操作、状态监控、日志查看等功能。

作者: SSHProxy团队
版本: 1.0.0
"""

import logging
import os
import threading
import time

from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS
from flask_httpauth import HTTPBasicAuth

# 获取logger
logger = logging.getLogger('sshproxy.web')

# HTTP Basic Auth 实例
auth = HTTPBasicAuth()

# 用户凭证（从环境变量加载）
_web_username = ""
_web_password = ""


def _init_auth():
    """初始化 HTTP Basic 认证凭证"""
    global _web_username, _web_password
    _web_username = os.environ.get('SSHPROXY_WEB_USERNAME', '')
    _web_password = os.environ.get('SSHPROXY_WEB_PASSWORD', '')

    if not _web_username or not _web_password:
        logger.warning("SSHPROXY_WEB_USERNAME 或 SSHPROXY_WEB_PASSWORD 未设置，Web管理界面无需认证（不安全！）")
    else:
        logger.info(f"Web管理界面 HTTP Basic 认证已启用，用户名: {_web_username}")


@auth.verify_password
def verify_password(username, password):
    """验证 HTTP Basic 认证凭证"""
    # 如果未配置认证，则拒绝访问（安全加固）
    if not _web_username or not _web_password:
        logger.error("Web管理界面认证未配置，拒绝访问。请设置 SSHPROXY_WEB_USERNAME 和 SSHPROXY_WEB_PASSWORD 环境变量。")
        return False
    return username == _web_username and password == _web_password

# 全局TunnelManager实例（由main.py设置）
_tunnel_manager = None
_config_manager = None


def _sanitize_error_message(error: str) -> str:
    """过滤错误信息中的敏感细节，防止信息泄露"""
    # 敏感信息模式
    sensitive_patterns = [
        (r'password["\']?\s*[:=]\s*["\']?[^"\'\s]+', 'password=***'),
        (r'token["\']?\s*[:=]\s*["\']?[^"\'\s]+', 'token=***'),
        (r'key["\']?\s*[:=]\s*["\']?[^"\'\s]+', 'key=***'),
        (r'secret["\']?\s*[:=]\s*["\']?[^"\'\s]+', 'secret=***'),
        (r'api[_-]?key["\']?\s*[:=]\s*["\']?[^"\'\s]+', 'api_key=***'),
        (r'/[^\s]*\.pem"', '/***.pem"'),
        (r'/[^\s]*id_rsa"', '/***.id_rsa"'),
        (r'Connection refused', '连接失败'),
        (r'Timeout', '连接超时'),
        (r'Authentication failed', '认证失败'),
    ]
    import re
    result = str(error)
    for pattern, replacement in sensitive_patterns:
        result = re.sub(pattern, replacement, result, flags=re.IGNORECASE)
    # 限制错误消息长度，防止DoS
    if len(result) > 200:
        result = result[:200] + '...'
    return result


def create_app(tunnel_manager=None, config_manager=None) -> Flask:
    """创建Flask应用"""
    global _tunnel_manager, _config_manager

    app = Flask(__name__, static_folder='../static', static_url_path='')

    # CORS配置：仅允许配置的来源，防止跨站请求攻击
    allowed_origins = os.environ.get('SSHPROXY_CORS_ORIGINS', '')
    if allowed_origins:
        origins = [o.strip() for o in allowed_origins.split(',') if o.strip()]
        CORS(app, origins=origins)
        logger.info(f"CORS已配置，仅允许: {origins}")
    else:
        # 无配置时仅允许同源请求（更安全的默认行为）
        CORS(app, resources={r"/api/*": {"origins": []}})
        logger.warning("CORS未配置，已禁用跨域请求（仅同源）")

    if tunnel_manager:
        _tunnel_manager = tunnel_manager
    if config_manager:
        _config_manager = config_manager

    # 初始化 HTTP Basic 认证
    _init_auth()

    # 注册路由
    register_routes(app)

    return app


def register_routes(app: Flask):
    """注册所有路由"""

    # ==================== 静态文件 ====================

    @app.route('/')
    def index():
        """返回管理页面"""
        return send_from_directory(
            os.path.join(os.path.dirname(__file__), '..', 'static'),
            'index.html'
        )

    @app.route('/static/<path:filename>')
    def serve_static(filename):
        """提供静态文件服务"""
        return send_from_directory(
            os.path.join(os.path.dirname(__file__), '..', 'static'),
            filename
        )

    # ==================== 健康检查 ====================

    @app.route('/api/health')
    def health_check():
        """健康检查"""
        return jsonify({
            "status": "healthy",
            "service": "sshproxy-web-manager",
            "version": "1.0.0",
            "timestamp": time.time()
        })

    # ==================== 隧道管理 ====================

    @auth.login_required
    @app.route('/api/tunnels', methods=['GET'])
    def get_tunnels():
        """获取所有隧道列表"""
        try:
            if _tunnel_manager is None:
                return jsonify({
                    "success": False,
                    "error": "TunnelManager not initialized"
                }), 500

            tunnels = _tunnel_manager.get_all_status()
            return jsonify({
                "success": True,
                "data": tunnels,
                "count": len(tunnels)
            })
        except Exception as e:
            logger.error(f"获取隧道列表失败: {e}")
            return jsonify({
                "success": False,
                "error": _sanitize_error_message(str(e))
            }), 500

    @app.route('/api/tunnel-types', methods=['GET'])
    def get_tunnel_types():
        """获取代理类型说明"""
        return jsonify({
            "success": True,
            "data": [
                {
                    "type": "local",
                    "name": "本地端口转发",
                    "description": "适用于访问远程服务器的单个服务（如数据库、SSH）",
                    "requires_remote": True,
                    "example": "需要直接连接远程服务器的特定端口"
                },
                {
                    "type": "socks5",
                    "name": "SOCKS5代理",
                    "description": "适用于需要通过代理访问多个不同目标的情况",
                    "requires_remote": False,
                    "example": "浏览器、命令行工具需要动态访问多个远程地址"
                },
                {
                    "type": "http",
                    "name": "HTTP代理",
                    "description": "适用于HTTP/HTTPS流量代理",
                    "requires_remote": False,
                    "example": "浏览器或应用仅支持HTTP代理时使用"
                }
            ]
        })

    @auth.login_required
    @app.route('/api/tunnels/<tunnel_name>', methods=['GET'])
    def get_tunnel(tunnel_name: str):
        """获取指定隧道详情"""
        try:
            if _tunnel_manager is None:
                return jsonify({
                    "success": False,
                    "error": "TunnelManager not initialized"
                }), 500

            tunnel = _tunnel_manager.get_tunnel(tunnel_name)
            if tunnel is None:
                return jsonify({
                    "success": False,
                    "error": f"Tunnel '{tunnel_name}' not found"
                }), 404

            status = _tunnel_manager.get_tunnel_status(tunnel_name)
            return jsonify({
                "success": True,
                "data": {
                    "name": tunnel_name,
                    "status": status.value if status else "UNKNOWN",
                    "config": {
                        "ssh_host": tunnel.config.ssh_host,
                        "ssh_port": tunnel.config.ssh_port,
                        "ssh_username": tunnel.config.ssh_username,
                        "local_host": tunnel.config.local_host,
                        "local_port": tunnel.config.local_port,
                        "remote_host": tunnel.config.remote_host,
                        "remote_port": tunnel.config.remote_port,
                        "tunnel_type": tunnel.config.tunnel_type,
                        "auto_start": tunnel.config.auto_start,
                        "auto_reconnect": tunnel.config.auto_reconnect
                    },
                    "error": tunnel.error_message
                }
            })
        except Exception as e:
            logger.error(f"获取隧道详情失败: {e}")
            return jsonify({
                "success": False,
                "error": _sanitize_error_message(str(e))
            }), 500

    @auth.login_required
    @app.route('/api/tunnels', methods=['POST'])
    def create_tunnel():
        """创建新隧道"""
        try:
            if _tunnel_manager is None or _config_manager is None:
                return jsonify({
                    "success": False,
                    "error": "Manager not initialized"
                }), 500

            data = request.get_json()
            if not data:
                return jsonify({
                    "success": False,
                    "error": "No data provided"
                }), 400

            # 验证必需字段
            required_fields = ['name', 'ssh_host', 'ssh_port', 'ssh_username',
                               'local_port', 'remote_host', 'remote_port']
            for field in required_fields:
                if field not in data:
                    return jsonify({
                        "success": False,
                        "error": f"Missing required field: {field}"
                    }), 400

            # 创建隧道配置
            from .ssh_tunnel import TunnelConfig
            tunnel_config = TunnelConfig(
                name=data['name'],
                ssh_host=data['ssh_host'],
                ssh_port=data.get('ssh_port', 22),
                ssh_username=data['ssh_username'],
                ssh_password=data.get('ssh_password', ''),
                ssh_key_file=data.get('ssh_key_file', ''),
                local_host=data.get('local_host', '127.0.0.1'),
                local_port=data['local_port'],
                remote_host=data.get('remote_host', ''),
                remote_port=data.get('remote_port', 0),
                tunnel_type=data.get('tunnel_type', 'local'),
                auto_start=data.get('auto_start', False),
                auto_reconnect=data.get('auto_reconnect', True),
                ssh_timeout=data.get('ssh_timeout', 10),
                ssh_banner_timeout=data.get('ssh_banner_timeout', 15),
                ssh_auth_timeout=data.get('ssh_auth_timeout', 15),
                socket_timeout=data.get('socket_timeout', 30),
                keepalive_interval=data.get('keepalive_interval', 10),
                health_check_interval=data.get('health_check_interval', 30),
                ha_mode=data.get('ha_mode', 'disabled'),
                ha_group_id=data.get('ha_group_id', ''),
                ha_priority=data.get('ha_priority', 100),
                ha_health_check_type=data.get('ha_health_check_type', 'port'),
                ha_health_check_url=data.get('ha_health_check_url', ''),
                ha_failover_threshold=data.get('ha_failover_threshold', 3),
                ha_recovery_threshold=data.get('ha_recovery_threshold', 2),
                ha_bind_local_address=data.get('ha_bind_local_address', ''),
            )

            # 添加到管理器
            if not _tunnel_manager.add_tunnel(tunnel_config):
                return jsonify({
                    "success": False,
                    "error": "Tunnel already exists or failed to add"
                }), 400

            # 保存到配置文件
            config = _config_manager.load_config()
            tunnel_dict = {
                "name": tunnel_config.name,
                "ssh_host": tunnel_config.ssh_host,
                "ssh_port": tunnel_config.ssh_port,
                "ssh_username": tunnel_config.ssh_username,
                "ssh_password": tunnel_config.ssh_password,
                "ssh_key_file": tunnel_config.ssh_key_file,
                "local_host": tunnel_config.local_host,
                "local_port": tunnel_config.local_port,
                "remote_host": tunnel_config.remote_host,
                "remote_port": tunnel_config.remote_port,
                "tunnel_type": tunnel_config.tunnel_type,
                "auto_start": tunnel_config.auto_start,
                "auto_reconnect": tunnel_config.auto_reconnect,
                "ssh_timeout": tunnel_config.ssh_timeout,
                "ssh_banner_timeout": tunnel_config.ssh_banner_timeout,
                "ssh_auth_timeout": tunnel_config.ssh_auth_timeout,
                "socket_timeout": tunnel_config.socket_timeout,
                "keepalive_interval": tunnel_config.keepalive_interval,
                "health_check_interval": tunnel_config.health_check_interval,
            }
            config.setdefault('tunnels', []).append(tunnel_dict)
            _config_manager.save_config(config)

            logger.info(f"隧道 '{tunnel_config.name}' 创建成功")
            return jsonify({
                "success": True,
                "message": f"Tunnel '{tunnel_config.name}' created successfully",
                "data": tunnel_dict
            }), 201

        except Exception as e:
            logger.error(f"创建隧道失败: {e}")
            return jsonify({
                "success": False,
                "error": _sanitize_error_message(str(e))
            }), 500

    @auth.login_required
    @app.route('/api/tunnels/<tunnel_name>', methods=['PUT'])
    def update_tunnel(tunnel_name: str):
        """更新隧道配置"""
        try:
            if _tunnel_manager is None or _config_manager is None:
                return jsonify({
                    "success": False,
                    "error": "Manager not initialized"
                }), 500

            data = request.get_json()
            if not data:
                return jsonify({
                    "success": False,
                    "error": "No data provided"
                }), 400

            # 获取现有隧道
            tunnel = _tunnel_manager.get_tunnel(tunnel_name)
            if tunnel is None:
                return jsonify({
                    "success": False,
                    "error": f"Tunnel '{tunnel_name}' not found"
                }), 404

            # 更新配置
            config = tunnel.config
            updateable_fields = [
                'ssh_host', 'ssh_port', 'ssh_username', 'ssh_password',
                'ssh_key_file', 'local_host', 'local_port', 'remote_host',
                'remote_port', 'tunnel_type', 'auto_start', 'auto_reconnect',
                'ssh_timeout', 'ssh_banner_timeout', 'ssh_auth_timeout',
                'socket_timeout', 'keepalive_interval', 'health_check_interval'
            ]

            # 先停止隧道
            status = _tunnel_manager.get_tunnel_status(tunnel_name)
            was_running = status and status.value == "已连接"
            if was_running:
                _tunnel_manager.stop_tunnel(tunnel_name)

            # 更新配置
            for field in updateable_fields:
                if field in data:
                    setattr(config, field, data[field])

            # 重新添加隧道
            _tunnel_manager.remove_tunnel(tunnel_name)
            _tunnel_manager.add_tunnel(config)

            # 更新配置文件
            config_data = _config_manager.load_config()
            for i, t in enumerate(config_data.get('tunnels', [])):
                if t['name'] == tunnel_name:
                    for field in updateable_fields:
                        if field in data:
                            t[field] = data[field]
                    break
            _config_manager.save_config(config_data)

            logger.info(f"隧道 '{tunnel_name}' 更新成功")
            return jsonify({
                "success": True,
                "message": f"Tunnel '{tunnel_name}' updated successfully"
            })

        except Exception as e:
            logger.error(f"更新隧道失败: {e}")
            return jsonify({
                "success": False,
                "error": _sanitize_error_message(str(e))
            }), 500

    @auth.login_required
    @app.route('/api/tunnels/<tunnel_name>', methods=['DELETE'])
    def delete_tunnel(tunnel_name: str):
        """删除隧道"""
        try:
            if _tunnel_manager is None or _config_manager is None:
                return jsonify({
                    "success": False,
                    "error": "Manager not initialized"
                }), 500

            # 停止并移除隧道
            if not _tunnel_manager.remove_tunnel(tunnel_name):
                return jsonify({
                    "success": False,
                    "error": f"Tunnel '{tunnel_name}' not found"
                }), 404

            # 从配置文件删除
            config = _config_manager.load_config()
            config['tunnels'] = [t for t in config.get('tunnels', [])
                                if t['name'] != tunnel_name]
            _config_manager.save_config(config)

            logger.info(f"隧道 '{tunnel_name}' 删除成功")
            return jsonify({
                "success": True,
                "message": f"Tunnel '{tunnel_name}' deleted successfully"
            })

        except Exception as e:
            logger.error(f"删除隧道失败: {e}")
            return jsonify({
                "success": False,
                "error": _sanitize_error_message(str(e))
            }), 500

    # ==================== 隧道控制 ====================

    @auth.login_required
    @app.route('/api/tunnels/<tunnel_name>/start', methods=['POST'])
    def start_tunnel(tunnel_name: str):
        """启动隧道"""
        try:
            if _tunnel_manager is None:
                return jsonify({
                    "success": False,
                    "error": "TunnelManager not initialized"
                }), 500

            if not _tunnel_manager.get_tunnel(tunnel_name):
                return jsonify({
                    "success": False,
                    "error": f"Tunnel '{tunnel_name}' not found"
                }), 404

            success = _tunnel_manager.start_tunnel(tunnel_name)
            if success:
                logger.info(f"隧道 '{tunnel_name}' 启动成功")
                return jsonify({
                    "success": True,
                    "message": f"Tunnel '{tunnel_name}' started successfully"
                })
            else:
                return jsonify({
                    "success": False,
                    "error": f"Failed to start tunnel '{tunnel_name}'"
                }), 500

        except Exception as e:
            logger.error(f"启动隧道失败: {e}")
            return jsonify({
                "success": False,
                "error": _sanitize_error_message(str(e))
            }), 500

    @auth.login_required
    @app.route('/api/tunnels/<tunnel_name>/stop', methods=['POST'])
    def stop_tunnel(tunnel_name: str):
        """停止隧道"""
        try:
            if _tunnel_manager is None:
                return jsonify({
                    "success": False,
                    "error": "TunnelManager not initialized"
                }), 500

            success = _tunnel_manager.stop_tunnel(tunnel_name)
            if success:
                logger.info(f"隧道 '{tunnel_name}' 停止成功")
                return jsonify({
                    "success": True,
                    "message": f"Tunnel '{tunnel_name}' stopped successfully"
                })
            else:
                return jsonify({
                    "success": False,
                    "error": f"Failed to stop tunnel '{tunnel_name}'"
                }), 500

        except Exception as e:
            logger.error(f"停止隧道失败: {e}")
            return jsonify({
                "success": False,
                "error": _sanitize_error_message(str(e))
            }), 500

    @auth.login_required
    @app.route('/api/tunnels/<tunnel_name>/restart', methods=['POST'])
    def restart_tunnel(tunnel_name: str):
        """重启隧道"""
        try:
            if _tunnel_manager is None:
                return jsonify({
                    "success": False,
                    "error": "TunnelManager not initialized"
                }), 500

            # 停止隧道
            _tunnel_manager.stop_tunnel(tunnel_name)
            time.sleep(0.5)

            # 启动隧道
            success = _tunnel_manager.start_tunnel(tunnel_name)
            if success:
                logger.info(f"隧道 '{tunnel_name}' 重启成功")
                return jsonify({
                    "success": True,
                    "message": f"Tunnel '{tunnel_name}' restarted successfully"
                })
            else:
                return jsonify({
                    "success": False,
                    "error": f"Failed to restart tunnel '{tunnel_name}'"
                }), 500

        except Exception as e:
            logger.error(f"重启隧道失败: {e}")
            return jsonify({
                "success": False,
                "error": _sanitize_error_message(str(e))
            }), 500

    @auth.login_required
    @app.route('/api/tunnels/start-all', methods=['POST'])
    def start_all_tunnels():
        """启动所有隧道"""
        try:
            if _tunnel_manager is None:
                return jsonify({
                    "success": False,
                    "error": "TunnelManager not initialized"
                }), 500

            count = _tunnel_manager.start_all()
            logger.info(f"批量启动隧道: {count} 个成功")
            return jsonify({
                "success": True,
                "message": f"{count} tunnels started successfully",
                "count": count
            })

        except Exception as e:
            logger.error(f"批量启动隧道失败: {e}")
            return jsonify({
                "success": False,
                "error": _sanitize_error_message(str(e))
            }), 500

    @auth.login_required
    @app.route('/api/tunnels/stop-all', methods=['POST'])
    def stop_all_tunnels():
        """停止所有隧道"""
        try:
            if _tunnel_manager is None:
                return jsonify({
                    "success": False,
                    "error": "TunnelManager not initialized"
                }), 500

            _tunnel_manager.stop_all()
            logger.info("所有隧道已停止")
            return jsonify({
                "success": True,
                "message": "All tunnels stopped"
            })

        except Exception as e:
            logger.error(f"批量停止隧道失败: {e}")
            return jsonify({
                "success": False,
                "error": _sanitize_error_message(str(e))
            }), 500

    # ==================== 端口检查 ====================

    @auth.login_required
    @app.route('/api/ports/check', methods=['GET'])
    def check_port():
        """检查端口是否被占用"""
        try:
            host = request.args.get('host', '127.0.0.1')
            port = request.args.get('port', type=int)

            if not port or not (1 <= port <= 65535):
                return jsonify({
                    "success": False,
                    "error": "Port must be between 1 and 65535"
                }), 400

            from .ssh_tunnel import PortChecker, PortInfo
            port_info = PortChecker.check_port_occupied(host, port)

            return jsonify({
                "success": True,
                "data": {
                    "port": port_info.port,
                    "is_occupied": port_info.is_occupied,
                    "process_name": port_info.process_name,
                    "process_id": port_info.process_id,
                    "process_cmdline": port_info.process_cmdline
                }
            })

        except Exception as e:
            logger.error(f"端口检查失败: {e}")
            return jsonify({
                "success": False,
                "error": _sanitize_error_message(str(e))
            }), 500

    @auth.login_required
    @app.route('/api/ports/find-available', methods=['GET'])
    def find_available_port():
        """查找可用端口"""
        try:
            host = request.args.get('host', '127.0.0.1')
            start_port = request.args.get('start_port', 8000, type=int)

            from .ssh_tunnel import PortChecker
            port = PortChecker.find_available_port(host, start_port)

            if port:
                return jsonify({
                    "success": True,
                    "data": {"port": port}
                })
            else:
                return jsonify({
                    "success": False,
                    "error": "No available port found"
                }), 404

        except Exception as e:
            logger.error(f"查找可用端口失败: {e}")
            return jsonify({
                "success": False,
                "error": _sanitize_error_message(str(e))
            }), 500

    # ==================== 日志查询 ====================

    @auth.login_required
    @app.route('/api/logs', methods=['GET'])
    def get_logs():
        """获取日志内容"""
        try:
            lines = request.args.get('lines', 100, type=int)
            level = request.args.get('level', 'INFO')

            # 防止无上限读取
            lines = min(max(1, lines), 10000)

            log_dir = os.environ.get("SSHPROXY_LOG_DIR", "logs")
            log_file = os.path.join(log_dir, "sshproxy.log")

            if not os.path.exists(log_file):
                return jsonify({
                    "success": True,
                    "data": [],
                    "message": "No log file found"
                })

            # 读取日志
            with open(log_file, 'r', encoding='utf-8') as f:
                all_lines = f.readlines()

            # 过滤日志级别
            level_map = {
                'DEBUG': 0,
                'INFO': 1,
                'WARNING': 2,
                'ERROR': 3
            }
            min_level = level_map.get(level.upper(), 1)

            filtered_lines = []
            for line in reversed(all_lines):
                if len(filtered_lines) >= lines:
                    break
                if any(f" - {l} - " in line for l in ['DEBUG', 'INFO', 'WARNING', 'ERROR']):
                    for l, lnum in level_map.items():
                        if l in line and lnum >= min_level:
                            filtered_lines.append(line.strip())
                            break

            return jsonify({
                "success": True,
                "data": filtered_lines,
                "count": len(filtered_lines)
            })

        except Exception as e:
            logger.error(f"获取日志失败: {e}")
            return jsonify({
                "success": False,
                "error": _sanitize_error_message(str(e))
            }), 500

    # ==================== 配置管理 ====================

    @auth.login_required
    @app.route('/api/config', methods=['GET'])
    def get_config():
        """获取配置"""
        try:
            if _config_manager is None:
                return jsonify({
                    "success": False,
                    "error": "ConfigManager not initialized"
                }), 500

            config = _config_manager.load_config()
            # 隐藏密码
            for tunnel in config.get('tunnels', []):
                if 'ssh_password' in tunnel and tunnel['ssh_password']:
                    if tunnel['ssh_password'].startswith('enc:'):
                        tunnel['ssh_password'] = '***'
                    else:
                        tunnel['ssh_password'] = '***'

            return jsonify({
                "success": True,
                "data": config
            })

        except Exception as e:
            logger.error(f"获取配置失败: {e}")
            return jsonify({
                "success": False,
                "error": _sanitize_error_message(str(e))
            }), 500

    @auth.login_required
    @app.route('/api/config/settings', methods=['GET'])
    def get_settings():
        """获取设置"""
        try:
            if _config_manager is None:
                return jsonify({
                    "success": False,
                    "error": "ConfigManager not initialized"
                }), 500

            settings = _config_manager.get_settings()
            return jsonify({
                "success": True,
                "data": settings
            })

        except Exception as e:
            logger.error(f"获取设置失败: {e}")
            return jsonify({
                "success": False,
                "error": _sanitize_error_message(str(e))
            }), 500

    @auth.login_required
    @app.route('/api/config/settings', methods=['PUT'])
    def update_settings():
        """更新设置"""
        try:
            if _config_manager is None:
                return jsonify({
                    "success": False,
                    "error": "ConfigManager not initialized"
                }), 500

            data = request.get_json()
            if not data:
                return jsonify({
                    "success": False,
                    "error": "No data provided"
                }), 400

            _config_manager.save_settings(data)
            logger.info("设置更新成功")
            return jsonify({
                "success": True,
                "message": "Settings updated successfully"
            })

        except Exception as e:
            logger.error(f"更新设置失败: {e}")
            return jsonify({
                "success": False,
                "error": _sanitize_error_message(str(e))
            }), 500

    # ==================== 统计信息 ====================

    @auth.login_required
    @app.route('/api/stats', methods=['GET'])
    def get_stats():
        """获取统计信息"""
        try:
            if _tunnel_manager is None:
                return jsonify({
                    "success": False,
                    "error": "TunnelManager not initialized"
                }), 500

            all_status = _tunnel_manager.get_all_status()
            stats = {
                "total": len(all_status),
                "connected": sum(1 for s in all_status.values()
                                if s['status'] == '已连接'),
                "stopped": sum(1 for s in all_status.values()
                              if s['status'] == '已停止'),
                "error": sum(1 for s in all_status.values()
                           if s['status'] == '错误'),
                "connecting": sum(1 for s in all_status.values()
                                if s['status'] == '连接中')
            }

            return jsonify({
                "success": True,
                "data": stats
            })

        except Exception as e:
            logger.error(f"获取统计信息失败: {e}")
            return jsonify({
                "success": False,
                "error": _sanitize_error_message(str(e))
            }), 500


def run_web_manager(tunnel_manager, config_manager, host='0.0.0.0', port=8081, debug=False):
    """运行Web管理服务"""
    global _tunnel_manager, _config_manager
    _tunnel_manager = tunnel_manager
    _config_manager = config_manager

    app = create_app()
    logger.info(f"Web管理服务启动在 http://{host}:{port}")
    logger.info(f"管理界面地址: http://{host}:{port}/")

    # 使用threading运行Flask
    def run():
        app.run(host=host, port=port, debug=debug, use_reloader=False)

    thread = threading.Thread(target=run, daemon=True)
    thread.start()

    return thread
