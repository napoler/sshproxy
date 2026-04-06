# Task Plan: SSHProxy 全面升级

## Goal
系统性升级 SSHProxy：实现 SOCKS5/HTTP 代理局域网共享、自动重连机制、多重连接池、Docker 部署，同时优化稳定性和 GUI，实现自动打包全流程（CI/CD）

## Current Phase
Phase 3: Implementation

## 迭代目标
- **迭代次数**: 20 次深度迭代
- **开发时长**: 5 小时马拉松开发
- **交付目标**: 完整功能 + 自动打包流水线 + 完善文档

## Phases

### Phase 1: Requirements & Discovery
- [x] 理解用户需求
- [x] 分析现有代码架构
- [x] 调研 SOCKS5 代理实现方案
- [x] 调研 Docker 部署方案
- [x] 调研自动重连机制
- [x] 调研 GUI 优化方向
- [x] 调研 CI/CD 自动打包流程
- [x] 调研完善文档系统
- [x] 调研 HTTP 代理共享方案（不依赖局域网）
- [x] 调研多重连接性能优化
- **Status:** ✅ Complete

### Phase 2: Planning & Structure
- [x] 制定 SOCKS5 代理技术方案
- [x] 制定 HTTP CONNECT 代理方案
- [x] 制定代理认证方案
- [x] 制定多重连接池方案
- [x] 制定 Docker 部署方案
- [x] 制定自动重连机制方案
- [x] 制定稳定性优化方案
- [x] 制定 GUI 升级方案
- **Status:** ✅ Complete

### Phase 3: Implementation
- [x] 实现 SOCKS5 代理功能
- [x] 实现 HTTP CONNECT 代理功能
- [x] 实现自动重连机制
- [x] 实现 Docker 部署配置
- [x] 优化稳定性 (socket timeout + 异常处理)
- [x] 升级 GUI (添加自动重连设置控件)
- [ ] 实现多重连接池 (ConnectionPool已实现，待集成)
- **Status:** in_progress

### Phase 4: Testing & Verification
- [ ] SOCKS5/HTTP 代理测试
- [ ] 多重连接性能测试
- [ ] 自动重连测试
- [ ] Docker 部署测试
- [ ] 稳定性测试
- [ ] GUI 功能测试
- **Status:** pending

### Phase 5: Delivery
- [ ] 文档更新
- [ ] 代码提交
- [ ] 交付用户
- **Status:** pending

## Key Questions
1. SOCKS5 代理如何与现有 SSH 隧道架构集成？
2. Docker 部署如何处理 SSH 密钥和配置文件挂载？
3. 自动重连的触发条件和重试策略如何设计？
4. GUI 升级需要保持与现有功能的兼容性吗？
5. HTTP CONNECT 代理如何实现（不依赖局域网）？
6. 多重连接的性能瓶颈在哪里，如何优化？
7. 代理认证如何与现有隧道系统集成？

## Decisions Made
| Decision | Rationale |
|----------|-----------|
| SOCKS5 代理模式 | Paramiko 支持 SOCKS5 代理，可复用现有隧道架构 |
| HTTP CONNECT 代理 | 不依赖局域网，通过 SSH 隧道转发 |
| 多重连接池 | 连接池方案，最大 5 个并发连接提升性能 |
| 代理认证 | 支持 SOCKS5 用户名密码和 HTTP Basic Auth |
| Docker 使用 docker-compose | 便于管理多容器配置和卷挂载 |
| 指数退避重连策略 | 避免频繁重连对服务器造成压力 |

## Errors Encountered
| Error | Attempt | Resolution |
|-------|---------|------------|
| | | |

## Notes
- 调研占比要求 ≥30%
- 需要渐进式开发，保持现有功能稳定
- Docker 部署需要考虑 SSH 密钥的挂载和保密
