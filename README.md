# Playwright UI Framework 

[![Playwright UI Tests](https://github.com/cgj-icould/playwright-ui-framework/actions/workflows/playwright-me.yml/badge.svg)](https://github.com/cgj-icould/playwright-ui-framework/actions/workflows/playwright-me.yml)

基于 Playwright 构建的现代化 UI 自动化测试框架，集成了全链路可观测性测试能力。

## 🚀 框架特性 (Features)

- **Playwright 驱动**: 高效、稳定的跨浏览器 UI 自动化测试。
- **POM 设计模式**: 采用 Page Object Model 架构（`pages/`, `components/`），提高代码复用性和可维护性。
- **全链路可观测性**: 集成 OpenTelemetry + Jaeger + Grafana，实现测试执行过程的链路追踪和性能分析。
- **数据驱动**: 内置 `fixtures` 和 `utils`，方便管理测试数据和公共方法。

## 📁 目录结构 (Project Structure)

- `components/`: 页面公共组件封装
- `pages/`: 页面对象 (POM) 封装
- `tests/`: 测试用例目录
- `fixtures/`: 测试夹具和数据配置
- `utils/`: 通用工具函数
- `k8s/`: K8s 部署及测试环境配置
- `otel-collector-config.yaml`: OpenTelemetry 收集器配置

## 🚀 快速开始 (Getting Started)

### 环境准备

确保已安装 Node.js (建议 v16 以上)。

### 安装依赖

```bash
npm install
# 安装 Playwright 浏览器驱动
npx playwright install