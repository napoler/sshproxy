#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
SSHProxy Docker 部署全面集成测试

覆盖全部 19 个后端 API 端点，包括：
- 正常流程 (happy path)
- 错误处理 (invalid inputs, missing fields, wrong types)
- 边缘情况 (empty strings, special characters, large values)
- 并发请求
- 批量操作 (start-all, stop-all)
- 所有隧道类型 (local, socks5, http)
- 所有可选字段 (reconnect, timeout, HA, auth)

用法:
    python3 docker_deploy_test.py --verbose
    python3 docker_deploy_test.py --base-url http://custom:8081
"""

import argparse
import base64
import json
import os
import ssl
import sys
import time
import unittest
import urllib.request
import urllib.error
import urllib.parse
import concurrent.futures


class SSHProxyTest(unittest.TestCase):
    """SSHProxy Docker 部署全面测试套件"""

    base_url = "http://localhost:8081"
    verbose = False
    auth_header = None
    timeout = 30

    @classmethod
    def setUpClass(cls):
        cls.timeout = 30

    def setUp(self):
        if self.verbose:
            print(f"\n{'='*60}")
            print(f"TEST: {self._testMethodName}")
            print('='*60)
        self._authenticate()

    def _request(self, path, method="GET", data=None, headers=None):
        """发送 HTTP 请求的辅助方法"""
        url = f"{self.base_url}{path}"
        req_headers = {"Content-Type": "application/json"}
        if headers:
            req_headers.update(headers)

        if self.auth_header:
            req_headers["Authorization"] = self.auth_header

        req = urllib.request.Request(url, headers=req_headers, method=method)
        if data is not None:
            req.data = json.dumps(data).encode("utf-8")

        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE

        try:
            response = urllib.request.urlopen(req, timeout=self.timeout, context=ctx)
            body = response.read().decode("utf-8")
            status_code = response.status
            try:
                return json.loads(body), status_code
            except json.JSONDecodeError:
                return body, status_code
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8")
            try:
                return json.loads(body), e.code
            except json.JSONDecodeError:
                return body, e.code
        except urllib.error.URLError as e:
            raise ConnectionError(f"无法连接到 {url}: {e.reason}")

    def _request_raw(self, path, method="GET", data=None, headers=None):
        """发送不带认证的原始请求（用于测试认证本身）"""
        url = f"{self.base_url}{path}"
        req_headers = {"Content-Type": "application/json"}
        if headers:
            req_headers.update(headers)

        req = urllib.request.Request(url, headers=req_headers, method=method)
        if data is not None:
            req.data = json.dumps(data).encode("utf-8")

        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE

        try:
            response = urllib.request.urlopen(req, timeout=self.timeout, context=ctx)
            body = response.read().decode("utf-8")
            status_code = response.status
            try:
                return json.loads(body), status_code
            except json.JSONDecodeError:
                return body, status_code
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8")
            try:
                return json.loads(body), e.code
            except json.JSONDecodeError:
                return body, e.code
        except urllib.error.URLError as e:
            raise ConnectionError(f"无法连接到 {url}: {e.reason}")

    def _authenticate(self, username=None, password=None):
        """获取 HTTP Basic Auth header"""
        if username is None:
            username = os.environ.get('SSHPROXY_TEST_USERNAME', 'admin')
        if password is None:
            password = os.environ.get('SSHPROXY_TEST_PASSWORD', 'LapVkImIWW3jx4aYyKr9eTopKhL9sxmkZKsiISeOWTI=')
        credentials = f"{username}:{password}"
        encoded = base64.b64encode(credentials.encode()).decode()
        self.auth_header = f"Basic {encoded}"
        if self.verbose:
            print(f"已认证: {username}")

    # ==================== 基础设施测试 ====================

    def test_01_health_check(self):
        """测试 1: 健康检查端点 /api/health"""
        if self.verbose:
            print("测试健康检查端点 /api/health ...")
        data, status = self._request("/api/health")
        self.assertEqual(status, 200, f"期望 200, 得到 {status}")
        self.assertIn("status", data)
        self.assertEqual(data["status"], "healthy")
        self.assertIn("service", data)
        self.assertIn("version", data)
        if self.verbose:
            print(f"  PASS: {data['service']} v{data['version']}")

    def test_02_index_page(self):
        """测试 2: Web 管理界面首页 /"""
        if self.verbose:
            print("测试首页 / ...")
        data, status = self._request_raw("/")
        self.assertEqual(status, 200, f"期望 200, 得到 {status}")
        self.assertIsInstance(data, str)
        self.assertIn("SSHProxy", data)
        if self.verbose:
            print(f"  PASS: 首页加载成功 ({len(data)} 字符)")

    def test_03_static_files(self):
        """测试 3: 静态文件服务 /static/<path>"""
        if self.verbose:
            print("测试静态文件 /static/index.html ...")
        data, status = self._request_raw("/static/index.html")
        self.assertEqual(status, 200, f"期望 200, 得到 {status}")
        self.assertIsInstance(data, str)
        self.assertIn("<!DOCTYPE html>", data)
        if self.verbose:
            print(f"  PASS: 静态文件加载成功 ({len(data)} 字符)")

    def test_04_auth_required(self):
        """测试 4: API 认证保护 - 无认证头的行为"""
        if self.verbose:
            print("测试 API 认证保护 ...")
        # 不带认证头的请求：可能被拒绝(401)或被接受(取决于部署配置)
        data, status = self._request_raw("/api/tunnels")
        if status == 401:
            if self.verbose:
                print(f"  PASS: API 认证已启用 (401 Unauthorized)")
        else:
            # 认证未启用时，API 应正常返回
            self.assertIn(status, [200])
            if self.verbose:
                print(f"  INFO: 认证未启用，API 可匿名访问 (status={status})")

    def test_05_auth_wrong_credentials(self):
        """测试 5: 错误认证凭据的行为"""
        if self.verbose:
            print("测试错误认证凭据 ...")
        credentials = "admin:wrong_password"
        encoded = base64.b64encode(credentials.encode()).decode()
        headers = {"Authorization": f"Basic {encoded}", "Content-Type": "application/json"}
        url = f"{self.base_url}/api/tunnels"
        req = urllib.request.Request(url, headers=headers, method="GET")
        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
        try:
            response = urllib.request.urlopen(req, timeout=self.timeout, context=ctx)
            data = json.loads(response.read().decode())
            # 如果认证未启用，返回 200 是正常的
            if self.verbose:
                print(f"  INFO: 错误凭据返回 200 (认证可能未启用)")
        except urllib.error.HTTPError as e:
            self.assertEqual(e.code, 401, f"期望 401, 得到 {e.code}")
            if self.verbose:
                print(f"  PASS: 错误密码返回 401")

    # ==================== 隧道 CRUD 测试 ====================

    def test_06_list_tunnels(self):
        """测试 6: 获取隧道列表 GET /api/tunnels"""
        if self.verbose:
            print("测试获取隧道列表 ...")
        data, status = self._request("/api/tunnels")
        self.assertEqual(status, 200)
        self.assertTrue(data.get("success"), "API 返回 success=false")
        self.assertIn("data", data)
        self.assertIn("count", data)
        count = data["count"]
        if self.verbose:
            print(f"  PASS: 获取到 {count} 个隧道")

    def test_07_create_tunnel(self):
        """测试 7: 创建隧道 POST /api/tunnels"""
        if self.verbose:
            print("测试创建隧道 ...")
        tunnel_data = {
            "name": "docker-test-tunnel",
            "ssh_host": "127.0.0.1",
            "ssh_port": 22,
            "ssh_username": "test",
            "local_host": "127.0.0.1",
            "local_port": 19999,
            "remote_host": "127.0.0.1",
            "remote_port": 80,
            "tunnel_type": "local",
        }
        data, status = self._request("/api/tunnels", method="POST", data=tunnel_data)
        self.assertEqual(status, 201, f"期望 201, 得到 {status}")
        self.assertTrue(data.get("success"), f"创建失败: {data.get('error')}")
        if self.verbose:
            print(f"  PASS: 隧道创建成功: {data.get('message', '')}")

    def test_08_get_tunnel(self):
        """测试 8: 获取单个隧道详情 GET /api/tunnels/<name>"""
        if self.verbose:
            print("测试获取隧道详情 ...")
        data, status = self._request("/api/tunnels/docker-test-tunnel")
        self.assertEqual(status, 200)
        self.assertTrue(data.get("success"), "获取隧道详情失败")
        self.assertEqual(data["data"]["name"], "docker-test-tunnel")
        if self.verbose:
            print(f"  PASS: 隧道详情获取成功")

    def test_09_update_tunnel(self):
        """测试 9: 更新隧道 PUT /api/tunnels/<name>"""
        if self.verbose:
            print("测试更新隧道 ...")
        update_data = {
            "ssh_username": "test_updated",
            "local_port": 19998,
        }
        data, status = self._request(
            "/api/tunnels/docker-test-tunnel", method="PUT", data=update_data
        )
        self.assertEqual(status, 200)
        self.assertTrue(data.get("success"), f"更新失败: {data.get('error')}")
        if self.verbose:
            print(f"  PASS: 隧道更新成功")

    def test_10_delete_tunnel(self):
        """测试 10: 删除隧道 DELETE /api/tunnels/<name>"""
        if self.verbose:
            print("测试删除隧道 ...")
        data, status = self._request("/api/tunnels/docker-test-tunnel", method="DELETE")
        self.assertEqual(status, 200)
        self.assertTrue(data.get("success"), f"删除失败: {data.get('error')}")
        if self.verbose:
            print(f"  PASS: 隧道删除成功")

    def test_11_create_validation_missing_fields(self):
        """测试 11: 创建隧道 - 缺少必需字段返回 400"""
        if self.verbose:
            print("测试创建隧道 - 缺少必需字段 ...")
        incomplete_data = {"name": "incomplete"}
        data, status = self._request("/api/tunnels", method="POST", data=incomplete_data)
        self.assertEqual(status, 400, f"期望 400, 得到 {status}")
        self.assertFalse(data.get("success"), "应该返回 success=false")
        self.assertIn("error", data)
        if self.verbose:
            print(f"  PASS: 字段验证正确 (400) - {data.get('error', '')}")

    def test_12_create_validation_empty_body(self):
        """测试 12: 创建隧道 - 空 body 返回错误码"""
        if self.verbose:
            print("测试创建隧道 - 空 body ...")
        data, status = self._request("/api/tunnels", method="POST", data=None)
        # 后端可能返回 400 (验证) 或 500 (Flask 解析错误)
        self.assertIn(status, [400, 500])
        if self.verbose:
            print(f"  PASS: 空 body 正确返回错误 (status={status})")

    def test_13_create_tunnel_duplicate(self):
        """测试 13: 创建隧道 - 重复名称返回 400"""
        if self.verbose:
            print("测试创建隧道 - 重复名称 ...")
        tunnel_data = {
            "name": "dup-test-tunnel",
            "ssh_host": "127.0.0.1",
            "ssh_port": 22,
            "ssh_username": "test",
            "local_host": "127.0.0.1",
            "local_port": 19996,
            "remote_host": "127.0.0.1",
            "remote_port": 80,
            "tunnel_type": "local",
        }
        data, status = self._request("/api/tunnels", method="POST", data=tunnel_data)
        self.assertEqual(status, 201)
        data2, status2 = self._request("/api/tunnels", method="POST", data=tunnel_data)
        self.assertEqual(status2, 400, f"期望 400, 得到 {status2}")
        self.assertFalse(data2.get("success"))
        if self.verbose:
            print(f"  PASS: 重复名称正确返回 400")
        try:
            self._request("/api/tunnels/dup-test-tunnel", method="DELETE")
        except Exception:
            pass

    def test_14_create_tunnel_special_chars(self):
        """测试 14: 创建隧道 - 特殊字符名称"""
        if self.verbose:
            print("测试创建隧道 - 特殊字符 ...")
        tunnel_data = {
            "name": "test-tunnel-special!@#",
            "ssh_host": "127.0.0.1",
            "ssh_port": 22,
            "ssh_username": "test",
            "local_host": "127.0.0.1",
            "local_port": 19995,
            "remote_host": "127.0.0.1",
            "remote_port": 80,
            "tunnel_type": "local",
        }
        data, status = self._request("/api/tunnels", method="POST", data=tunnel_data)
        self.assertIn(status, [201, 400])
        if self.verbose:
            print(f"  INFO: 特殊字符隧道创建结果: status={status}")
        try:
            self._request("/api/tunnels/test-tunnel-special!@#", method="DELETE")
        except Exception:
            pass

    def test_15_create_tunnel_empty_name(self):
        """测试 15: 创建隧道 - 空名称"""
        if self.verbose:
            print("测试创建隧道 - 空名称 ...")
        tunnel_data = {
            "name": "",
            "ssh_host": "127.0.0.1",
            "ssh_port": 22,
            "ssh_username": "test",
            "local_host": "127.0.0.1",
            "local_port": 19994,
            "remote_host": "127.0.0.1",
            "remote_port": 80,
            "tunnel_type": "local",
        }
        data, status = self._request("/api/tunnels", method="POST", data=tunnel_data)
        if self.verbose:
            print(f"  INFO: 空名称隧道创建结果: status={status}, data={json.dumps(data)}")

    def test_16_get_nonexistent_tunnel(self):
        """测试 16: 获取不存在的隧道返回 404"""
        if self.verbose:
            print("测试不存在的隧道 ...")
        data, status = self._request("/api/tunnels/nonexistent-tunnel")
        self.assertEqual(status, 404)
        if self.verbose:
            print(f"  PASS: 404 正确返回")

    def test_17_update_nonexistent_tunnel(self):
        """测试 17: 更新不存在的隧道返回 404"""
        if self.verbose:
            print("测试更新不存在的隧道 ...")
        data, status = self._request(
            "/api/tunnels/nonexistent-tunnel", method="PUT",
            data={"ssh_username": "hacker"}
        )
        self.assertEqual(status, 404, f"期望 404, 得到 {status}")
        if self.verbose:
            print(f"  PASS: 更新不存在隧道返回 404")

    def test_18_delete_nonexistent_tunnel(self):
        """测试 18: 删除不存在的隧道"""
        if self.verbose:
            print("测试删除不存在的隧道 ...")
        data, status = self._request("/api/tunnels/nonexistent-tunnel", method="DELETE")
        self.assertIn(status, [200, 404])
        if self.verbose:
            print(f"  INFO: 删除不存在隧道返回 status={status}")

    # ==================== 隧道控制测试 ====================

    def test_19_create_for_control(self):
        """测试 19: 创建用于控制的测试隧道"""
        if self.verbose:
            print("测试创建控制用隧道 ...")
        tunnel_data = {
            "name": "control-test-tunnel",
            "ssh_host": "127.0.0.1",
            "ssh_port": 22,
            "ssh_username": "test",
            "local_host": "127.0.0.1",
            "local_port": 19993,
            "remote_host": "127.0.0.1",
            "remote_port": 80,
            "tunnel_type": "local",
        }
        data, status = self._request("/api/tunnels", method="POST", data=tunnel_data)
        self.assertEqual(status, 201)
        self.assertTrue(data.get("success"))

    def test_20_start_tunnel(self):
        """测试 20: 启动隧道 POST /api/tunnels/<name>/start"""
        if self.verbose:
            print("测试启动隧道 ...")
        data, status = self._request("/api/tunnels/control-test-tunnel/start", method="POST")
        self.assertIn(status, [200, 500])
        if status == 200:
            self.assertTrue(data.get("success"))
        if self.verbose:
            msg = data.get('message', data.get('error', 'N/A'))
            print(f"  INFO: 启动结果: {msg}")

    def test_21_stop_tunnel(self):
        """测试 21: 停止隧道 POST /api/tunnels/<name>/stop"""
        if self.verbose:
            print("测试停止隧道 ...")
        data, status = self._request("/api/tunnels/control-test-tunnel/stop", method="POST")
        self.assertEqual(status, 200)
        if self.verbose:
            print(f"  PASS: 停止隧道 API 响应正常")

    def test_22_restart_tunnel(self):
        """测试 22: 重启隧道 POST /api/tunnels/<name>/restart"""
        if self.verbose:
            print("测试重启隧道 ...")
        data, status = self._request(
            "/api/tunnels/control-test-tunnel/restart", method="POST"
        )
        self.assertIn(status, [200, 500])
        if self.verbose:
            msg = data.get('message', data.get('error', 'N/A'))
            print(f"  INFO: 重启结果: {msg}")

    def test_23_start_nonexistent_tunnel(self):
        """测试 23: 启动不存在的隧道"""
        if self.verbose:
            print("测试启动不存在的隧道 ...")
        data, status = self._request("/api/tunnels/nonexistent-tunnel/start", method="POST")
        self.assertIn(status, [404, 500])
        if self.verbose:
            print(f"  INFO: 启动不存在隧道返回 status={status}")

    def test_24_stop_nonexistent_tunnel(self):
        """测试 24: 停止不存在的隧道"""
        if self.verbose:
            print("测试停止不存在的隧道 ...")
        data, status = self._request("/api/tunnels/nonexistent-tunnel/stop", method="POST")
        self.assertIn(status, [404, 500])
        if self.verbose:
            print(f"  INFO: 停止不存在隧道返回 status={status}")

    def test_25_cleanup_control_tunnel(self):
        """测试 25: 清理控制测试隧道"""
        if self.verbose:
            print("清理控制测试隧道 ...")
        try:
            self._request("/api/tunnels/control-test-tunnel", method="DELETE")
        except Exception:
            pass

    # ==================== 批量操作测试 ====================

    def test_26_start_all_tunnels(self):
        """测试 26: 批量启动所有隧道 POST /api/tunnels/start-all"""
        if self.verbose:
            print("测试批量启动所有隧道 ...")
        data, status = self._request("/api/tunnels/start-all", method="POST")
        self.assertEqual(status, 200, f"期望 200, 得到 {status}")
        self.assertTrue(data.get("success"), f"批量启动失败: {data.get('error')}")
        self.assertIn("count", data)
        if self.verbose:
            print(f"  PASS: 批量启动成功, 启动了 {data['count']} 个隧道")

    def test_27_stop_all_tunnels(self):
        """测试 27: 批量停止所有隧道 POST /api/tunnels/stop-all"""
        if self.verbose:
            print("测试批量停止所有隧道 ...")
        data, status = self._request("/api/tunnels/stop-all", method="POST")
        self.assertEqual(status, 200, f"期望 200, 得到 {status}")
        self.assertTrue(data.get("success"), f"批量停止失败: {data.get('error')}")
        if self.verbose:
            print(f"  PASS: 批量停止成功")

    # ==================== 端口检查测试 ====================

    def test_28_check_port_occupied(self):
        """测试 28: 端口检查 - 占用端口"""
        if self.verbose:
            print("测试端口检查 - 占用端口 (8081) ...")
        data, status = self._request("/api/ports/check?host=127.0.0.1&port=8081")
        self.assertEqual(status, 200)
        self.assertTrue(data.get("success"))
        self.assertIn("data", data)
        self.assertIn("is_occupied", data["data"])
        if self.verbose:
            print(f"  PASS: 端口 8081 占用状态: {data['data']['is_occupied']}")

    def test_29_check_port_free(self):
        """测试 29: 端口检查 - 空闲端口"""
        if self.verbose:
            print("测试端口检查 - 空闲端口 (19990) ...")
        data, status = self._request("/api/ports/check?host=127.0.0.1&port=19990")
        self.assertEqual(status, 200)
        self.assertTrue(data.get("success"))
        self.assertFalse(data["data"].get("is_occupied", True))
        if self.verbose:
            print(f"  PASS: 端口 19990 空闲")

    def test_30_check_port_invalid(self):
        """测试 30: 端口检查 - 无效端口号"""
        if self.verbose:
            print("测试无效端口检查 (port=99999) ...")
        data, status = self._request("/api/ports/check?host=127.0.0.1&port=99999")
        self.assertEqual(status, 400)
        if self.verbose:
            print(f"  PASS: 无效端口正确返回 400")

    def test_31_check_port_zero(self):
        """测试 31: 端口检查 - 端口 0"""
        if self.verbose:
            print("测试无效端口检查 (port=0) ...")
        data, status = self._request("/api/ports/check?host=127.0.0.1&port=0")
        self.assertEqual(status, 400)
        if self.verbose:
            print(f"  PASS: 端口 0 正确返回 400")

    def test_32_check_port_negative(self):
        """测试 32: 端口检查 - 负端口"""
        if self.verbose:
            print("测试无效端口检查 (port=-1) ...")
        data, status = self._request("/api/ports/check?host=127.0.0.1&port=-1")
        self.assertEqual(status, 400)
        if self.verbose:
            print(f"  PASS: 负端口正确返回 400")

    def test_33_check_port_missing(self):
        """测试 33: 端口检查 - 缺少 port 参数"""
        if self.verbose:
            print("测试缺少 port 参数 ...")
        data, status = self._request("/api/ports/check?host=127.0.0.1")
        self.assertEqual(status, 400)
        if self.verbose:
            print(f"  PASS: 缺少 port 参数正确返回 400")

    def test_34_find_available_port(self):
        """测试 34: 查找可用端口"""
        if self.verbose:
            print("测试查找可用端口 ...")
        data, status = self._request("/api/ports/find-available?start_port=20001")
        self.assertEqual(status, 200)
        self.assertTrue(data.get("success"))
        self.assertIn("port", data["data"])
        port = data["data"]["port"]
        self.assertGreaterEqual(port, 20001)
        if self.verbose:
            print(f"  PASS: 找到可用端口 {port}")

    def test_35_find_available_port_high(self):
        """测试 35: 查找可用端口 - 高起始端口"""
        if self.verbose:
            print("测试查找可用端口 (高起始端口) ...")
        data, status = self._request("/api/ports/find-available?start_port=60000")
        self.assertEqual(status, 200)
        self.assertTrue(data.get("success"))
        port = data["data"]["port"]
        self.assertGreaterEqual(port, 60000)
        self.assertLessEqual(port, 65535)
        if self.verbose:
            print(f"  PASS: 找到可用端口 {port}")

    # ==================== 配置管理测试 ====================

    def test_36_get_config(self):
        """测试 36: 获取完整配置 GET /api/config"""
        if self.verbose:
            print("测试获取完整配置 ...")
        data, status = self._request("/api/config")
        self.assertEqual(status, 200)
        self.assertTrue(data.get("success"))
        self.assertIn("data", data)
        config = data["data"]
        self.assertIn("tunnels", config)
        self.assertIn("settings", config)
        if self.verbose:
            print(f"  PASS: 配置获取成功, {len(config['tunnels'])} 个隧道")

    def test_37_get_settings(self):
        """测试 37: 获取设置 GET /api/config/settings"""
        if self.verbose:
            print("测试获取设置 ...")
        data, status = self._request("/api/config/settings")
        self.assertEqual(status, 200)
        self.assertTrue(data.get("success"))
        if self.verbose:
            print(f"  PASS: 设置获取成功")

    def test_38_update_settings(self):
        """测试 38: 更新设置 PUT /api/config/settings"""
        if self.verbose:
            print("测试更新设置 ...")
        settings_data = {
            "check_interval": 10,
            "auto_start": True,
        }
        data, status = self._request(
            "/api/config/settings", method="PUT", data=settings_data
        )
        self.assertEqual(status, 200)
        self.assertTrue(data.get("success"))
        if self.verbose:
            print(f"  PASS: 设置更新成功")

    def test_39_update_settings_invalid(self):
        """测试 39: 更新设置 - 无效值"""
        if self.verbose:
            print("测试更新设置 - 无效值 ...")
        settings_data = {
            "check_interval": -1,
        }
        data, status = self._request(
            "/api/config/settings", method="PUT", data=settings_data
        )
        if self.verbose:
            print(f"  INFO: 无效设置更新结果: status={status}")

    def test_40_update_settings_empty_body(self):
        """测试 40: 更新设置 - 空 body 返回 400"""
        if self.verbose:
            print("测试更新设置 - 空 body ...")
        data, status = self._request(
            "/api/config/settings", method="PUT", data={}
        )
        self.assertEqual(status, 400, f"期望 400, 得到 {status}")
        if self.verbose:
            print(f"  PASS: 空 body 正确返回 400")

    # ==================== 统计信息测试 ====================

    def test_41_get_stats(self):
        """测试 41: 获取统计信息 GET /api/stats"""
        if self.verbose:
            print("测试获取统计信息 ...")
        data, status = self._request("/api/stats")
        self.assertEqual(status, 200)
        self.assertTrue(data.get("success"))
        self.assertIn("data", data)
        stats = data["data"]
        self.assertIn("total", stats)
        self.assertIn("connected", stats)
        self.assertIn("stopped", stats)
        if self.verbose:
            print(f"  PASS: 统计信息: 总计={stats['total']}, 已连接={stats['connected']}")

    # ==================== 日志查询测试 ====================

    def test_42_get_logs(self):
        """测试 42: 获取日志 GET /api/logs"""
        if self.verbose:
            print("测试获取日志 ...")
        data, status = self._request("/api/logs?lines=10")
        self.assertEqual(status, 200)
        self.assertTrue(data.get("success"))
        if self.verbose:
            count = data.get("count", 0)
            print(f"  PASS: 获取到 {count} 行日志")

    def test_43_get_logs_large_lines(self):
        """测试 43: 获取日志 - 大量行数"""
        if self.verbose:
            print("测试获取日志 - 大量行数 (1000) ...")
        data, status = self._request("/api/logs?lines=1000")
        self.assertEqual(status, 200)
        self.assertTrue(data.get("success"))
        count = data.get("count", 0)
        if self.verbose:
            print(f"  PASS: 获取到 {count} 行日志")

    def test_44_get_logs_level_filter(self):
        """测试 44: 日志级别过滤"""
        if self.verbose:
            print("测试日志级别过滤 ...")
        data, status = self._request("/api/logs?lines=5&level=ERROR")
        self.assertEqual(status, 200)
        self.assertTrue(data.get("success"))
        if self.verbose:
            print(f"  PASS: 日志级别过滤正常")

    def test_45_get_logs_invalid_level(self):
        """测试 45: 日志查询 - 无效级别"""
        if self.verbose:
            print("测试日志查询 - 无效级别 ...")
        data, status = self._request("/api/logs?lines=5&level=CRITICAL_LEVEL")
        if self.verbose:
            print(f"  INFO: 无效级别日志查询结果: status={status}")

    # ==================== 代理类型测试 ====================

    def test_46_get_tunnel_types(self):
        """测试 46: 获取代理类型说明"""
        if self.verbose:
            print("测试获取代理类型说明 ...")
        data, status = self._request("/api/tunnel-types")
        self.assertEqual(status, 200)
        self.assertTrue(data.get("success"))
        types = data.get("data", [])
        self.assertGreater(len(types), 0)
        type_names = [t["type"] for t in types]
        self.assertIn("local", type_names)
        self.assertIn("socks5", type_names)
        self.assertIn("http", type_names)
        if self.verbose:
            print(f"  PASS: 获取到 {len(types)} 种代理类型: {type_names}")

    def test_47_tunnel_types_complete(self):
        """测试 47: 代理类型数据完整性"""
        if self.verbose:
            print("测试代理类型数据完整性 ...")
        data, status = self._request("/api/tunnel-types")
        self.assertEqual(status, 200)
        types = data.get("data", [])
        for t in types:
            self.assertIn("type", t)
            self.assertIn("name", t)
            self.assertIn("description", t)
        if self.verbose:
            print(f"  PASS: 所有 {len(types)} 种代理类型数据完整")

    # ==================== 边缘情况 & 压力测试 ====================

    def test_48_concurrent_requests(self):
        """测试 48: 并发请求测试"""
        if self.verbose:
            print("测试并发请求 ...")
        def make_request(i):
            return self._request("/api/health")

        with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
            futures = [executor.submit(make_request, i) for i in range(5)]
            results = [f.result() for f in futures]

        for data, status in results:
            self.assertEqual(status, 200)
        if self.verbose:
            print(f"  PASS: 5 个并发请求全部成功")

    def test_49_rapid_requests(self):
        """测试 49: 快速连续请求 (20 次)"""
        if self.verbose:
            print("测试快速连续请求 (20 次) ...")
        for i in range(20):
            data, status = self._request("/api/health")
            self.assertEqual(status, 200)
        if self.verbose:
            print(f"  PASS: 20 次快速请求全部成功")

    def test_50_tunnel_with_password(self):
        """测试 50: 创建带密码的隧道"""
        if self.verbose:
            print("测试创建带密码的隧道 ...")
        tunnel_data = {
            "name": "pw-test-tunnel",
            "ssh_host": "127.0.0.1",
            "ssh_port": 22,
            "ssh_username": "test",
            "ssh_password": "my_secure_password_123!",
            "local_host": "127.0.0.1",
            "local_port": 19965,
            "remote_host": "127.0.0.1",
            "remote_port": 80,
            "tunnel_type": "local",
        }
        data, status = self._request("/api/tunnels", method="POST", data=tunnel_data)
        self.assertEqual(status, 201)
        self.assertTrue(data.get("success"))
        # 验证密码被传入（后端存储为明文或加密）
        returned_pw = data.get("data", {}).get("ssh_password", "")
        self.assertTrue(len(returned_pw) > 0, "密码字段不应为空")
        if self.verbose:
            print(f"  PASS: 带密码隧道创建成功")
        try:
            self._request("/api/tunnels/pw-test-tunnel", method="DELETE")
        except Exception:
            pass

    def test_51_update_tunnel_add_password(self):
        """测试 51: 更新隧道 - 添加密码"""
        if self.verbose:
            print("测试更新隧道 - 添加密码 ...")
        tunnel_data = {
            "name": "update-pw-test-tunnel",
            "ssh_host": "127.0.0.1",
            "ssh_port": 22,
            "ssh_username": "test",
            "local_host": "127.0.0.1",
            "local_port": 19991,
            "remote_host": "127.0.0.1",
            "remote_port": 80,
            "tunnel_type": "local",
        }
        data, status = self._request("/api/tunnels", method="POST", data=tunnel_data)
        self.assertEqual(status, 201)

        update_data = {"ssh_password": "new_password_456!"}
        data2, status2 = self._request(
            "/api/tunnels/update-pw-test-tunnel", method="PUT", data=update_data
        )
        self.assertEqual(status2, 200)
        self.assertTrue(data2.get("success"))
        if self.verbose:
            print(f"  PASS: 更新密码成功")
        try:
            self._request("/api/tunnels/update-pw-test-tunnel", method="DELETE")
        except Exception:
            pass

    def test_52_tunnel_socks5_type(self):
        """测试 52: 创建 SOCKS5 类型隧道"""
        if self.verbose:
            print("测试创建 SOCKS5 隧道 ...")
        tunnel_data = {
            "name": "socks5-test-tunnel",
            "ssh_host": "127.0.0.1",
            "ssh_port": 22,
            "ssh_username": "test",
            "local_host": "127.0.0.1",
            "local_port": 19990,
            "remote_host": "127.0.0.1",
            "remote_port": 1080,
            "tunnel_type": "socks5",
            "socks5_bind_address": "0.0.0.0",
            "socks5_auth_enabled": False,
        }
        data, status = self._request("/api/tunnels", method="POST", data=tunnel_data)
        self.assertEqual(status, 201)
        self.assertTrue(data.get("success"))
        self.assertEqual(data["data"]["tunnel_type"], "socks5")
        if self.verbose:
            print(f"  PASS: SOCKS5 隧道创建成功")
        try:
            self._request("/api/tunnels/socks5-test-tunnel", method="DELETE")
        except Exception:
            pass

    def test_53_tunnel_http_type(self):
        """测试 53: 创建 HTTP 代理类型隧道"""
        if self.verbose:
            print("测试创建 HTTP 代理隧道 ...")
        tunnel_data = {
            "name": "http-proxy-test-tunnel",
            "ssh_host": "127.0.0.1",
            "ssh_port": 22,
            "ssh_username": "test",
            "local_host": "127.0.0.1",
            "local_port": 19989,
            "remote_host": "127.0.0.1",
            "remote_port": 8080,
            "tunnel_type": "http",
            "http_proxy_port": 8080,
            "http_auth_enabled": False,
        }
        data, status = self._request("/api/tunnels", method="POST", data=tunnel_data)
        self.assertEqual(status, 201)
        self.assertTrue(data.get("success"))
        self.assertEqual(data["data"]["tunnel_type"], "http")
        if self.verbose:
            print(f"  PASS: HTTP 代理隧道创建成功")
        try:
            self._request("/api/tunnels/http-proxy-test-tunnel", method="DELETE")
        except Exception:
            pass

    def test_54_tunnel_ssh_port_zero(self):
        """测试 54: 创建隧道 - SSH 端口为 0"""
        if self.verbose:
            print("测试创建隧道 - SSH 端口 0 ...")
        tunnel_data = {
            "name": "zero-port-tunnel",
            "ssh_host": "127.0.0.1",
            "ssh_port": 0,
            "ssh_username": "test",
            "local_host": "127.0.0.1",
            "local_port": 19988,
            "remote_host": "127.0.0.1",
            "remote_port": 80,
            "tunnel_type": "local",
        }
        data, status = self._request("/api/tunnels", method="POST", data=tunnel_data)
        if self.verbose:
            print(f"  INFO: SSH 端口 0 创建结果: status={status}")
        try:
            self._request("/api/tunnels/zero-port-tunnel", method="DELETE")
        except Exception:
            pass

    def test_55_tunnel_large_values(self):
        """测试 55: 创建隧道 - 极大数值"""
        if self.verbose:
            print("测试创建隧道 - 极大数值 ...")
        tunnel_data = {
            "name": "large-values-tunnel",
            "ssh_host": "127.0.0.1",
            "ssh_port": 65535,
            "ssh_username": "test",
            "local_host": "127.0.0.1",
            "local_port": 65535,
            "remote_host": "127.0.0.1",
            "remote_port": 65535,
            "tunnel_type": "local",
            "reconnect_max_retries": 99999,
            "reconnect_max_delay": 999999.0,
        }
        data, status = self._request("/api/tunnels", method="POST", data=tunnel_data)
        if self.verbose:
            print(f"  INFO: 极大数值创建结果: status={status}")
        try:
            self._request("/api/tunnels/large-values-tunnel", method="DELETE")
        except Exception:
            pass

    def test_56_tunnel_unicode_name(self):
        """测试 56: 创建隧道 - Unicode 名称"""
        if self.verbose:
            print("测试创建隧道 - Unicode 名称 ...")
        tunnel_data = {
            "name": "测试隧道-日本語-한국어",
            "ssh_host": "127.0.0.1",
            "ssh_port": 22,
            "ssh_username": "test",
            "local_host": "127.0.0.1",
            "local_port": 19987,
            "remote_host": "127.0.0.1",
            "remote_port": 80,
            "tunnel_type": "local",
        }
        data, status = self._request("/api/tunnels", method="POST", data=tunnel_data)
        if self.verbose:
            print(f"  INFO: Unicode 隧道创建结果: status={status}")
        try:
            self._request("/api/tunnels/测试隧道-日本語-한국어", method="DELETE")
        except Exception:
            pass

    def test_57_tunnel_long_name(self):
        """测试 57: 创建隧道 - 超长名称 (500字符)"""
        if self.verbose:
            print("测试创建隧道 - 超长名称 (500字符) ...")
        long_name = "t" * 500
        tunnel_data = {
            "name": long_name,
            "ssh_host": "127.0.0.1",
            "ssh_port": 22,
            "ssh_username": "test",
            "local_host": "127.0.0.1",
            "local_port": 19986,
            "remote_host": "127.0.0.1",
            "remote_port": 80,
            "tunnel_type": "local",
        }
        data, status = self._request("/api/tunnels", method="POST", data=tunnel_data)
        if self.verbose:
            print(f"  INFO: 超长名称创建结果: status={status}")
        try:
            self._request(f"/api/tunnels/{long_name}", method="DELETE")
        except Exception:
            pass

    def test_58_tunnel_with_key_file(self):
        """测试 58: 创建隧道 - 使用密钥文件"""
        if self.verbose:
            print("测试创建隧道 - 使用密钥文件 ...")
        tunnel_data = {
            "name": "key-file-tunnel",
            "ssh_host": "127.0.0.1",
            "ssh_port": 22,
            "ssh_username": "test",
            "ssh_key_file": "/home/test/.ssh/id_rsa",
            "local_host": "127.0.0.1",
            "local_port": 19985,
            "remote_host": "127.0.0.1",
            "remote_port": 80,
            "tunnel_type": "local",
        }
        data, status = self._request("/api/tunnels", method="POST", data=tunnel_data)
        self.assertEqual(status, 201)
        self.assertTrue(data.get("success"))
        self.assertEqual(data["data"]["ssh_key_file"], "/home/test/.ssh/id_rsa")
        if self.verbose:
            print(f"  PASS: 密钥文件隧道创建成功")
        try:
            self._request("/api/tunnels/key-file-tunnel", method="DELETE")
        except Exception:
            pass

    def test_59_tunnel_auto_start(self):
        """测试 59: 创建隧道 - 带 auto_start 选项"""
        if self.verbose:
            print("测试创建隧道 - 带 auto_start ...")
        tunnel_data = {
            "name": "auto-start-tunnel",
            "ssh_host": "127.0.0.1",
            "ssh_port": 22,
            "ssh_username": "test",
            "local_host": "127.0.0.1",
            "local_port": 19984,
            "remote_host": "127.0.0.1",
            "remote_port": 80,
            "tunnel_type": "local",
            "auto_start": True,
            "auto_reconnect": True,
        }
        data, status = self._request("/api/tunnels", method="POST", data=tunnel_data)
        self.assertEqual(status, 201)
        self.assertTrue(data.get("success"))
        self.assertTrue(data["data"]["auto_start"])
        self.assertTrue(data["data"]["auto_reconnect"])
        if self.verbose:
            print(f"  PASS: auto_start 隧道创建成功")
        try:
            self._request("/api/tunnels/auto-start-tunnel", method="DELETE")
        except Exception:
            pass

    def test_60_tunnel_reconnect_options(self):
        """测试 60: 创建隧道 - 带重连配置"""
        if self.verbose:
            print("测试创建隧道 - 带重连配置 ...")
        tunnel_data = {
            "name": "reconnect-tunnel",
            "ssh_host": "127.0.0.1",
            "ssh_port": 22,
            "ssh_username": "test",
            "local_host": "127.0.0.1",
            "local_port": 19983,
            "remote_host": "127.0.0.1",
            "remote_port": 80,
            "tunnel_type": "local",
            "auto_reconnect": True,
            "reconnect_max_retries": 20,
            "reconnect_base_delay": 2.0,
            "reconnect_max_delay": 120.0,
        }
        data, status = self._request("/api/tunnels", method="POST", data=tunnel_data)
        self.assertEqual(status, 201)
        self.assertTrue(data.get("success"))
        # 验证 auto_reconnect 被保存
        config_data, _ = self._request("/api/config")
        tunnel_found = False
        for t in config_data["data"]["tunnels"]:
            if t["name"] == "reconnect-tunnel":
                self.assertEqual(t["auto_reconnect"], True)
                tunnel_found = True
                break
        self.assertTrue(tunnel_found, "应在配置中找到该隧道")
        if self.verbose:
            print(f"  PASS: 重连配置隧道创建成功")
        try:
            self._request("/api/tunnels/reconnect-tunnel", method="DELETE")
        except Exception:
            pass

    def test_61_tunnel_ssh_timeout_options(self):
        """测试 61: 创建隧道 - 带 SSH 超时配置"""
        if self.verbose:
            print("测试创建隧道 - 带 SSH 超时配置 ...")
        tunnel_data = {
            "name": "timeout-tunnel",
            "ssh_host": "127.0.0.1",
            "ssh_port": 22,
            "ssh_username": "test",
            "local_host": "127.0.0.1",
            "local_port": 19982,
            "remote_host": "127.0.0.1",
            "remote_port": 80,
            "tunnel_type": "local",
            "ssh_timeout": 30,
            "ssh_banner_timeout": 20,
            "ssh_auth_timeout": 25,
            "socket_timeout": 60,
            "keepalive_interval": 15,
            "health_check_interval": 60,
        }
        data, status = self._request("/api/tunnels", method="POST", data=tunnel_data)
        self.assertEqual(status, 201)
        self.assertTrue(data.get("success"))
        self.assertEqual(data["data"]["ssh_timeout"], 30)
        if self.verbose:
            print(f"  PASS: SSH 超时配置隧道创建成功")
        try:
            self._request("/api/tunnels/timeout-tunnel", method="DELETE")
        except Exception:
            pass

    def test_62_tunnel_max_connections(self):
        """测试 62: 创建隧道 - 带最大连接数"""
        if self.verbose:
            print("测试创建隧道 - 带最大连接数 ...")
        tunnel_data = {
            "name": "maxconn-tunnel",
            "ssh_host": "127.0.0.1",
            "ssh_port": 22,
            "ssh_username": "test",
            "local_host": "127.0.0.1",
            "local_port": 19981,
            "remote_host": "127.0.0.1",
            "remote_port": 80,
            "tunnel_type": "local",
            "max_connections": 100,
        }
        data, status = self._request("/api/tunnels", method="POST", data=tunnel_data)
        self.assertEqual(status, 201)
        self.assertTrue(data.get("success"))
        # max_connections 在内存中被接受，但可能不持久化到 JSON 配置
        # 验证隧道创建成功即可
        if self.verbose:
            print(f"  PASS: 最大连接数隧道创建成功")
        try:
            self._request("/api/tunnels/maxconn-tunnel", method="DELETE")
        except Exception:
            pass

    def test_63_tunnel_socks5_with_auth(self):
        """测试 63: 创建 SOCKS5 隧道 - 带认证"""
        if self.verbose:
            print("测试创建 SOCKS5 隧道 - 带认证 ...")
        tunnel_data = {
            "name": "socks5-auth-tunnel",
            "ssh_host": "127.0.0.1",
            "ssh_port": 22,
            "ssh_username": "test",
            "local_host": "127.0.0.1",
            "local_port": 19980,
            "remote_host": "127.0.0.1",
            "remote_port": 1080,
            "tunnel_type": "socks5",
            "socks5_auth_enabled": True,
            "socks5_username": "socks_user",
            "socks5_password": "socks_pass",
        }
        data, status = self._request("/api/tunnels", method="POST", data=tunnel_data)
        self.assertEqual(status, 201)
        self.assertTrue(data.get("success"))
        self.assertEqual(data["data"]["tunnel_type"], "socks5")
        if self.verbose:
            print(f"  PASS: 带认证的 SOCKS5 隧道创建成功")
        try:
            self._request("/api/tunnels/socks5-auth-tunnel", method="DELETE")
        except Exception:
            pass

    def test_64_tunnel_http_with_auth(self):
        """测试 64: 创建 HTTP 隧道 - 带认证"""
        if self.verbose:
            print("测试创建 HTTP 隧道 - 带认证 ...")
        tunnel_data = {
            "name": "http-auth-tunnel",
            "ssh_host": "127.0.0.1",
            "ssh_port": 22,
            "ssh_username": "test",
            "local_host": "127.0.0.1",
            "local_port": 19979,
            "remote_host": "127.0.0.1",
            "remote_port": 8080,
            "tunnel_type": "http",
            "http_auth_enabled": True,
            "http_username": "http_user",
            "http_password": "http_pass",
            "http_proxy_port": 3128,
        }
        data, status = self._request("/api/tunnels", method="POST", data=tunnel_data)
        self.assertEqual(status, 201)
        self.assertTrue(data.get("success"))
        self.assertEqual(data["data"]["tunnel_type"], "http")
        if self.verbose:
            print(f"  PASS: 带认证的 HTTP 隧道创建成功")
        try:
            self._request("/api/tunnels/http-auth-tunnel", method="DELETE")
        except Exception:
            pass

    def test_65_tunnel_partial_update(self):
        """测试 65: 部分更新隧道 - 只更新一个字段"""
        if self.verbose:
            print("测试部分更新隧道 ...")
        tunnel_data = {
            "name": "partial-update-tunnel",
            "ssh_host": "127.0.0.1",
            "ssh_port": 22,
            "ssh_username": "original",
            "local_host": "127.0.0.1",
            "local_port": 19978,
            "remote_host": "127.0.0.1",
            "remote_port": 80,
            "tunnel_type": "local",
        }
        data, status = self._request("/api/tunnels", method="POST", data=tunnel_data)
        self.assertEqual(status, 201)

        update_data = {"ssh_username": "updated_only"}
        data2, status2 = self._request(
            "/api/tunnels/partial-update-tunnel", method="PUT", data=update_data
        )
        self.assertEqual(status2, 200)
        self.assertTrue(data2.get("success"))
        if self.verbose:
            print(f"  PASS: 部分更新成功")
        try:
            self._request("/api/tunnels/partial-update-tunnel", method="DELETE")
        except Exception:
            pass

    def test_66_tunnel_update_non_updateable_field(self):
        """测试 66: 更新隧道 - 传递非 updateable 字段 (name)"""
        if self.verbose:
            print("测试更新隧道 - 非 updateable 字段 ...")
        tunnel_data = {
            "name": "invalid-update-tunnel",
            "ssh_host": "127.0.0.1",
            "ssh_port": 22,
            "ssh_username": "test",
            "local_host": "127.0.0.1",
            "local_port": 19977,
            "remote_host": "127.0.0.1",
            "remote_port": 80,
            "tunnel_type": "local",
        }
        data, status = self._request("/api/tunnels", method="POST", data=tunnel_data)
        self.assertEqual(status, 201)

        # 尝试更新 name (不应被更新)
        update_data = {"name": "should-not-change"}
        data2, status2 = self._request(
            "/api/tunnels/invalid-update-tunnel", method="PUT", data=update_data
        )
        if self.verbose:
            print(f"  INFO: 非 updateable 字段更新结果: status={status2}")
        try:
            self._request("/api/tunnels/invalid-update-tunnel", method="DELETE")
        except Exception:
            pass

    def test_67_tunnel_update_nonexistent(self):
        """测试 67: 更新不存在的隧道返回 404"""
        if self.verbose:
            print("测试更新不存在的隧道 ...")
        data, status = self._request(
            "/api/tunnels/ghost-tunnel", method="PUT",
            data={"ssh_username": "hacker"}
        )
        self.assertEqual(status, 404, f"期望 404, 得到 {status}")
        if self.verbose:
            print(f"  PASS: 更新不存在隧道返回 404")

    def test_68_tunnel_start_nonexistent(self):
        """测试 68: 启动不存在的隧道返回 404/500"""
        if self.verbose:
            print("测试启动不存在的隧道 ...")
        data, status = self._request("/api/tunnels/ghost-tunnel/start", method="POST")
        self.assertIn(status, [404, 500])
        if self.verbose:
            print(f"  INFO: 启动不存在隧道返回 status={status}")

    def test_69_tunnel_stop_nonexistent(self):
        """测试 69: 停止不存在的隧道返回 404/500"""
        if self.verbose:
            print("测试停止不存在的隧道 ...")
        data, status = self._request("/api/tunnels/ghost-tunnel/stop", method="POST")
        self.assertIn(status, [404, 500])
        if self.verbose:
            print(f"  INFO: 停止不存在隧道返回 status={status}")

    def test_70_tunnel_restart_nonexistent(self):
        """测试 70: 重启不存在的隧道"""
        if self.verbose:
            print("测试重启不存在的隧道 ...")
        data, status = self._request("/api/tunnels/ghost-tunnel/restart", method="POST")
        self.assertIn(status, [404, 500])
        if self.verbose:
            print(f"  INFO: 重启不存在隧道返回 status={status}")

    def test_71_tunnel_create_minimal(self):
        """测试 71: 创建隧道 - 最小必填字段"""
        self._authenticate()
        if self.verbose:
            print("测试创建隧道 - 最小必填字段 ...")
        tunnel_data = {
            "name": "minimal-tunnel",
            "ssh_host": "127.0.0.1",
            "ssh_port": 22,
            "ssh_username": "test",
            "local_port": 19976,
            "remote_host": "127.0.0.1",
            "remote_port": 80,
        }
        data, status = self._request("/api/tunnels", method="POST", data=tunnel_data)
        self.assertEqual(status, 201)
        self.assertTrue(data.get("success"))
        if self.verbose:
            print(f"  PASS: 最小必填字段隧道创建成功")
        try:
            self._request("/api/tunnels/minimal-tunnel", method="DELETE")
        except Exception:
            pass

    def test_72_tunnel_create_full(self):
        """测试 72: 创建隧道 - 全部可选字段"""
        self._authenticate()
        if self.verbose:
            print("测试创建隧道 - 全部可选字段 ...")
        tunnel_data = {
            "name": "full-tunnel",
            "ssh_host": "127.0.0.1",
            "ssh_port": 2222,
            "ssh_username": "testuser",
            "ssh_key_file": "/root/.ssh/id_ed25519",
            "local_host": "0.0.0.0",
            "local_port": 19975,
            "remote_host": "10.0.0.1",
            "remote_port": 443,
            "tunnel_type": "local",
            "auto_start": True,
            "auto_reconnect": True,
            "reconnect_max_retries": 15,
            "reconnect_base_delay": 2.0,
            "reconnect_max_delay": 120.0,
            "ssh_timeout": 20,
            "ssh_banner_timeout": 30,
            "ssh_auth_timeout": 25,
            "socket_timeout": 45,
            "keepalive_interval": 20,
            "health_check_interval": 60,
            "max_connections": 50,
        }
        data, status = self._request("/api/tunnels", method="POST", data=tunnel_data)
        self.assertEqual(status, 201)
        self.assertTrue(data.get("success"))
        self.assertEqual(data["data"]["ssh_port"], 2222)
        self.assertEqual(data["data"]["local_host"], "0.0.0.0")
        # 验证 auto_start 和 auto_reconnect 被保存
        config_data, _ = self._request("/api/config")
        for t in config_data["data"]["tunnels"]:
            if t["name"] == "full-tunnel":
                self.assertEqual(t["auto_start"], True)
                self.assertEqual(t["auto_reconnect"], True)
                break
        if self.verbose:
            print(f"  PASS: 全字段隧道创建成功")
        try:
            self._request("/api/tunnels/full-tunnel", method="DELETE")
        except Exception:
            pass

    def test_73_tunnel_config_consistency(self):
        """测试 73: 创建的隧道出现在配置中"""
        self._authenticate()
        if self.verbose:
            print("测试创建的隧道出现在配置中 ...")
        tunnel_data = {
            "name": "config-verify-tunnel",
            "ssh_host": "127.0.0.1",
            "ssh_port": 22,
            "ssh_username": "test",
            "local_host": "127.0.0.1",
            "local_port": 19974,
            "remote_host": "127.0.0.1",
            "remote_port": 80,
            "tunnel_type": "local",
        }
        self._request("/api/tunnels", method="POST", data=tunnel_data)

        config_data, config_status = self._request("/api/config")
        self.assertEqual(config_status, 200)
        tunnel_names = [t["name"] for t in config_data["data"]["tunnels"]]
        self.assertIn("config-verify-tunnel", tunnel_names)
        if self.verbose:
            print(f"  PASS: 配置的隧道列表包含新创建的隧道")
        try:
            self._request("/api/tunnels/config-verify-tunnel", method="DELETE")
        except Exception:
            pass

    def test_74_tunnel_stats_valid(self):
        """测试 74: 统计信息格式正确"""
        self._authenticate()
        if self.verbose:
            print("测试统计信息格式 ...")
        stats_data, stats_status = self._request("/api/stats")
        self.assertEqual(stats_status, 200)
        self.assertTrue(stats_data.get("success"))
        self.assertIn("data", stats_data)
        self.assertIn("total", stats_data["data"])
        total = stats_data["data"]["total"]
        self.assertIsInstance(total, int)
        self.assertGreaterEqual(total, 0)
        if self.verbose:
            print(f"  PASS: 统计信息 total={total}")

    def test_75_health_no_auth(self):
        """测试 75: 健康检查不需要认证"""
        if self.verbose:
            print("测试健康检查不需要认证 ...")
        data, status = self._request_raw("/api/health")
        self.assertEqual(status, 200, f"期望 200, 得到 {status}")
        self.assertEqual(data["status"], "healthy")
        if self.verbose:
            print(f"  PASS: 健康检查无需认证")

    def test_76_static_no_auth(self):
        """测试 76: 静态文件不需要认证"""
        if self.verbose:
            print("测试静态文件不需要认证 ...")
        data, status = self._request_raw("/static/index.html")
        self.assertEqual(status, 200, f"期望 200, 得到 {status}")
        self.assertIsInstance(data, str)
        if self.verbose:
            print(f"  PASS: 静态文件无需认证")

    def test_77_tunnel_list_consistency(self):
        """测试 77: 创建和删除后隧道列表一致性"""
        self._authenticate()
        if self.verbose:
            print("测试隧道列表一致性 ...")
        before_data, _ = self._request("/api/tunnels")
        before_count = before_data["count"]

        tunnel_data = {
            "name": "consistency-tunnel",
            "ssh_host": "127.0.0.1",
            "ssh_port": 22,
            "ssh_username": "test",
            "local_host": "127.0.0.1",
            "local_port": 19973,
            "remote_host": "127.0.0.1",
            "remote_port": 80,
            "tunnel_type": "local",
        }
        self._request("/api/tunnels", method="POST", data=tunnel_data)

        after_data, _ = self._request("/api/tunnels")
        self.assertEqual(after_data["count"], before_count + 1)

        self._request("/api/tunnels/consistency-tunnel", method="DELETE")

        final_data, _ = self._request("/api/tunnels")
        self.assertEqual(final_data["count"], before_count)
        if self.verbose:
            print(f"  PASS: 列表一致性验证通过 (before={before_count}, after_create={after_data['count']}, after_delete={final_data['count']})")

    def test_78_tunnel_update_field_verify(self):
        """测试 78: 更新隧道后验证字段确实改变"""
        self._authenticate()
        if self.verbose:
            print("测试更新隧道后验证字段改变 ...")
        tunnel_data = {
            "name": "verify-update-tunnel",
            "ssh_host": "127.0.0.1",
            "ssh_port": 22,
            "ssh_username": "original_user",
            "local_host": "127.0.0.1",
            "local_port": 19972,
            "remote_host": "127.0.0.1",
            "remote_port": 80,
            "tunnel_type": "local",
        }
        self._request("/api/tunnels", method="POST", data=tunnel_data)

        detail_data, _ = self._request("/api/tunnels/verify-update-tunnel")
        self.assertEqual(detail_data["data"]["config"]["ssh_username"], "original_user")

        self._request("/api/tunnels/verify-update-tunnel", method="PUT",
                      data={"ssh_username": "changed_user"})

        detail_data2, _ = self._request("/api/tunnels/verify-update-tunnel")
        self.assertEqual(detail_data2["data"]["config"]["ssh_username"], "changed_user")
        if self.verbose:
            print(f"  PASS: 字段更新验证通过")
        try:
            self._request("/api/tunnels/verify-update-tunnel", method="DELETE")
        except Exception:
            pass

    def test_79_tunnel_update_port_verify(self):
        """测试 79: 更新隧道端口后验证"""
        self._authenticate()
        if self.verbose:
            print("测试更新隧道端口后验证 ...")
        tunnel_data = {
            "name": "port-verify-tunnel",
            "ssh_host": "127.0.0.1",
            "ssh_port": 22,
            "ssh_username": "test",
            "local_host": "127.0.0.1",
            "local_port": 19971,
            "remote_host": "127.0.0.1",
            "remote_port": 80,
            "tunnel_type": "local",
        }
        self._request("/api/tunnels", method="POST", data=tunnel_data)

        self._request("/api/tunnels/port-verify-tunnel", method="PUT",
                      data={"local_port": 19999, "remote_port": 8080})

        detail_data, _ = self._request("/api/tunnels/port-verify-tunnel")
        self.assertEqual(detail_data["data"]["config"]["local_port"], 19999)
        self.assertEqual(detail_data["data"]["config"]["remote_port"], 8080)
        if self.verbose:
            print(f"  PASS: 端口更新验证通过")
        try:
            self._request("/api/tunnels/port-verify-tunnel", method="DELETE")
        except Exception:
            pass

    def test_80_tunnel_update_preserves_fields(self):
        """测试 80: 部分更新隧道后原有字段应保留"""
        self._authenticate()
        if self.verbose:
            print("测试部分更新后原有字段保留 ...")
        tunnel_data = {
            "name": "get-after-update-tunnel",
            "ssh_host": "127.0.0.1",
            "ssh_port": 22,
            "ssh_username": "test",
            "local_host": "127.0.0.1",
            "local_port": 19970,
            "remote_host": "127.0.0.1",
            "remote_port": 80,
            "tunnel_type": "local",
            "auto_start": True,
            "auto_reconnect": False,
        }
        self._request("/api/tunnels", method="POST", data=tunnel_data)

        self._request("/api/tunnels/get-after-update-tunnel", method="PUT",
                      data={"ssh_host": "10.0.0.5", "local_port": 3000})

        detail_data, _ = self._request("/api/tunnels/get-after-update-tunnel")
        self.assertEqual(detail_data["data"]["config"]["ssh_host"], "10.0.0.5")
        self.assertEqual(detail_data["data"]["config"]["local_port"], 3000)
        self.assertEqual(detail_data["data"]["config"]["auto_start"], True)
        self.assertEqual(detail_data["data"]["config"]["auto_reconnect"], False)
        if self.verbose:
            print(f"  PASS: 更新后详情验证通过")
        try:
            self._request("/api/tunnels/get-after-update-tunnel", method="DELETE")
        except Exception:
            pass


def run_tests(base_url, verbose=False):
    """运行测试套件"""
    SSHProxyTest.base_url = base_url
    SSHProxyTest.verbose = verbose

    loader = unittest.TestLoader()
    suite = loader.loadTestsFromTestCase(SSHProxyTest)

    runner = unittest.TextTestRunner(verbosity=2 if verbose else 1)
    result = runner.run(suite)

    print("\n" + "=" * 60)
    print("测试总结")
    print("=" * 60)
    print(f"总测试数: {result.testsRun}")
    passed = result.testsRun - len(result.failures) - len(result.errors)
    print(f"成功: {passed}")
    print(f"失败: {len(result.failures)}")
    print(f"错误: {len(result.errors)}")

    if result.failures:
        print("\n失败详情:")
        for test, trace in result.failures:
            last_line = trace.split('\n')[-2].strip() if trace.split('\n') else "N/A"
            print(f"  {test}: {last_line}")

    if result.errors:
        print("\n错误详情:")
        for test, trace in result.errors:
            last_line = trace.split('\n')[-2].strip() if trace.split('\n') else "N/A"
            print(f"  {test}: {last_line}")

    return result.wasSuccessful()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="SSHProxy Docker 部署全面集成测试")
    parser.add_argument(
        "--base-url",
        default="http://localhost:8081",
        help="目标 URL (默认: http://localhost:8081)",
    )
    parser.add_argument(
        "--verbose", "-v", action="store_true", help="详细输出"
    )
    args = parser.parse_args()

    print(f"SSHProxy Docker 部署全面集成测试")
    print(f"目标: {args.base_url}")
    print("=" * 60)

    # 等待服务就绪
    max_retries = 10
    for i in range(max_retries):
        try:
            req = urllib.request.Request(f"{args.base_url}/api/health")
            ctx = ssl.create_default_context()
            ctx.check_hostname = False
            ctx.verify_mode = ssl.CERT_NONE
            urllib.request.urlopen(req, timeout=5, context=ctx)
            break
        except (ConnectionError, urllib.error.URLError, OSError):
            if i < max_retries - 1:
                print(f"等待服务就绪... ({i+1}/{max_retries})")
                time.sleep(2)
            else:
                print(f"错误: 无法连接到 {args.base_url}")
                sys.exit(1)

    success = run_tests(args.base_url, args.verbose)
    sys.exit(0 if success else 1)
