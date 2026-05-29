# PBC 密码学分析 Agent 系统技术文档

> **版本**: v1.0.0  
> **更新日期**: 2025-07  
> **技术栈**: React + FastAPI + Python (PBC) + Claude API  
> **架构模式**: 前后端分离 (RESTful + WebSocket)

---

## 目录

1. [项目概述](#1-项目概述)
2. [系统架构](#2-系统架构)
3. [目录结构](#3-目录结构)
4. [后端技术设计](#4-后端技术设计)
   - 4.1 [环境依赖](#41-环境依赖)
   - 4.2 [FastAPI 主入口](#42-fastapi-主入口)
   - 4.3 [会话管理模块](#43-会话管理模块)
   - 4.4 [Agent 核心模块](#44-agent-核心模块)
   - 4.5 [代码生成模块](#45-代码生成模块)
   - 4.6 [代码执行模块](#46-代码执行模块)
   - 4.7 [图片解析模块](#47-图片解析模块)
   - 4.8 [数据模型 (Schemas)](#48-数据模型-schemas)
   - 4.9 [API 路由设计](#49-api-路由设计)
5. [前端技术设计](#5-前端技术设计)
   - 5.1 [技术选型](#51-技术选型)
   - 5.2 [组件结构](#52-组件结构)
   - 5.3 [会话侧边栏组件](#53-会话侧边栏组件)
   - 5.4 [公式输入组件](#54-公式输入组件)
   - 5.5 [代码展示组件](#55-代码展示组件)
   - 5.6 [结果展示组件](#56-结果展示组件)
   - 5.7 [状态管理](#57-状态管理)
   - 5.8 [API 服务层](#58-api-服务层)
6. [数据流与时序图](#6-数据流与时序图)
7. [部署配置](#7-部署配置)
8. [安全与限制](#8-安全与限制)
9. [扩展与迭代建议](#9-扩展与迭代建议)

---

## 1. 项目概述

本系统是一个面向密码学研究人员的**智能分析 Agent**，支持：

- 用户输入密码学方案各阶段（Setup、KeyGen、Encryption、Decryption）的 **LaTeX 公式** 或上传**公式图片**
- 后端由 Claude 大模型解析公式，自动生成对应的 **Python + PBC 密码库实现代码**
- 代码在安全沙箱中执行，精确测量**每个阶段的计算时间开销**
- 生成代码和结果实时展示在前端
- 所有用户**会话历史**保存在侧边栏，支持随时切换、回顾

---

## 2. 系统架构

```
┌─────────────────────────────────────────────────────────────────┐
│                        用户浏览器 (React)                        │
│  ┌──────────────┐  ┌──────────────────────┐  ┌───────────────┐ │
│  │  会话侧边栏   │  │   公式/图片输入面板    │  │  代码&结果展示 │ │
│  │  (Session    │  │   (Phase Input Panel) │  │  (Output      │ │
│  │   Sidebar)   │  │                      │  │   Panel)      │ │
│  └──────┬───────┘  └──────────┬───────────┘  └───────┬───────┘ │
│         │                    │                       │          │
└─────────┼────────────────────┼───────────────────────┼──────────┘
          │        HTTP REST / WebSocket                │
          │                    │                       │
┌─────────▼────────────────────▼───────────────────────▼──────────┐
│                      FastAPI 后端服务                             │
│  ┌─────────────┐  ┌────────────────┐  ┌──────────────────────┐  │
│  │  会话管理    │  │   Agent 编排   │  │    代码执行沙箱        │  │
│  │  Session    │  │  (LLM 调用 +   │  │  (subprocess +        │  │
│  │  Manager    │  │   代码生成)     │  │   资源限制)           │  │
│  └──────┬──────┘  └───────┬────────┘  └──────────────────────┘  │
│         │                 │                                       │
│  ┌──────▼──────┐  ┌───────▼────────┐  ┌──────────────────────┐  │
│  │  SQLite /   │  │  Claude API    │  │    PBC Python 库       │  │
│  │  JSON 存储   │  │  (Anthropic)   │  │  (charm-crypto)       │  │
│  └─────────────┘  └────────────────┘  └──────────────────────┘  │
└──────────────────────────────────────────────────────────────────┘
```

**核心通信协议**：

| 场景 | 协议 | 说明 |
|------|------|------|
| 普通请求/会话操作 | HTTP REST | 创建、查询、删除会话 |
| 代码生成与执行 | WebSocket | 流式推送生成进度和执行结果 |
| 图片上传 | HTTP Multipart | Base64 + 文件流上传 |

---

## 3. 目录结构

```
pbc-crypto-agent/
├── backend/                        # 后端服务
│   ├── main.py                     # FastAPI 应用入口
│   ├── requirements.txt            # Python 依赖
│   ├── config.py                   # 配置项（API Key、超时等）
│   ├── routers/
│   │   ├── __init__.py
│   │   ├── sessions.py             # 会话 CRUD 路由
│   │   ├── analysis.py             # 分析任务路由
│   │   └── websocket.py            # WebSocket 路由
│   ├── services/
│   │   ├── __init__.py
│   │   ├── session_manager.py      # 会话持久化管理
│   │   ├── agent.py                # Agent 核心编排逻辑
│   │   ├── code_generator.py       # Claude 代码生成
│   │   ├── code_executor.py        # 沙箱代码执行
│   │   └── image_parser.py         # 图片公式解析
│   ├── schemas/
│   │   ├── __init__.py
│   │   ├── session.py              # 会话数据模型
│   │   └── analysis.py             # 分析请求/响应模型
│   ├── storage/
│   │   └── sessions.db             # SQLite 会话数据库（自动创建）
│   └── sandbox/
│       └── runner_template.py      # 代码执行模板
│
├── frontend/                       # 前端服务
│   ├── package.json
│   ├── vite.config.ts
│   ├── index.html
│   └── src/
│       ├── main.tsx
│       ├── App.tsx                 # 根组件 + 路由
│       ├── store/
│       │   ├── sessionStore.ts     # Zustand 会话状态
│       │   └── analysisStore.ts    # 分析任务状态
│       ├── api/
│       │   ├── client.ts           # Axios 实例配置
│       │   ├── sessions.ts         # 会话 API 封装
│       │   └── analysis.ts         # 分析 API 封装
│       ├── components/
│       │   ├── layout/
│       │   │   ├── AppLayout.tsx   # 整体布局（侧边栏 + 主区域）
│       │   │   └── Sidebar.tsx     # 会话侧边栏
│       │   ├── input/
│       │   │   ├── PhaseInputPanel.tsx  # 阶段输入总面板
│       │   │   ├── LatexEditor.tsx      # LaTeX 公式输入器
│       │   │   └── ImageUploader.tsx    # 图片上传组件
│       │   ├── output/
│       │   │   ├── OutputPanel.tsx      # 输出总面板
│       │   │   ├── CodeViewer.tsx       # 代码展示（高亮）
│       │   │   └── TimingResult.tsx     # 时间开销可视化
│       │   └── common/
│       │       ├── LoadingSpinner.tsx
│       │       └── StatusBadge.tsx
│       ├── hooks/
│       │   ├── useWebSocket.ts     # WebSocket 连接 Hook
│       │   └── useSession.ts       # 会话操作 Hook
│       └── types/
│           ├── session.ts
│           └── analysis.ts
│
├── docker-compose.yml              # 容器编排
├── .env.example                    # 环境变量示例
└── README.md
```

---

## 4. 后端技术设计

### 4.1 环境依赖

```txt
# backend/requirements.txt

fastapi==0.111.0
uvicorn[standard]==0.29.0
websockets==12.0
python-multipart==0.0.9
anthropic==0.28.0
sqlalchemy==2.0.30
aiosqlite==0.20.0
pydantic==2.7.1
pydantic-settings==2.2.1
pillow==10.3.0
charm-crypto==0.50        # PBC 密码库（需系统级依赖 PBC library）
python-dotenv==1.0.1
httpx==0.27.0
```

> **注意**：`charm-crypto` 依赖系统级 PBC 库，需在 Ubuntu/Debian 上预先执行：
> ```bash
> sudo apt-get install -y libpbc-dev libgmp-dev
> pip install charm-crypto
> ```

---

### 4.2 FastAPI 主入口

```python
# backend/main.py

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from routers import sessions, analysis, websocket
from services.session_manager import SessionManager
from config import settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期：启动时初始化数据库"""
    await SessionManager.init_db()
    yield


app = FastAPI(
    title="PBC Crypto Agent API",
    description="密码学方案自动分析与性能测量系统",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS：允许前端跨域访问
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.FRONTEND_ORIGIN],  # 生产环境限制为具体域名
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
app.include_router(sessions.router, prefix="/api/sessions", tags=["Sessions"])
app.include_router(analysis.router, prefix="/api/analysis", tags=["Analysis"])
app.include_router(websocket.router, prefix="/ws", tags=["WebSocket"])


@app.get("/health")
async def health_check():
    return {"status": "ok"}
```

---

### 4.3 会话管理模块

```python
# backend/services/session_manager.py

import uuid
import json
from datetime import datetime
from typing import List, Optional
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker, DeclarativeBase
from sqlalchemy import Column, String, Text, DateTime, select, delete
from config import settings


class Base(DeclarativeBase):
    pass


class SessionRecord(Base):
    """SQLAlchemy ORM 模型：一条会话记录"""
    __tablename__ = "sessions"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    title = Column(String(200), nullable=False, default="新会话")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    # 会话内容：序列化的 JSON，包含所有阶段输入和分析结果
    content = Column(Text, default="{}")


# 异步 SQLite 引擎
engine = create_async_engine(
    f"sqlite+aiosqlite:///{settings.DB_PATH}",
    echo=False,
)
AsyncSessionLocal = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


class SessionManager:
    """会话的增删改查逻辑"""

    @staticmethod
    async def init_db():
        """应用启动时创建数据库表"""
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

    @staticmethod
    async def create_session(title: str = "新会话") -> dict:
        async with AsyncSessionLocal() as db:
            record = SessionRecord(title=title)
            db.add(record)
            await db.commit()
            await db.refresh(record)
            return _record_to_dict(record)

    @staticmethod
    async def list_sessions() -> List[dict]:
        async with AsyncSessionLocal() as db:
            result = await db.execute(
                select(SessionRecord).order_by(SessionRecord.updated_at.desc())
            )
            return [_record_to_dict(r) for r in result.scalars().all()]

    @staticmethod
    async def get_session(session_id: str) -> Optional[dict]:
        async with AsyncSessionLocal() as db:
            result = await db.execute(
                select(SessionRecord).where(SessionRecord.id == session_id)
            )
            record = result.scalar_one_or_none()
            return _record_to_dict(record) if record else None

    @staticmethod
    async def update_session(session_id: str, content: dict, title: str = None) -> dict:
        """更新会话内容（分析结果写回）"""
        async with AsyncSessionLocal() as db:
            result = await db.execute(
                select(SessionRecord).where(SessionRecord.id == session_id)
            )
            record = result.scalar_one_or_none()
            if not record:
                raise ValueError(f"Session {session_id} not found")
            record.content = json.dumps(content, ensure_ascii=False)
            record.updated_at = datetime.utcnow()
            if title:
                record.title = title
            await db.commit()
            await db.refresh(record)
            return _record_to_dict(record)

    @staticmethod
    async def delete_session(session_id: str):
        async with AsyncSessionLocal() as db:
            await db.execute(
                delete(SessionRecord).where(SessionRecord.id == session_id)
            )
            await db.commit()


def _record_to_dict(record: SessionRecord) -> dict:
    return {
        "id": record.id,
        "title": record.title,
        "created_at": record.created_at.isoformat(),
        "updated_at": record.updated_at.isoformat(),
        "content": json.loads(record.content or "{}"),
    }
```

---

### 4.4 Agent 核心模块

```python
# backend/services/agent.py

from typing import AsyncGenerator
import json
from services.code_generator import CodeGenerator
from services.code_executor import CodeExecutor
from services.session_manager import SessionManager


class CryptoAnalysisAgent:
    """
    Agent 编排器：协调代码生成 → 执行 → 结果回写会话
    通过 AsyncGenerator 流式推送进度事件到 WebSocket
    """

    def __init__(self, session_id: str):
        self.session_id = session_id
        self.generator = CodeGenerator()
        self.executor = CodeExecutor()

    async def run(self, phases: dict) -> AsyncGenerator[dict, None]:
        """
        主流程入口
        :param phases: {"setup": "LaTeX...", "keygen": "LaTeX...", ...}
        :yields: 进度事件 dict，格式见下方
        """
        # 步骤 1：通知前端"开始分析"
        yield _event("status", {"step": "analyzing", "message": "正在解析公式..."})

        # 步骤 2：调用 Claude 生成代码（流式）
        generated_code = ""
        yield _event("status", {"step": "generating", "message": "大模型正在生成 PBC 代码..."})

        async for chunk in self.generator.generate(phases):
            generated_code += chunk
            yield _event("code_chunk", {"chunk": chunk})  # 增量推送代码片段

        yield _event("code_complete", {"code": generated_code})

        # 步骤 3：执行代码
        yield _event("status", {"step": "executing", "message": "正在沙箱中执行代码..."})
        execution_result = await self.executor.execute(generated_code)

        if execution_result["success"]:
            yield _event("result", {
                "timings": execution_result["timings"],
                "output": execution_result["output"],
            })
        else:
            yield _event("error", {"message": execution_result["error"]})

        # 步骤 4：将结果写回会话
        session = await SessionManager.get_session(self.session_id)
        content = session.get("content", {})
        content["phases"] = phases
        content["generated_code"] = generated_code
        content["execution_result"] = execution_result

        # 自动生成会话标题（取方案的前 30 字）
        first_phase = next(iter(phases.values()), "")
        title = f"方案分析 · {first_phase[:30]}..." if first_phase else "方案分析"
        await SessionManager.update_session(self.session_id, content, title=title)

        yield _event("done", {"session_id": self.session_id})


def _event(event_type: str, data: dict) -> dict:
    return {"event": event_type, "data": data}
```

---

### 4.5 代码生成模块

```python
# backend/services/code_generator.py

from typing import AsyncGenerator
import anthropic
from config import settings

# 系统提示：告知模型其角色和输出约束
SYSTEM_PROMPT = """你是一位密码学专家和 Python 工程师，专注于配对友好曲线（PBC）上的密码学方案实现。

你的任务是：
1. 接收用户提供的密码学方案各阶段 LaTeX 公式（Setup、KeyGen、Encryption、Decryption）
2. 生成对应的完整 Python 代码，使用 charm-crypto 库（PBC 绑定）
3. 代码必须：
   - 使用 charm.toolbox.pairinggroup 模块的 PairingGroup 和 ZR、G1、G2、GT 等类型
   - 对每个阶段函数使用 Python time 模块精确计时（纳秒级别）
   - 返回结构化计时结果字典：{"setup_ms": ..., "keygen_ms": ..., "encrypt_ms": ..., "decrypt_ms": ...}
   - 包含完整的 if __name__ == "__main__" 入口
   - 打印每个阶段的 JSON 计时结果，格式：TIMING_RESULT: {...}
4. 只输出 Python 代码，不要任何解释文字，不要 markdown 代码块标记

代码结构模板：
```python
import time, json
from charm.toolbox.pairinggroup import PairingGroup, ZR, G1, G2, GT, pair

def setup():
    start = time.perf_counter()
    # ... 实现 ...
    elapsed = (time.perf_counter() - start) * 1000
    return params, elapsed

def keygen(params):
    start = time.perf_counter()
    # ... 实现 ...
    elapsed = (time.perf_counter() - start) * 1000
    return keys, elapsed

def encrypt(params, pk, msg):
    start = time.perf_counter()
    # ... 实现 ...
    elapsed = (time.perf_counter() - start) * 1000
    return ciphertext, elapsed

def decrypt(params, sk, ciphertext):
    start = time.perf_counter()
    # ... 实现 ...
    elapsed = (time.perf_counter() - start) * 1000
    return plaintext, elapsed

if __name__ == "__main__":
    params, t_setup = setup()
    keys, t_keygen = keygen(params)
    ct, t_enc = encrypt(params, keys["pk"], b"hello")
    pt, t_dec = decrypt(params, keys["sk"], ct)
    result = {"setup_ms": round(t_setup, 4), "keygen_ms": round(t_keygen, 4),
              "encrypt_ms": round(t_enc, 4), "decrypt_ms": round(t_dec, 4)}
    print("TIMING_RESULT:", json.dumps(result))
```
"""


class CodeGenerator:
    def __init__(self):
        self.client = anthropic.AsyncAnthropic(api_key=settings.ANTHROPIC_API_KEY)

    async def generate(self, phases: dict) -> AsyncGenerator[str, None]:
        """
        使用 Claude 流式生成 PBC Python 代码
        :param phases: 各阶段 LaTeX 公式字典
        :yields: 代码字符串块
        """
        user_message = self._build_prompt(phases)

        async with self.client.messages.stream(
            model="claude-opus-4-5",
            max_tokens=4096,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user_message}],
        ) as stream:
            async for text in stream.text_stream:
                yield text

    def _build_prompt(self, phases: dict) -> str:
        lines = ["请根据以下密码学方案各阶段的 LaTeX 公式，生成完整的 Python + PBC 实现代码：\n"]
        phase_names = {
            "setup": "Setup（初始化）",
            "keygen": "KeyGen（密钥生成）",
            "encrypt": "Encryption（加密）",
            "decrypt": "Decryption（解密）",
        }
        for phase_key, phase_label in phase_names.items():
            formula = phases.get(phase_key, "（未提供）")
            lines.append(f"### {phase_label}\n```latex\n{formula}\n```\n")
        return "\n".join(lines)
```

---

### 4.6 代码执行模块

```python
# backend/services/code_executor.py

import asyncio
import json
import re
import tempfile
import os
from typing import Optional
from config import settings


class CodeExecutor:
    """
    在受限子进程中执行生成的 Python 代码
    - 超时保护（默认 60 秒）
    - 捕获 stdout/stderr 分离输出
    - 解析 TIMING_RESULT 标记行提取计时数据
    """

    def __init__(self, timeout: int = None):
        self.timeout = timeout or settings.EXECUTION_TIMEOUT

    async def execute(self, code: str) -> dict:
        """
        :param code: 待执行的 Python 代码字符串
        :return: {
            "success": bool,
            "timings": {"setup_ms": ..., ...},  # 成功时存在
            "output": str,                        # 完整 stdout
            "error": str                          # 失败时存在
        }
        """
        # 写入临时文件（避免 shell 注入）
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".py", delete=False, encoding="utf-8"
        ) as f:
            f.write(code)
            tmp_path = f.name

        try:
            proc = await asyncio.create_subprocess_exec(
                "python3", tmp_path,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                # 限制资源（Linux only）
                # 生产环境建议使用 cgroups 或 Docker 容器隔离
            )
            try:
                stdout, stderr = await asyncio.wait_for(
                    proc.communicate(), timeout=self.timeout
                )
            except asyncio.TimeoutError:
                proc.kill()
                return {
                    "success": False,
                    "error": f"执行超时（{self.timeout}秒）",
                    "output": "",
                }

            stdout_str = stdout.decode("utf-8", errors="replace")
            stderr_str = stderr.decode("utf-8", errors="replace")

            if proc.returncode != 0:
                return {
                    "success": False,
                    "error": stderr_str or "执行失败（无错误信息）",
                    "output": stdout_str,
                }

            # 提取 TIMING_RESULT 行
            timings = self._parse_timings(stdout_str)
            return {
                "success": True,
                "timings": timings,
                "output": stdout_str,
            }

        finally:
            os.unlink(tmp_path)

    @staticmethod
    def _parse_timings(output: str) -> Optional[dict]:
        """从 stdout 中提取 TIMING_RESULT: {...} JSON"""
        match = re.search(r"TIMING_RESULT:\s*(\{.+\})", output)
        if match:
            try:
                return json.loads(match.group(1))
            except json.JSONDecodeError:
                return None
        return None
```

---

### 4.7 图片解析模块

```python
# backend/services/image_parser.py

import base64
import anthropic
from config import settings

VISION_PROMPT = """请分析这张图片中的密码学公式，将其识别并转换为 LaTeX 格式。

要求：
1. 识别图片中的数学公式、符号和文字
2. 判断这属于密码学方案的哪个阶段（Setup/KeyGen/Encryption/Decryption）
3. 用 LaTeX 准确表示每个公式
4. 以 JSON 格式返回，结构如下：
{
  "setup": "LaTeX公式（若有）",
  "keygen": "LaTeX公式（若有）",
  "encrypt": "LaTeX公式（若有）",
  "decrypt": "LaTeX公式（若有）",
  "notes": "补充说明"
}
只返回 JSON，不要其他内容。"""


class ImageParser:
    def __init__(self):
        self.client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)

    def parse_image(self, image_bytes: bytes, media_type: str = "image/png") -> dict:
        """
        使用 Claude Vision 解析图片中的密码学公式
        :param image_bytes: 图片二进制内容
        :param media_type: MIME 类型（image/png, image/jpeg 等）
        :return: 各阶段 LaTeX 公式字典
        """
        b64_image = base64.standard_b64encode(image_bytes).decode("utf-8")

        message = self.client.messages.create(
            model="claude-opus-4-5",
            max_tokens=2048,
            messages=[
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "image",
                            "source": {
                                "type": "base64",
                                "media_type": media_type,
                                "data": b64_image,
                            },
                        },
                        {"type": "text", "text": VISION_PROMPT},
                    ],
                }
            ],
        )

        import json, re
        raw = message.content[0].text.strip()
        # 去掉可能的 markdown 代码块包裹
        raw = re.sub(r"^```json\s*|```$", "", raw, flags=re.MULTILINE).strip()
        return json.loads(raw)
```

---

### 4.8 数据模型 (Schemas)

```python
# backend/schemas/session.py

from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional, Dict, Any


class SessionCreate(BaseModel):
    title: str = Field(default="新会话", max_length=200)


class SessionUpdate(BaseModel):
    title: Optional[str] = Field(None, max_length=200)
    content: Optional[Dict[str, Any]] = None


class SessionResponse(BaseModel):
    id: str
    title: str
    created_at: datetime
    updated_at: datetime
    content: Dict[str, Any]

    class Config:
        from_attributes = True
```

```python
# backend/schemas/analysis.py

from pydantic import BaseModel
from typing import Optional, Dict


class PhaseInput(BaseModel):
    """各阶段 LaTeX 公式输入"""
    setup: Optional[str] = None
    keygen: Optional[str] = None
    encrypt: Optional[str] = None
    decrypt: Optional[str] = None


class AnalysisRequest(BaseModel):
    session_id: str
    phases: PhaseInput


class TimingResult(BaseModel):
    setup_ms: float
    keygen_ms: float
    encrypt_ms: float
    decrypt_ms: float


class AnalysisResponse(BaseModel):
    session_id: str
    generated_code: str
    timings: Optional[TimingResult]
    output: str
    success: bool
    error: Optional[str] = None
```

---

### 4.9 API 路由设计

#### 会话路由

```python
# backend/routers/sessions.py

from fastapi import APIRouter, HTTPException
from services.session_manager import SessionManager
from schemas.session import SessionCreate, SessionResponse
from typing import List

router = APIRouter()


@router.get("/", response_model=List[SessionResponse])
async def list_sessions():
    """获取所有会话（按更新时间倒序）"""
    return await SessionManager.list_sessions()


@router.post("/", response_model=SessionResponse, status_code=201)
async def create_session(body: SessionCreate):
    """创建新会话"""
    return await SessionManager.create_session(title=body.title)


@router.get("/{session_id}", response_model=SessionResponse)
async def get_session(session_id: str):
    """获取单个会话详情"""
    session = await SessionManager.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    return session


@router.delete("/{session_id}", status_code=204)
async def delete_session(session_id: str):
    """删除会话"""
    await SessionManager.delete_session(session_id)
```

#### WebSocket 路由

```python
# backend/routers/websocket.py

import json
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from services.agent import CryptoAnalysisAgent
from schemas.analysis import PhaseInput

router = APIRouter()


@router.websocket("/analysis/{session_id}")
async def analysis_ws(websocket: WebSocket, session_id: str):
    """
    WebSocket 连接：接收分析请求，流式推送进度事件
    
    客户端发送格式：
    {"phases": {"setup": "...", "keygen": "...", "encrypt": "...", "decrypt": "..."}}
    
    服务端推送事件格式：
    {"event": "status|code_chunk|code_complete|result|error|done", "data": {...}}
    """
    await websocket.accept()
    try:
        # 接收前端发来的阶段公式
        raw = await websocket.receive_text()
        payload = json.loads(raw)
        phases = payload.get("phases", {})

        # 启动 Agent 并流式推送事件
        agent = CryptoAnalysisAgent(session_id=session_id)
        async for event in agent.run(phases):
            await websocket.send_text(json.dumps(event, ensure_ascii=False))

    except WebSocketDisconnect:
        pass
    except Exception as e:
        await websocket.send_text(
            json.dumps({"event": "error", "data": {"message": str(e)}})
        )
    finally:
        await websocket.close()
```

#### 图片解析路由

```python
# backend/routers/analysis.py

from fastapi import APIRouter, UploadFile, File, HTTPException
from services.image_parser import ImageParser

router = APIRouter()
parser = ImageParser()


@router.post("/parse-image")
async def parse_image(file: UploadFile = File(...)):
    """
    上传公式图片，返回识别出的各阶段 LaTeX 公式
    支持：image/png, image/jpeg, image/webp
    """
    allowed_types = {"image/png", "image/jpeg", "image/webp", "image/gif"}
    if file.content_type not in allowed_types:
        raise HTTPException(400, detail=f"不支持的文件类型: {file.content_type}")

    content = await file.read()
    if len(content) > 10 * 1024 * 1024:  # 10MB 限制
        raise HTTPException(400, detail="图片文件不能超过 10MB")

    try:
        result = parser.parse_image(content, media_type=file.content_type)
        return {"success": True, "phases": result}
    except Exception as e:
        raise HTTPException(500, detail=f"图片解析失败: {str(e)}")
```

---

## 5. 前端技术设计

### 5.1 技术选型

| 层级 | 技术 | 说明 |
|------|------|------|
| 框架 | React 18 + TypeScript | 类型安全 + Hooks |
| 构建 | Vite 5 | 极速 HMR |
| 状态管理 | Zustand | 轻量、无 Provider 地狱 |
| HTTP 客户端 | Axios | 拦截器 + 统一错误处理 |
| 公式渲染 | KaTeX | 高性能 LaTeX 渲染 |
| 代码高亮 | Prism.js / Shiki | Python 语法高亮 |
| 图表 | Recharts | 时间对比柱状图 |
| 样式 | Tailwind CSS | 原子化 CSS |

---

### 5.2 组件结构

```tsx
// frontend/src/App.tsx

import { useEffect } from 'react'
import { AppLayout } from './components/layout/AppLayout'
import { useSessionStore } from './store/sessionStore'

export default function App() {
  const fetchSessions = useSessionStore(s => s.fetchSessions)

  // 应用启动时加载所有历史会话
  useEffect(() => {
    fetchSessions()
  }, [fetchSessions])

  return <AppLayout />
}
```

---

### 5.3 会话侧边栏组件

```tsx
// frontend/src/components/layout/Sidebar.tsx

import { useState } from 'react'
import { useSessionStore } from '../../store/sessionStore'
import { formatDistanceToNow } from 'date-fns'
import { zhCN } from 'date-fns/locale'

export function Sidebar() {
  const { sessions, activeSessionId, setActiveSession, createSession, deleteSession } =
    useSessionStore()
  const [hoveredId, setHoveredId] = useState<string | null>(null)

  return (
    <aside className="w-64 h-screen bg-gray-950 border-r border-gray-800 flex flex-col">
      {/* 顶部标题 + 新建按钮 */}
      <div className="flex items-center justify-between px-4 py-4 border-b border-gray-800">
        <h1 className="text-sm font-semibold text-gray-200 tracking-wide">
          会话历史
        </h1>
        <button
          onClick={() => createSession()}
          className="text-xs text-indigo-400 hover:text-indigo-300 px-2 py-1 
                     rounded border border-indigo-800 hover:border-indigo-600 transition"
        >
          + 新建
        </button>
      </div>

      {/* 会话列表 */}
      <nav className="flex-1 overflow-y-auto px-2 py-2 space-y-1">
        {sessions.length === 0 && (
          <p className="text-xs text-gray-500 text-center mt-8">
            暂无会话，点击"新建"开始
          </p>
        )}
        {sessions.map(session => (
          <div
            key={session.id}
            onMouseEnter={() => setHoveredId(session.id)}
            onMouseLeave={() => setHoveredId(null)}
            onClick={() => setActiveSession(session.id)}
            className={`
              group relative flex items-start gap-2 px-3 py-2.5 rounded-lg cursor-pointer
              transition-colors duration-150
              ${activeSessionId === session.id
                ? 'bg-indigo-900/40 border border-indigo-700/50'
                : 'hover:bg-gray-800/60 border border-transparent'
              }
            `}
          >
            {/* 会话图标 */}
            <span className="text-indigo-400 mt-0.5 flex-shrink-0">⬡</span>

            {/* 会话信息 */}
            <div className="flex-1 min-w-0">
              <p className="text-sm text-gray-200 truncate font-medium">
                {session.title}
              </p>
              <p className="text-xs text-gray-500 mt-0.5">
                {formatDistanceToNow(new Date(session.updated_at), {
                  addSuffix: true,
                  locale: zhCN,
                })}
              </p>
            </div>

            {/* 删除按钮（hover 显示）*/}
            {hoveredId === session.id && (
              <button
                onClick={e => {
                  e.stopPropagation()
                  deleteSession(session.id)
                }}
                className="flex-shrink-0 text-gray-600 hover:text-red-400 text-xs transition"
                title="删除会话"
              >
                ✕
              </button>
            )}
          </div>
        ))}
      </nav>

      {/* 底部：系统信息 */}
      <div className="px-4 py-3 border-t border-gray-800">
        <p className="text-xs text-gray-600">PBC Crypto Agent v1.0</p>
      </div>
    </aside>
  )
}
```

---

### 5.4 公式输入组件

```tsx
// frontend/src/components/input/PhaseInputPanel.tsx

import { useState } from 'react'
import { LatexEditor } from './LatexEditor'
import { ImageUploader } from './ImageUploader'
import { useAnalysisStore } from '../../store/analysisStore'
import type { PhaseInput } from '../../types/analysis'

const PHASES: { key: keyof PhaseInput; label: string; description: string }[] = [
  { key: 'setup',   label: 'Setup',      description: '系统初始化，生成公共参数' },
  { key: 'keygen',  label: 'KeyGen',     description: '密钥生成算法' },
  { key: 'encrypt', label: 'Encryption', description: '加密算法' },
  { key: 'decrypt', label: 'Decryption', description: '解密算法' },
]

export function PhaseInputPanel() {
  const [inputMode, setInputMode] = useState<'latex' | 'image'>('latex')
  const { phases, setPhase, startAnalysis, isRunning } = useAnalysisStore()

  return (
    <div className="flex flex-col h-full">
      {/* 模式切换 */}
      <div className="flex gap-2 mb-4">
        <button
          onClick={() => setInputMode('latex')}
          className={`px-4 py-1.5 rounded text-sm font-medium transition
            ${inputMode === 'latex'
              ? 'bg-indigo-600 text-white'
              : 'bg-gray-800 text-gray-400 hover:text-gray-200'
            }`}
        >
          LaTeX 公式输入
        </button>
        <button
          onClick={() => setInputMode('image')}
          className={`px-4 py-1.5 rounded text-sm font-medium transition
            ${inputMode === 'image'
              ? 'bg-indigo-600 text-white'
              : 'bg-gray-800 text-gray-400 hover:text-gray-200'
            }`}
        >
          图片上传解析
        </button>
      </div>

      {inputMode === 'image' && (
        <ImageUploader />
      )}

      {/* 各阶段输入区 */}
      <div className="space-y-4 flex-1 overflow-y-auto">
        {PHASES.map(phase => (
          <div key={phase.key} className="border border-gray-700 rounded-lg p-4">
            <div className="flex items-center gap-2 mb-2">
              <span className="text-xs font-bold text-indigo-400 uppercase tracking-widest">
                {phase.label}
              </span>
              <span className="text-xs text-gray-500">{phase.description}</span>
            </div>
            <LatexEditor
              value={phases[phase.key] || ''}
              onChange={val => setPhase(phase.key, val)}
              placeholder={`输入 ${phase.label} 阶段的 LaTeX 公式...`}
            />
          </div>
        ))}
      </div>

      {/* 提交按钮 */}
      <button
        onClick={startAnalysis}
        disabled={isRunning}
        className={`mt-4 w-full py-3 rounded-lg font-semibold text-sm transition
          ${isRunning
            ? 'bg-gray-700 text-gray-500 cursor-not-allowed'
            : 'bg-indigo-600 hover:bg-indigo-500 text-white'
          }`}
      >
        {isRunning ? '⏳ 分析中...' : '▶ 开始分析'}
      </button>
    </div>
  )
}
```

---

### 5.5 代码展示组件

```tsx
// frontend/src/components/output/CodeViewer.tsx

import { useEffect, useRef } from 'react'
import Prism from 'prismjs'
import 'prismjs/components/prism-python'
import { useAnalysisStore } from '../../store/analysisStore'

export function CodeViewer() {
  const { generatedCode, isStreaming } = useAnalysisStore()
  const codeRef = useRef<HTMLElement>(null)

  useEffect(() => {
    if (codeRef.current && !isStreaming) {
      Prism.highlightElement(codeRef.current)
    }
  }, [generatedCode, isStreaming])

  if (!generatedCode) return null

  return (
    <div className="border border-gray-700 rounded-lg overflow-hidden">
      {/* 标题栏 */}
      <div className="flex items-center justify-between px-4 py-2 bg-gray-800 border-b border-gray-700">
        <span className="text-xs font-medium text-gray-300">生成的 Python + PBC 代码</span>
        <div className="flex items-center gap-2">
          {isStreaming && (
            <span className="text-xs text-indigo-400 animate-pulse">● 生成中...</span>
          )}
          <button
            onClick={() => navigator.clipboard.writeText(generatedCode)}
            className="text-xs text-gray-400 hover:text-gray-200 transition"
          >
            复制
          </button>
        </div>
      </div>

      {/* 代码区 */}
      <div className="overflow-auto max-h-96 bg-gray-950 text-sm">
        <pre className="p-4">
          <code ref={codeRef} className="language-python">
            {generatedCode}
          </code>
        </pre>
      </div>
    </div>
  )
}
```

---

### 5.6 结果展示组件

```tsx
// frontend/src/components/output/TimingResult.tsx

import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts'
import { useAnalysisStore } from '../../store/analysisStore'

const PHASE_LABELS: Record<string, string> = {
  setup_ms:   'Setup',
  keygen_ms:  'KeyGen',
  encrypt_ms: 'Encryption',
  decrypt_ms: 'Decryption',
}

export function TimingResult() {
  const { timings, executionOutput, executionError } = useAnalysisStore()

  if (executionError) {
    return (
      <div className="border border-red-800 rounded-lg p-4 bg-red-950/30">
        <p className="text-xs font-bold text-red-400 mb-2">执行错误</p>
        <pre className="text-xs text-red-300 whitespace-pre-wrap">{executionError}</pre>
      </div>
    )
  }

  if (!timings) return null

  const chartData = Object.entries(timings).map(([key, value]) => ({
    name: PHASE_LABELS[key] || key,
    ms: value,
  }))

  return (
    <div className="border border-gray-700 rounded-lg p-4 space-y-4">
      <h3 className="text-sm font-semibold text-gray-200">⏱ 各阶段计算开销</h3>

      {/* 数值卡片 */}
      <div className="grid grid-cols-4 gap-3">
        {chartData.map(item => (
          <div key={item.name} className="bg-gray-800 rounded-lg p-3 text-center">
            <p className="text-xs text-gray-400 mb-1">{item.name}</p>
            <p className="text-xl font-bold text-indigo-300">{item.ms.toFixed(3)}</p>
            <p className="text-xs text-gray-500">ms</p>
          </div>
        ))}
      </div>

      {/* 柱状图 */}
      <ResponsiveContainer width="100%" height={200}>
        <BarChart data={chartData} margin={{ top: 10, right: 10, left: 0, bottom: 0 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
          <XAxis dataKey="name" tick={{ fontSize: 12, fill: '#9ca3af' }} />
          <YAxis tick={{ fontSize: 12, fill: '#9ca3af' }} unit=" ms" />
          <Tooltip
            contentStyle={{ background: '#1f2937', border: '1px solid #374151', borderRadius: 6 }}
            labelStyle={{ color: '#e5e7eb' }}
            formatter={(val: number) => [`${val.toFixed(4)} ms`, '耗时']}
          />
          <Bar dataKey="ms" fill="#6366f1" radius={[4, 4, 0, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  )
}
```

---

### 5.7 状态管理

```typescript
// frontend/src/store/sessionStore.ts

import { create } from 'zustand'
import * as sessionsApi from '../api/sessions'
import type { Session } from '../types/session'

interface SessionStore {
  sessions: Session[]
  activeSessionId: string | null
  isLoading: boolean

  fetchSessions: () => Promise<void>
  createSession: (title?: string) => Promise<void>
  setActiveSession: (id: string) => void
  deleteSession: (id: string) => Promise<void>
}

export const useSessionStore = create<SessionStore>((set, get) => ({
  sessions: [],
  activeSessionId: null,
  isLoading: false,

  fetchSessions: async () => {
    set({ isLoading: true })
    try {
      const sessions = await sessionsApi.listSessions()
      set({ sessions })
      // 默认激活第一个会话
      if (sessions.length > 0 && !get().activeSessionId) {
        set({ activeSessionId: sessions[0].id })
      }
    } finally {
      set({ isLoading: false })
    }
  },

  createSession: async (title = '新会话') => {
    const session = await sessionsApi.createSession(title)
    set(state => ({
      sessions: [session, ...state.sessions],
      activeSessionId: session.id,
    }))
  },

  setActiveSession: (id) => set({ activeSessionId: id }),

  deleteSession: async (id) => {
    await sessionsApi.deleteSession(id)
    set(state => {
      const newSessions = state.sessions.filter(s => s.id !== id)
      return {
        sessions: newSessions,
        activeSessionId:
          state.activeSessionId === id
            ? (newSessions[0]?.id ?? null)
            : state.activeSessionId,
      }
    })
  },
}))
```

```typescript
// frontend/src/store/analysisStore.ts

import { create } from 'zustand'
import { useSessionStore } from './sessionStore'
import { createWebSocketConnection } from '../hooks/useWebSocket'
import type { PhaseInput, TimingResult } from '../types/analysis'

interface AnalysisStore {
  phases: PhaseInput
  generatedCode: string
  isStreaming: boolean
  isRunning: boolean
  timings: TimingResult | null
  executionOutput: string
  executionError: string | null

  setPhase: (key: keyof PhaseInput, value: string) => void
  setPhases: (phases: PhaseInput) => void  // 图片解析后批量填充
  startAnalysis: () => void
  reset: () => void
}

export const useAnalysisStore = create<AnalysisStore>((set, get) => ({
  phases: { setup: '', keygen: '', encrypt: '', decrypt: '' },
  generatedCode: '',
  isStreaming: false,
  isRunning: false,
  timings: null,
  executionOutput: '',
  executionError: null,

  setPhase: (key, value) =>
    set(state => ({ phases: { ...state.phases, [key]: value } })),

  setPhases: (phases) => set({ phases }),

  startAnalysis: () => {
    const sessionId = useSessionStore.getState().activeSessionId
    if (!sessionId) return
    if (get().isRunning) return

    set({ isRunning: true, generatedCode: '', timings: null, executionError: null, isStreaming: false })

    const ws = createWebSocketConnection(`/ws/analysis/${sessionId}`)

    ws.onopen = () => {
      ws.send(JSON.stringify({ phases: get().phases }))
    }

    ws.onmessage = (e) => {
      const { event, data } = JSON.parse(e.data)
      switch (event) {
        case 'code_chunk':
          set(state => ({ generatedCode: state.generatedCode + data.chunk, isStreaming: true }))
          break
        case 'code_complete':
          set({ isStreaming: false })
          break
        case 'result':
          set({ timings: data.timings, executionOutput: data.output })
          break
        case 'error':
          set({ executionError: data.message })
          break
        case 'done':
          set({ isRunning: false })
          // 刷新会话列表（标题可能已更新）
          useSessionStore.getState().fetchSessions()
          break
      }
    }

    ws.onerror = () => {
      set({ executionError: 'WebSocket 连接错误', isRunning: false })
    }
  },

  reset: () => set({
    phases: { setup: '', keygen: '', encrypt: '', decrypt: '' },
    generatedCode: '', isStreaming: false, isRunning: false,
    timings: null, executionOutput: '', executionError: null,
  }),
}))
```

---

### 5.8 API 服务层

```typescript
// frontend/src/api/client.ts

import axios from 'axios'

const BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000'

export const apiClient = axios.create({
  baseURL: BASE_URL,
  timeout: 30_000,
})

// 统一错误处理
apiClient.interceptors.response.use(
  r => r,
  err => {
    const msg = err.response?.data?.detail || err.message || '请求失败'
    console.error('[API Error]', msg)
    return Promise.reject(new Error(msg))
  }
)
```

```typescript
// frontend/src/api/sessions.ts

import { apiClient } from './client'
import type { Session } from '../types/session'

export const listSessions  = () =>
  apiClient.get<Session[]>('/api/sessions/').then(r => r.data)

export const createSession = (title: string) =>
  apiClient.post<Session>('/api/sessions/', { title }).then(r => r.data)

export const getSession    = (id: string) =>
  apiClient.get<Session>(`/api/sessions/${id}`).then(r => r.data)

export const deleteSession = (id: string) =>
  apiClient.delete(`/api/sessions/${id}`)
```

```typescript
// frontend/src/api/analysis.ts

import { apiClient } from './client'
import type { PhaseInput } from '../types/analysis'

export const parseImage = async (file: File): Promise<PhaseInput> => {
  const form = new FormData()
  form.append('file', file)
  const r = await apiClient.post('/api/analysis/parse-image', form, {
    headers: { 'Content-Type': 'multipart/form-data' },
    timeout: 60_000,  // 图片解析时间较长
  })
  return r.data.phases
}
```

```typescript
// frontend/src/hooks/useWebSocket.ts

const WS_BASE = import.meta.env.VITE_WS_BASE_URL || 'ws://localhost:8000'

export function createWebSocketConnection(path: string): WebSocket {
  return new WebSocket(`${WS_BASE}${path}`)
}
```

---

## 6. 数据流与时序图

```
用户                前端 React             后端 FastAPI          Claude API       PBC 执行环境
 │                      │                       │                    │                 │
 │  输入 LaTeX 公式      │                       │                    │                 │
 │──────────────────────▶│                       │                    │                 │
 │                      │  WebSocket 连接         │                    │                 │
 │                      │──────────────────────▶│                    │                 │
 │                      │  发送 phases JSON      │                    │                 │
 │                      │──────────────────────▶│                    │                 │
 │                      │                       │  调用 Claude API    │                 │
 │                      │                       │───────────────────▶│                 │
 │                      │  event: code_chunk ×N  │  流式返回代码       │                 │
 │                      │◀─────────────────────│◀───────────────────│                 │
 │  实时看到代码生成      │                       │                    │                 │
 │◀─────────────────────│                       │                    │                 │
 │                      │  event: code_complete  │                    │                 │
 │                      │◀─────────────────────│                    │                 │
 │                      │                       │  subprocess 执行代码│                 │
 │                      │                       │──────────────────────────────────────▶│
 │                      │                       │  stdout: TIMING_RESULT: {...}          │
 │                      │                       │◀──────────────────────────────────────│
 │                      │  event: result         │                    │                 │
 │                      │◀─────────────────────│                    │                 │
 │  看到时间柱状图        │                       │                    │                 │
 │◀─────────────────────│                       │                    │                 │
 │                      │  event: done           │                    │                 │
 │                      │◀─────────────────────│                    │                 │
 │                      │  会话自动保存，侧边栏更新│                    │                 │
 │◀─────────────────────│                       │                    │                 │
```

---

## 7. 部署配置

### 环境变量

```bash
# .env.example

# 后端配置
ANTHROPIC_API_KEY=sk-ant-xxxxx
DB_PATH=./storage/sessions.db
EXECUTION_TIMEOUT=60          # 代码执行超时（秒）
FRONTEND_ORIGIN=http://localhost:5173

# 前端配置（Vite 环境变量，需 VITE_ 前缀）
VITE_API_BASE_URL=http://localhost:8000
VITE_WS_BASE_URL=ws://localhost:8000
```

### config.py

```python
# backend/config.py

from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    ANTHROPIC_API_KEY: str
    DB_PATH: str = "./storage/sessions.db"
    EXECUTION_TIMEOUT: int = 60
    FRONTEND_ORIGIN: str = "http://localhost:5173"

    class Config:
        env_file = ".env"

settings = Settings()
```

### Docker Compose

```yaml
# docker-compose.yml

version: "3.9"

services:
  backend:
    build:
      context: ./backend
      dockerfile: Dockerfile
    ports:
      - "8000:8000"
    environment:
      - ANTHROPIC_API_KEY=${ANTHROPIC_API_KEY}
      - DB_PATH=/app/storage/sessions.db
      - FRONTEND_ORIGIN=http://localhost:5173
    volumes:
      - backend_storage:/app/storage
    restart: unless-stopped

  frontend:
    build:
      context: ./frontend
      dockerfile: Dockerfile
    ports:
      - "5173:80"
    environment:
      - VITE_API_BASE_URL=http://localhost:8000
      - VITE_WS_BASE_URL=ws://localhost:8000
    depends_on:
      - backend
    restart: unless-stopped

volumes:
  backend_storage:
```

### Dockerfile（后端）

```dockerfile
# backend/Dockerfile

FROM python:3.11-slim

# 安装 PBC 系统依赖
RUN apt-get update && apt-get install -y \
    libpbc-dev libgmp-dev gcc build-essential \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .
RUN mkdir -p storage

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### 启动命令

```bash
# 开发环境

# 后端
cd backend
pip install -r requirements.txt
uvicorn main:app --reload --port 8000

# 前端
cd frontend
npm install
npm run dev

# 生产环境（Docker）
docker-compose up -d --build
```

---

## 8. 安全与限制

### 代码执行安全

| 风险 | 缓解措施 |
|------|----------|
| 恶意代码执行 | `subprocess` 子进程隔离，无 `shell=True` |
| 资源耗尽 | `asyncio.wait_for` 超时限制（60s） |
| 文件系统访问 | 生产环境使用 Docker 容器，只读挂载必要目录 |
| 无限循环 | 超时后 `proc.kill()` 强制终止 |
| 内存溢出 | 生产环境通过 cgroups 或 Docker `--memory` 限制 |

> **生产建议**：使用 `gVisor` 或 `nsjail` 作为额外的内核级隔离层，比 Docker 容器更安全。

### API 安全

```python
# 建议添加请求速率限制（使用 slowapi）

from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)

@router.post("/parse-image")
@limiter.limit("10/minute")  # 每 IP 每分钟最多 10 次
async def parse_image(...):
    ...
```

---

## 9. 扩展与迭代建议

### 近期可扩展功能

1. **多曲线对比**：支持同一方案在不同 PBC 曲线（MNT224、SS512、BN256）上的性能横向对比，生成对比报告
2. **批量测试**：支持配置测试轮次（如运行 100 次取均值），消除单次测量误差
3. **导出报告**：将分析结果导出为 PDF 或 Markdown 报告，包含公式、代码和性能图表
4. **错误修复循环**：若代码执行失败，Agent 自动将错误信息反馈给 Claude，进行代码修复（最多 3 次重试）
5. **方案库**：预置经典方案（BLS 签名、Waters IBE 等）作为参考模板

### 代码修复循环示例

```python
# 在 agent.py 中扩展：自动重试修复

async def run_with_retry(self, phases: dict, max_retries: int = 3):
    code = ""
    for attempt in range(max_retries):
        # 生成代码
        async for chunk in self.generator.generate(phases, previous_error=None if attempt == 0 else last_error):
            code += chunk
        
        # 执行代码
        result = await self.executor.execute(code)
        if result["success"]:
            return result
        
        last_error = result["error"]
        yield _event("retry", {"attempt": attempt + 1, "error": last_error})
    
    return {"success": False, "error": f"经 {max_retries} 次尝试后仍失败"}
```

---

*文档结束 · PBC Crypto Agent v1.0 · 如有问题请提交 Issue*