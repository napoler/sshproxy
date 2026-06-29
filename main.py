#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
SSH隧道管理器主程序入口

作者: SSH隧道管理器团队
版本: 1.0.0
许可证: MIT
"""

import sys
import os
import argparse
import logging
import signal
import time
from pathlib import Path

# 添加src目录到Python路径
project_root = Path(__file__).parent
src_path = project_root / "src"
sys.path.insert(0, str(src_path))

# PyQt5 延迟导入，只有在需要 GUI 时才导入
from src.logger import logger
from src.config_manager import ConfigManager


def setup_environment():
    """设置运行环境"""
    # 检查是否为安装版本（通过环境变量判断）
    config_dir = os.environ.get("SSHPROXY_CONFIG_DIR")
    log_dir = os.environ.get("SSHPROXY_LOG_DIR")
    
    if config_dir and log_dir:
        # 安装版本：使用系统目录
        # 确保目录存在（如果权限允许）
        try:
            os.makedirs(config_dir, exist_ok=True)
            os.makedirs(log_dir, exist_ok=True)
        except PermissionError:
            # 如果没有权限创建目录，至少确保环境变量设置正确
            pass
    else:
        # 开发版本：使用相对路径
        directories = ["config", "logs", "docs"]
        for directory in directories:
            Path(project_root / directory).mkdir(exist_ok=True)
        
        # 设置环境变量
        os.environ.setdefault("SSHPROXY_CONFIG_DIR", str(project_root / "config"))
        os.environ.setdefault("SSHPROXY_LOG_DIR", str(project_root / "logs"))
    
    # 解决OpenGL警告问题
    # 优先使用环境变量设置，仅在未设置时使用默认值
    # Docker 环境中应设置 QT_QPA_PLATFORM=offscreen
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    os.environ.setdefault("QT_OPENGL", "software")
    os.environ.setdefault("QT_XCB_FORCE_SOFTWARE_OPENGL", "1")
    os.environ.setdefault("LIBGL_ALWAYS_SOFTWARE", "1")


def parse_arguments():
    """解析命令行参数"""
    parser = argparse.ArgumentParser(
        description="SSH隧道管理器 - 图形化SSH端口转发管理工具",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例用法:
  %(prog)s                    # 启动GUI界面
  %(prog)s --debug           # 启用调试模式
  %(prog)s --config custom.json  # 使用自定义配置文件
  %(prog)s --version         # 显示版本信息
        """
    )
    
    parser.add_argument(
        "--version", 
        action="version", 
        version="SSH隧道管理器 v1.0.0"
    )
    
    parser.add_argument(
        "--debug", 
        action="store_true",
        help="启用调试模式，显示详细日志"
    )
    
    parser.add_argument(
        "--config", 
        type=str,
        default="config/tunnels.json",
        help="指定配置文件路径 (默认: config/tunnels.json)"
    )
    
    parser.add_argument(
        "--log-level",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        default="INFO",
        help="设置日志级别 (默认: INFO)"
    )
    
    parser.add_argument(
        "--no-gui",
        action="store_true",
        help="不启动GUI界面（用于测试和脚本调用）"
    )
    
    parser.add_argument(
        "--auto-start",
        action="store_true",
        help="自动启动所有标记为auto_start的隧道"
    )

    parser.add_argument(
        "--web-manager",
        action="store_true",
        help="启动Web管理界面（无GUI模式）"
    )

    parser.add_argument(
        "--web-port",
        type=int,
        default=8081,
        help="Web管理界面端口 (默认: 8081)"
    )

    return parser.parse_args()


def validate_dependencies(check_gui: bool = True):
    """验证依赖包

    Args:
        check_gui: 是否检查 GUI 依赖 (PyQt5)
    """
    required_packages = [
        ("paramiko", "paramiko"),
        ("psutil", "psutil"),
        ("cryptography", "cryptography")
    ]

    if check_gui:
        required_packages.append(("PyQt5", "PyQt5"))
    
    missing_packages = []
    
    for package_name, import_name in required_packages:
        try:
            __import__(import_name)
        except ImportError:
            missing_packages.append(package_name)
    
    if missing_packages:
        print("错误: 缺少必要的依赖包:")
        for package in missing_packages:
            print(f"  - {package}")
        print("\\n请运行以下命令安装依赖:")
        print("pip install -r requirements.txt")
        return False
    
    return True


def validate_config(config_path: str) -> bool:
    """验证配置文件"""
    try:
        config_manager = ConfigManager(config_path)
        config = config_manager.load_config()
        
        # 基本验证
        if "tunnels" not in config:
            logger.warning("配置文件中缺少tunnels字段，将创建默认配置")
            return True
        
        tunnels = config.get("tunnels", [])
        for i, tunnel in enumerate(tunnels):
            if not tunnel.get("name"):
                logger.error(f"隧道 #{i+1} 缺少名称")
                return False
            
            if not tunnel.get("ssh_host"):
                logger.error(f"隧道 '{tunnel['name']}' 缺少SSH主机地址")
                return False
        
        return True
        
    except Exception as e:
        logger.error(f"配置文件验证失败: {e}")
        return False


def auto_start_tunnels(config_path: str):
    """自动启动隧道"""
    try:
        from src.ssh_tunnel import TunnelManager, TunnelConfig

        config_manager = ConfigManager(config_path)
        tunnels = config_manager.load_tunnels()

        auto_tunnels = [t for t in tunnels if t.auto_start]

        if not auto_tunnels:
            logger.info("没有配置自动启动的隧道")
            return None

        logger.info(f"发现 {len(auto_tunnels)} 个自动启动隧道")

        manager = TunnelManager()
        success_count = 0

        for tunnel_config in auto_tunnels:
            if manager.add_tunnel(tunnel_config):
                if manager.start_tunnel(tunnel_config.name):
                    success_count += 1
                    logger.info(f"隧道 '{tunnel_config.name}' 自动启动成功")
                else:
                    logger.error(f"隧道 '{tunnel_config.name}' 自动启动失败")

        logger.info(f"自动启动完成: {success_count}/{len(auto_tunnels)} 个隧道成功")
        return manager

    except Exception as e:
        logger.error(f"自动启动隧道失败: {e}")
        return None


def start_web_manager(port: int, config_path: str, tunnel_manager=None):
    """启动Web管理界面"""
    try:
        from src.web_manager import run_web_manager
        from src.ssh_tunnel import TunnelManager

        logger.info(f"启动Web管理界面，端口: {port}")

        # 创建管理器实例
        config_manager = ConfigManager(config_path)

        # 如果已有TunnelManager（来自auto_start），则复用
        if tunnel_manager is None:
            tunnel_manager = TunnelManager()

        # 加载已有配置到TunnelManager
        tunnels = config_manager.load_tunnels()
        for tunnel_config in tunnels:
            tunnel_manager.add_tunnel(tunnel_config)

        # 启动Web服务
        run_web_manager(
            tunnel_manager=tunnel_manager,
            config_manager=config_manager,
            host='0.0.0.0',
            port=port
        )
    except Exception as e:
        logger.error(f"启动Web管理界面失败: {e}")
        raise


def main():
    """主函数"""
    try:
        # 解析命令行参数
        args = parse_arguments()
        
        # 设置环境
        setup_environment()
        
        # 设置日志级别
        log_level = getattr(logging, args.log_level.upper(), logging.INFO)
        if args.debug:
            log_level = logging.DEBUG
        logging.getLogger('sshproxy').setLevel(log_level)
        logger.info(f"日志级别设置为: {logging.getLevelName(log_level)}")
        
        # 验证依赖 (GUI 模式才检查 PyQt5)
        if not validate_dependencies(check_gui=not args.no_gui):
            sys.exit(1)
        
        # 验证配置文件
        if not validate_config(args.config):
            sys.exit(1)
        
        # 显示启动信息
        logger.info("=" * 50)
        logger.info("SSH隧道管理器启动中...")
        logger.info(f"版本: 1.0.0")
        logger.info(f"Python版本: {sys.version}")
        logger.info(f"配置文件: {args.config}")
        logger.info(f"日志级别: {args.log_level}")
        logger.info("=" * 50)
        
        # 自动启动隧道（如果指定）
        tunnel_manager = None
        if args.auto_start:
            tunnel_manager = auto_start_tunnels(args.config)

        # Web管理界面模式
        if args.web_manager:
            start_web_manager(args.web_port, args.config, tunnel_manager)
            # Web管理器在后台线程运行，需要保持主进程活跃
            logger.info("Web管理界面运行中，按 Ctrl+C 停止")
            try:
                while True:
                    time.sleep(1)
            except KeyboardInterrupt:
                logger.info("收到中断信号，停止所有隧道...")
                if tunnel_manager:
                    tunnel_manager.stop_all()
                sys.exit(0)

        # 启动GUI（除非指定--no-gui）
        if not args.no_gui:
            logger.info("启动GUI界面...")
            # 延迟导入 PyQt5 相关模块
            from src.gui_main import main as gui_main
            gui_main()
        else:
            # 无GUI模式，保持运行
            logger.info("SSH隧道管理器运行中（无GUI模式），按 Ctrl+C 停止")
            try:
                while True:
                    time.sleep(1)
            except KeyboardInterrupt:
                logger.info("收到中断信号，停止所有隧道...")
                if tunnel_manager:
                    tunnel_manager.stop_all()
                sys.exit(0)
        
    except KeyboardInterrupt:
        logger.info("收到中断信号，程序退出")
        sys.exit(0)
    except Exception as e:
        logger.error(f"程序启动失败: {e}")
        if args.debug:
            import traceback
            traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()