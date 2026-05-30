# PBC 密码学分析 Agent 系统设计文档

> **版本**: v1.0.0  
> **日期**: 2026-05-27  
> **技术栈**: React + FastAPI + JPBC (Java) + Claude API + MCP  
> **架构模式**: 前后端分离 + 独立 MCP Server

---

## 1. 系统概述

面向密码学研究人员的智能分析 Agent，支持：
- 用户输入密码学方案各阶段 LaTeX 公式或上传公式图片
- Claude 大模型解析公式，通过 MCP 工具调用 JPBC 原语执行密码学操作
- 精确测量每个操作的计算时间开销
- 会话历史保存，支持切换和回顾

## 2. 架构总览

```
┌─────────────────────────────────────────────────────────────┐
│                    用户浏览器 (React)                         │
│  ┌──────────────┐  ┌─────────────────┐  ┌───────────────┐  │
│  │ 会话侧边栏    │  │ 公式输入面板     │  │ 结果展示面板   │  │
│  └──────┬───────┘  └────────┬────────┘  └───────┬───────┘  │
└─────────┼───────────────────┼───────────────────┼───────────┘
          │       HTTP REST / WebSocket           │
┌─────────▼───────────────────▼───────────────────▼───────────┐
│                    FastAPI 后端                              │
│  ┌─────────────┐  ┌────────────────────────────────────┐   │
│  │ 会话管理     │  │ Claude Agent (MCP 工具调用)          │   │
│  │ Session CRUD │  │ 解析公式 → 调用 JPBC 原语 → 返回结果  │   │
│  └──────┬──────┘  └──────────────┬─────────────────────┘   │
│         │                        │ MCP 协议 (stdio)         │
│  ┌──────▼──────┐  ┌─────────────▼──────────────────────┐   │
│  │ SQLite      │  │ JPBC MCP Server (Java)              │   │
│  │ 会话存储     │  │ 细粒度 PBC 原语操作工具               │   │
│  └─────────────┘  └────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────┘
```

## 3. 目录结构

```
pbc-crypto-agent/
├── backend/
│   ├── main.py                     # FastAPI 入口
│   ├── config.py                   # 配置项
│   ├── requirements.txt
│   ├── routers/
│   │   ├── __init__.py
│   │   ├── sessions.py             # 会话 CRUD
│   │   └── websocket.py            # WebSocket 分析路由
│   ├── services/
│   │   ├── __init__.py
│   │   ├── session_manager.py      # 会话持久化
│   │   ├── agent.py                # Claude + MCP 编排
│   │   └── mcp_client.py           # MCP 连接管理
│   ├── schemas/
│   │   ├── __init__.py
│   │   ├── session.py
│   │   └── analysis.py
│   └── storage/
│       └── sessions.db             # SQLite（自动创建）
│
├── jpbc-mcp-server/
│   ├── pom.xml
│   └── src/main/java/com/pbc/mcp/
│       ├── McpServer.java           # MCP Server 入口
│       ├── tools/
│       │   ├── InitPairingTool.java
│       │   ├── RandomElementTool.java
│       │   ├── PairingComputeTool.java
│       │   ├── GroupOpsTool.java
│       │   ├── HashToGroupTool.java
│       │   ├── ElementUtilsTool.java
│       │   └── TimingTool.java
│       └── core/
│           ├── PairingManager.java  # JPBC 配对管理
│           └── TimingTracker.java   # 计时追踪
│
├── frontend/
│   ├── package.json
│   ├── vite.config.ts
│   ├── index.html
│   ├── tailwind.config.js
│   └── src/
│       ├── main.tsx
│       ├── App.tsx
│       ├── store/
│       │   ├── sessionStore.ts
│       │   └── analysisStore.ts
│       ├── api/
│       │   ├── client.ts
│       │   ├── sessions.ts
│       │   └── analysis.ts
│       ├── components/
│       │   ├── layout/
│       │   │   ├── AppLayout.tsx
│       │   │   └── Sidebar.tsx
│       │   ├── input/
│       │   │   ├── PhaseInputPanel.tsx
│       │   │   ├── LatexEditor.tsx
│       │   │   └── ImageUploader.tsx
│       │   ├── output/
│       │   │   ├── OutputPanel.tsx
│       │   │   ├── ToolCallViewer.tsx
│       │   │   └── TimingResult.tsx
│       │   └── common/
│       │       └── LoadingSpinner.tsx
│       ├── hooks/
│       │   ├── useWebSocket.ts
│       │   └── useSession.ts
│       └── types/
│           ├── session.ts
│           └── analysis.ts
│
├── docker-compose.yml
├── .env.example
└── README.md
```

## 4. JPBC MCP Server 设计

### 4.1 MCP 工具清单

| 工具名 | 参数 | 返回 | 说明 |
|--------|------|------|------|
| `init_pairing` | `curve_type: string` (a/a1/d/e) | `pairing_id: string` | 初始化配对群 |
| `random_zr` | `pairing_id` | `element_ref: string` | 随机 ZR 元素 |
| `random_g1` | `pairing_id` | `element_ref: string` | 随机 G1 元素 |
| `random_g2` | `pairing_id` | `element_ref: string` | 随机 G2 元素 |
| `pairing_compute` | `pairing_id, g1_ref, g2_ref` | `gt_ref: string` | 计算 e(g1, g2) |
| `group_exp` | `pairing_id, base_ref, exp_ref` | `element_ref: string` | 幂运算 |
| `group_mul` | `pairing_id, a_ref, b_ref` | `element_ref: string` | 乘法 |
| `group_div` | `pairing_id, a_ref, b_ref` | `element_ref: string` | 除法 |
| `group_inv` | `pairing_id, element_ref` | `element_ref: string` | 求逆 |
| `hash_to_group` | `pairing_id, data, target_group` | `element_ref: string` | 哈希到群 |
| `element_to_string` | `pairing_id, element_ref` | `string` | 元素序列化 |
| `element_equals` | `pairing_id, a_ref, b_ref` | `boolean` | 相等判断 |
| `get_timing` | `pairing_id` | `timing_data: object` | 获取计时数据 |
| `reset_timing` | `pairing_id` | `void` | 重置计时器 |

### 4.2 技术实现

- 使用 `io.modelcontextprotocol:mcp-java-sdk` 实现 MCP 协议
- 通过 stdio 与 FastAPI 后端通信
- JPBC 库：`it.unisa.dia.gas.jpbc:jpbc-api` + `jpbc-pbc`（native）或 `jpbc-plaf`（pure Java）
- 元素通过 `pairing_id` + `element_ref` 字符串引用，内部维护 HashMap 管理生命周期
- 每次工具调用自动记录纳秒级耗时

### 4.3 曲线支持

| 曲线类型 | JPBC Type | 说明 |
|----------|-----------|------|
| a | Type A | 对称配对，适合测试 |
| a1 | Type A1 | 非对称，大素数阶 |
| d | Type D | 超奇异曲线 |
| e | Type E | MNT 曲线 |

## 5. 后端设计

### 5.1 Agent 编排模块

`agent.py` 负责协调 Claude API 调用与 MCP 工具执行：

1. 接收前端发来的阶段公式
2. 构造 Claude 请求，附带 MCP 工具定义
3. Claude 解析公式后，通过 tool_use 发起 MCP 工具调用
4. 后端执行 MCP 调用，将结果返回 Claude
5. 循环直到 Claude 完成分析
6. 通过 WebSocket 流式推送每个工具调用事件到前端

### 5.2 WebSocket 事件类型

| 事件 | 数据 | 说明 |
|------|------|------|
| `status` | `{step, message}` | 进度状态 |
| `tool_call` | `{tool_name, arguments}` | Claude 调用的 MCP 工具 |
| `tool_result` | `{tool_name, result}` | 工具执行结果 |
| `analysis_complete` | `{summary, timing_data}` | 分析完成 |
| `error` | `{message}` | 错误 |
| `done` | `{session_id}` | 流程结束 |

### 5.3 会话管理

与 tech.md 一致：SQLite + SQLAlchemy 异步，CRUD 操作通过 REST API。

## 6. 前端设计

### 6.1 技术栈

React 18 + TypeScript + Vite 5 + Zustand + Axios + KaTeX + Tailwind CSS + Recharts

### 6.2 关键组件

- **Sidebar**: 会话列表，支持新建/切换/删除
- **PhaseInputPanel**: 4 个阶段（Setup/KeyGen/Encrypt/Decrypt）的 LaTeX 输入 + 图片上传
- **ToolCallViewer**: 实时展示 Claude 的 MCP 工具调用过程（替代原 CodeViewer）
- **TimingResult**: 计时结果数值卡片 + 柱状图

### 6.3 WebSocket 事件处理

前端通过 WebSocket 接收事件流，实时更新 UI：
- `tool_call` → 在 ToolCallViewer 中追加工具调用记录
- `tool_result` → 更新对应工具调用的结果
- `analysis_complete` → 更新 TimingResult 图表

## 7. 部署

### 环境变量

```bash
ANTHROPIC_API_KEY=sk-ant-xxxxx
DB_PATH=./storage/sessions.db
FRONTEND_ORIGIN=http://localhost:5173
JPBC_MCP_SERVER_PATH=../jpbc-mcp-server/target/mcp-server.jar
VITE_API_BASE_URL=http://localhost:8000
VITE_WS_BASE_URL=ws://localhost:8000
```

### Docker Compose

三个服务：backend (Python)、jpbc-mcp-server (Java)、frontend (Node/Nginx)

## 8. 安全

- MCP 工具调用在 Java 进程内执行，无外部代码注入风险
- WebSocket 连接限制来源域名
- 图片上传限制 10MB + 类型白名单
- 会话数据本地 SQLite 存储
