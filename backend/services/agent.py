from typing import AsyncGenerator
import json
import re
from openai import AsyncOpenAI
from config import settings
from services.mcp_client import MCPClient
from services.session_manager import SessionManager
from services.latex_parser import ExtractedPhase


# Known parameter patterns in cryptographic LaTeX
# In raw strings: r'\\ell' = regex \\ell = matches literal \ell in text
_PARAM_PATTERNS = [
    # (regex_pattern, param_name, default_small_value, description)
    (r'n(?!\w)', 'n', 2, '矩阵列数 / LSSS 列数'),
    (r'\\ell\b', 'ℓ', 2, 'LSSS 访问矩阵行数'),
    (r'w_\{?\\max\}?|\\omega_\{?\\max\}?', 'ω_max', 3, '最大支持宽度'),
    (r'\\mathcal\{AU\}|\\text\{AU\}', '|U|', 3, '属性全集大小'),
    (r'\\ell\s*\\times\s*n', 'ℓ×n', 6, '矩阵大小'),
]


def discover_parameters(all_phases: list[ExtractedPhase]) -> dict[str, int]:
    """Scan all phases to discover parameters and assign small concrete values.

    Returns dict like {"n": 2, "ℓ": 2, "ω_max": 3, "|U|": 3}
    """
    all_text = " ".join(p.content for p in all_phases)
    params = {}
    descs = {}

    for pattern, name, default, desc in _PARAM_PATTERNS:
        if re.search(pattern, all_text):
            params[name] = default
            descs[name] = desc

    # Ensure |U| ≥ n (attributes must cover matrix columns)
    if "|U|" in params and "n" in params:
        params["|U|"] = max(params["|U|"], params["n"] + 1)

    return params


def format_param_table(params: dict[str, int]) -> str:
    """Format discovered parameters as a readable table for the LLM."""
    if not params:
        return ""
    descs = {name: desc for _, name, _, desc in _PARAM_PATTERNS}
    lines = ["| 参数 | 值 | 说明 |", "|------|-----|------|"]
    for name, value in params.items():
        desc = descs.get(name, "")
        lines.append(f"| {name} | {value} | {desc} |")
    return "\n".join(lines)


class ElementRegistry:
    """Structured tracking of all element references across phases.

    Instead of passing raw tool call logs, this maintains a clean registry
    that the LLM can directly use to reference elements from previous phases.
    """

    def __init__(self):
        self._elements: list[dict] = []  # [{ref, group, label, phase}]
        self._counter = 0

    def record(self, tool_name: str, arguments: dict, result_str: str, phase_label: str):
        """Parse tool result and register any element reference created.

        MCP server returns bare strings like "elem_3" (not JSON) for most tools.
        We handle both bare string and JSON dict formats.
        """
        elem_ref = None
        group = ""

        # Try to parse as JSON first
        result_obj = None
        if isinstance(result_str, str):
            try:
                result_obj = json.loads(result_str)
            except (json.JSONDecodeError, TypeError):
                result_obj = None
        elif isinstance(result_str, dict):
            result_obj = result_str

        if isinstance(result_obj, dict):
            # JSON format: {"element_ref": "elem_3", "type": "Zr", ...}
            elem_ref = result_obj.get("element_ref") or result_obj.get("ref")
            group = result_obj.get("type") or result_obj.get("group") or ""
        elif isinstance(result_str, str):
            # Bare string format: "elem_3" (most common from MCP server)
            stripped = result_str.strip().strip('"')
            if re.match(r'^elem_\d+$', stripped):
                elem_ref = stripped

        if not elem_ref:
            return

        # Determine group type from tool name if not from result
        if not group:
            group = self._infer_group(tool_name, arguments)

        # Build a meaningful label based on the tool call
        label = self._make_label(tool_name, arguments, group)

        # Check if this ref already exists (update label if so)
        for e in self._elements:
            if e["ref"] == elem_ref:
                if label:
                    e["label"] = label
                return

        self._elements.append({
            "ref": elem_ref,
            "group": group,
            "label": label,
            "phase": phase_label,
        })

    def _infer_group(self, tool_name: str, arguments: dict) -> str:
        """Infer the group type from the tool name and arguments."""
        if tool_name == "random_zr":
            return "Zr"
        elif tool_name == "random_g1":
            return "G1"
        elif tool_name == "random_g2":
            return "G2"
        elif tool_name == "group_exp":
            # Look up the base element's group from the registry
            base_ref = arguments.get("base_ref", "")
            for e in self._elements:
                if e["ref"] == base_ref:
                    return e["group"]
            return ""
        elif tool_name in ("group_mul", "group_div"):
            # Same group as operands
            ref1 = arguments.get("ref1", "")
            for e in self._elements:
                if e["ref"] == ref1:
                    return e["group"]
            return ""
        elif tool_name == "pairing_compute":
            return "GT"
        elif tool_name == "hash_to_group":
            return arguments.get("group", "G1").upper()
        elif tool_name == "group_inv":
            ref = arguments.get("ref", "")
            for e in self._elements:
                if e["ref"] == ref:
                    return e["group"]
            return ""
        return ""

    def _make_label(self, tool_name: str, arguments: dict, group: str) -> str:
        """Generate a human-readable label for an element."""
        if tool_name == "init_pairing":
            return f"pairing (curve={arguments.get('curve_type', 'a')})"
        elif tool_name == "random_zr":
            return "random scalar ∈ Zr"
        elif tool_name == "random_g1":
            return "random element ∈ G1"
        elif tool_name == "random_g2":
            return "random element ∈ G2"
        elif tool_name == "group_exp":
            base = arguments.get("base_ref", "?")
            exp = arguments.get("exp_ref", "?")
            return f"{base}^{exp}"
        elif tool_name == "group_mul":
            r1 = arguments.get("ref1", "?")
            r2 = arguments.get("ref2", "?")
            return f"{r1} · {r2}"
        elif tool_name == "group_div":
            r1 = arguments.get("ref1", "?")
            r2 = arguments.get("ref2", "?")
            return f"{r1} / {r2}"
        elif tool_name == "group_inv":
            return f"({arguments.get('ref', '?')})^(-1)"
        elif tool_name == "pairing_compute":
            r1 = arguments.get("g1_ref", arguments.get("ref1", "?"))
            r2 = arguments.get("g2_ref", arguments.get("ref2", "?"))
            return f"e({r1}, {r2}) ∈ GT"
        elif tool_name == "hash_to_group":
            data = arguments.get("data", "?")
            grp = arguments.get("group", "g1")
            return f"H(\"{data}\") ∈ {grp}"
        return group

    def format_for_prompt(self) -> str:
        """Format the registry as a clean table for the LLM prompt."""
        if not self._elements:
            return ""
        lines = []
        for e in self._elements:
            lines.append(f"| {e['ref']} | {e['group']:>3} | {e['label']} | {e['phase']} |")
        header = "| 引用 | 群 | 含义 | 创建于 |\n|------|-----|------|--------|"
        return header + "\n" + "\n".join(lines)

    def get_available_refs(self, group_filter: str = "") -> list[str]:
        """Get list of available element references, optionally filtered by group."""
        if group_filter:
            return [e["ref"] for e in self._elements if e["group"] == group_filter]
        return [e["ref"] for e in self._elements]

SYSTEM_PROMPT = """你是一个 LaTeX 公式到 MCP 工具调用的机械翻译器。

═══════════════════════════════════════════
⚠️ 核心规则：只翻译，不创造 ⚠️
═══════════════════════════════════════════

你的唯一任务：把给定的 LaTeX 公式中的每个数学运算，翻译成对应的 MCP 工具调用。

绝对禁止的行为：
❌ 使用你的密码学知识来"补充"公式中没有的内容
❌ 发明公式中不存在的变量名或组件名
❌ 参考你所知的其他密码学方案的结构
❌ 对公式做任何扩展或推广

你必须严格遵守的行为：
✅ 只处理当前阶段 LaTeX 文本中明确写出的公式和描述
✅ 严格按照公式中的符号调用工具，一个符号一个工具
✅ 从自然语言描述中理解参数含义（如"随机选取 α"→ random_zr）
✅ 如果公式引用了前一阶段的结果，使用元素引用表中的 elem_N
✅ 对循环结构，使用「参数表」中的具体值进行展开

═══════════════════════════════════════════
LaTeX 记号理解规则（必须掌握）
═══════════════════════════════════════════

密码学论文大量使用以下 LaTeX 记号，你必须正确理解：

1. 循环/集合展开记号：
   \\{C_{{0,k}}\\}}_{{k \\in [n]}} 表示"对 k=1,2,...,n 重复生成 C_{{0,k}}"
   即 n 次循环，每次生成一个 C_{{0,k}}

   \\{C_{{3,i,j}}\\}}_{{i \\in [\\ell], j \\in \\{{2,...,\\omega_{{\\max}}\\}}}} 表示"对每个 i=1..ℓ，每个 j=2..ω_max"
   即 ℓ × (ω_max-1) 次循环

2. [n] 表示 {{1, 2, ..., n}}（标准数学记号）

3. u ∈ U 表示"从属性全集 U 中选取一个 u"
   U 的大小 |U| 在 Global Setup 中定义

4. ℓ 是 LSSS 访问矩阵的行数，n 是列数

5. ω_max 是最大支持宽度

6. 参数来源：所有参数值在「方案参数」中给出

═══════════════════════════════════════════
参数初始化规则
═══════════════════════════════════════════

你会收到一张「方案参数」表，列出所有参数的具体值（为了可执行性取小值）。

当看到这些记号时，用参数表中的值展开：
- [n] → {{1, 2, ..., n}}（如 n=2 则 k=1,2）
- [ℓ] → {{1, 2, ..., ℓ}}（如 ℓ=2 则 i=1,2）
- u ∈ U → 从 {{1, ..., |U|}} 中选一个 u（如 u=1）
- j ∈ {{2,...,ω_max}} → j=2,3,...,ω_max（如 ω_max=3 则 j=2,3）

展开时：每个 (i,j) 组合都需要独立的工具调用来生成对应的密文/密钥元素。

═══════════════════════════════════════════
可用的 MCP 工具
═══════════════════════════════════════════

- init_pairing(curve_type): 初始化配对群。curve_type 推荐 "a"
- random_zr(pairing_id): 生成 Zr 随机数
- random_g1(pairing_id): 生成 G1 随机元素
- random_g2(pairing_id): 生成 G2 随机元素
- pairing_compute(pairing_id, g1_ref, g2_ref): 计算 e(g1, g2)，返回 GT 元素
- group_exp(pairing_id, base_ref, exp_ref): 幂运算 base^exp
- group_mul(pairing_id, ref1, ref2): 乘法 ref1 * ref2
- group_div(pairing_id, ref1, ref2): 除法 ref1 / ref2
- group_inv(pairing_id, ref): 求逆 ref^(-1)
- hash_to_group(pairing_id, data, group): 哈希 H(data)。group 为 "g1" 或 "g2"
- element_to_string(pairing_id, ref): 元素转字符串
- element_equals(pairing_id, ref1, ref2): 比较两元素

═══════════════════════════════════════════
LaTeX 符号 → 工具翻译对照表
═══════════════════════════════════════════

$\\alpha \\leftarrow \\mathbb{Z}_q$ → random_zr(pairing_id)
$g$ 或 "生成元" → random_g1(pairing_id)  [对称配对 G1=G2]
$g^a$ → group_exp(pairing_id, g_ref, a_ref)
$e(g_1, g_2)$ 或 $e(g,g)$ → pairing_compute(pairing_id, g1_ref, g2_ref)
$H(x)$ 或 $\\mathcal{H}(\\text{GID}\\parallel j)$ → hash_to_group(pairing_id, "x", "g1")
$\\prod_{i} X_i$ → 逐步 group_mul
$A \\cdot B$ → group_mul(pairing_id, A_ref, B_ref)
$A / B$ → group_div(pairing_id, A_ref, B_ref)
$X^{{-1}}$ → group_inv(pairing_id, X_ref)
$e(g,g)^\\alpha$ → 先 pairing_compute，再 group_exp

═══════════════════════════════════════════
翻译示例
═══════════════════════════════════════════

假设参数表：n=2, ℓ=2, ω_max=3, |U|=3

公式：sk_{{GID,u}} = g^{{\\alpha_u}} · ∏_{{j=2}}^{{ω_max}} H(GID||j)^{{y_{{u,j}}}}

翻译（假设 u=1）：
1. alpha_u = random_zr() → elem_A
2. g = random_g1() → elem_B
3. g_alpha_u = group_exp(g, alpha_u) → elem_C
4. 对 j=2,3（ω_max=3）:
   H_j = hash_to_group("GID||j", "g1") → elem_D_j
   y_uj = random_zr() → elem_E_j
   H_pow = group_exp(H_j, y_uj) → elem_F_j
5. sk = group_mul(g_alpha_u, H_pow_j2)
6. sk = group_mul(sk, H_pow_j3)  ← 累乘

关键：循环必须展开，每个 (i,j) 组合独立调用工具。
"""


def _get_mcp_tools_description(tools: list) -> list:
    """Convert MCP tools to OpenAI function calling tool format."""
    openai_tools = []
    for tool in tools:
        openai_tools.append({
            "type": "function",
            "function": {
                "name": tool["name"],
                "description": tool.get("description", ""),
                "parameters": tool.get("inputSchema", {"type": "object", "properties": {}}),
            },
        })
    return openai_tools


class CryptoAnalysisAgent:

    def __init__(self, session_id: str):
        self.session_id = session_id
        self.client = AsyncOpenAI(
            api_key=settings.ANTHROPIC_API_KEY,
            base_url=settings.ANTHROPIC_BASE_URL,
        )
        self.model = settings.ANTHROPIC_MODEL
        self.mcp_client = MCPClient()

    async def run(self, phases: list[ExtractedPhase]) -> AsyncGenerator[dict, None]:
        await self.mcp_client.start()

        try:
            # Get available tools from MCP server
            mcp_tools = await self.mcp_client.list_tools()
            openai_tools = _get_mcp_tools_description(mcp_tools)

            # Filter out timing tools from LLM (agent handles timing directly)
            llm_tools = [t for t in openai_tools
                         if t["function"]["name"] not in ("get_timing", "reset_timing")]

            generated_summary = ""
            all_timings = {}
            pairing_id = None  # Track pairing_id from init_pairing
            timing_initialized = False
            elem_registry = ElementRegistry()  # Structured cross-phase element tracking

            # Discover parameters from all phases before starting
            scheme_params = discover_parameters(phases)
            if scheme_params:
                print(f"[AGENT] Discovered parameters: {scheme_params}")

            for i, phase in enumerate(phases):
                phase_label = f"({phase.number}) {phase.name}" if phase.number else phase.name
                print(f"[AGENT] Starting phase {i+1}/{len(phases)}: {phase_label} "
                      f"({len(phase.formulas)} formulas, {len(phase.content)} chars)")
                yield _event("status", {
                    "step": "phase",
                    "phase_index": i,
                    "phase_total": len(phases),
                    "message": f"正在处理: {phase_label}",
                })

                # Build message for this single phase (with cross-phase context)
                user_message = self._build_phase_message(
                    phase, i, len(phases), pairing_id, elem_registry, scheme_params
                )

                # Run LLM agent loop for this phase
                phase_summary = ""
                phase_tool_count = 0
                pending_tool_name = None
                pending_tool_args = {}
                async for evt in self._run_phase_loop(
                    llm_tools, user_message, phase_label
                ):
                    # Track pairing_id from tool results
                    if evt["event"] == "tool_result" and pairing_id is None:
                        result_str = evt["data"].get("result", "")
                        if "pairing_id" in result_str:
                            try:
                                result_obj = json.loads(result_str)
                                if isinstance(result_obj, str) and "pairing_id" in result_obj:
                                    pairing_id = result_obj.split("pairing_id: ")[1].strip()
                                elif isinstance(result_obj, dict) and "pairing_id" in result_obj:
                                    pairing_id = result_obj["pairing_id"]
                            except (json.JSONDecodeError, IndexError, KeyError):
                                if "pairing_id:" in result_str:
                                    pairing_id = result_str.split("pairing_id:")[1].strip().split()[0].rstrip('."\'')
                            if pairing_id:
                                print(f"[AGENT] Extracted pairing_id: {pairing_id}")
                            else:
                                print(f"[AGENT] WARNING: result contains 'pairing_id' but extraction failed: {result_str[:200]}")
                            # Reset timing once we have pairing_id
                            if pairing_id and not timing_initialized:
                                try:
                                    await self.mcp_client.call_tool("reset_timing", {"pairing_id": pairing_id})
                                except Exception:
                                    pass
                                timing_initialized = True

                    # Track tool call arguments for registry
                    if evt["event"] == "tool_call":
                        phase_tool_count += 1
                        pending_tool_name = evt["data"]["tool_name"]
                        pending_tool_args = evt["data"]["arguments"]

                    # Record tool results into element registry
                    if evt["event"] == "tool_result":
                        elem_registry.record(
                            evt["data"]["tool_name"],
                            pending_tool_args if evt["data"]["tool_name"] == pending_tool_name else {},
                            evt["data"]["result"],
                            phase_label,
                        )

                    if evt["event"] == "analysis_text":
                        phase_summary += evt["data"]["text"]
                    yield evt
                generated_summary += phase_summary

                print(f"[AGENT] Phase {phase_label} completed: "
                      f"{phase_tool_count} tool calls, {len(elem_registry._elements)} elements tracked, "
                      f"pairing_id={pairing_id}")

                # Get timing for this phase (requires pairing_id)
                timing_result = {}
                if pairing_id:
                    # Get timing BEFORE reset (captures this phase's operations)
                    try:
                        result = await self.mcp_client.call_tool("get_timing", {"pairing_id": pairing_id})
                        if isinstance(result, dict):
                            timing_result = result
                    except Exception:
                        pass
                    # Reset timing for next phase
                    try:
                        await self.mcp_client.call_tool("reset_timing", {"pairing_id": pairing_id})
                    except Exception:
                        pass

                all_timings[phase_label] = timing_result
                print(f"[AGENT] Phase {phase_label} timing: {timing_result}")
                yield _event("phase_timing", {
                    "phase_number": phase.number,
                    "phase_name": phase.name,
                    "timing": timing_result,
                })

            # Save to session
            yield _event("status", {"step": "complete", "message": "分析完成"})

            session = await SessionManager.get_session(self.session_id)
            content = session.get("content", {})
            content["phases"] = [
                {"number": p.number, "name": p.name, "content": p.content}
                for p in phases
            ]
            content["summary"] = generated_summary
            content["timings"] = all_timings

            title = f"方案分析 · {phases[0].name}" if phases else "方案分析"
            await SessionManager.update_session(self.session_id, content, title=title)

            yield _event("done", {"session_id": self.session_id})

        finally:
            await self.mcp_client.stop()

    async def _run_phase_loop(
        self, openai_tools: list, user_message: str, phase_label: str
    ) -> AsyncGenerator[dict, None]:
        """Run the LLM agent loop for a single phase. Yields events.

        If the LLM responds with text only (no tool calls), retries once
        with a stronger instruction to use tools.
        """
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_message},
        ]

        max_retries = 2  # Initial attempt + 1 retry if no tools used
        attempt = 0
        total_tool_calls = 0

        while attempt < max_retries:
            attempt += 1
            response = await self.client.chat.completions.create(
                model=self.model,
                max_tokens=8192,
                temperature=0,
                tools=openai_tools,
                messages=messages,
            )

            choice = response.choices[0]
            message = choice.message

            tc_count = len(message.tool_calls) if message.tool_calls else 0
            text_len = len(message.content) if message.content else 0
            print(f"[AGENT] LLM response: {tc_count} tool_calls, {text_len} chars text, "
                  f"attempt={attempt}, total_tools={total_tool_calls}")

            if message.content:
                yield _event("analysis_text", {"text": message.content})

            if not message.tool_calls:
                # LLM responded with text only — no tool calls
                print(f"[AGENT] No tool calls from LLM for phase {phase_label}")
                if total_tool_calls == 0 and attempt < max_retries:
                    # Retry with stronger instruction
                    yield _event("analysis_text", {
                        "text": "\n\n⚠️ 检测到未调用任何工具。正在重试...\n\n"
                    })
                    messages.append(message.model_dump())
                    messages.append({
                        "role": "user",
                        "content": (
                            "你没有调用任何 MCP 工具。你的任务是把 LaTeX 公式翻译成工具调用，不是做文字分析。\n\n"
                            "请立即开始调用工具。第一步：init_pairing(\"a\")。\n"
                            "然后对每个公式中的数学运算，逐一调用对应的工具。\n"
                            "不要做任何分析或解释，直接调用工具。"
                        ),
                    })
                    continue
                break

            # Track that we made tool calls
            total_tool_calls += len(message.tool_calls)
            messages.append(message.model_dump())

            for tool_call in message.tool_calls:
                tool_name = tool_call.function.name
                try:
                    tool_args = json.loads(tool_call.function.arguments)
                except json.JSONDecodeError:
                    tool_args = {}

                yield _event("tool_call", {
                    "tool_name": tool_name,
                    "arguments": tool_args,
                })

                try:
                    result = await self.mcp_client.call_tool(tool_name, tool_args)
                    result_text = json.dumps(result, ensure_ascii=False) if not isinstance(result, str) else result
                except Exception as e:
                    result_text = f"Error: {str(e)}"

                yield _event("tool_result", {
                    "tool_name": tool_name,
                    "result": result_text,
                })

                messages.append({
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": result_text,
                })

    def _build_phase_message(
        self, phase: ExtractedPhase, index: int, total: int,
        pairing_id: str | None = None, elem_registry: ElementRegistry | None = None,
        scheme_params: dict[str, int] | None = None,
    ) -> str:
        """Build LLM message for a single phase with structured cross-phase context."""
        label = f"({phase.number}) {phase.name}" if phase.number else phase.name
        lines = [
            f"任务：将以下 LaTeX 阶段中的公式翻译为 MCP 工具调用（第 {index + 1}/{total} 个阶段）。\n",
            f"### {label}\n",
            f"以下是从论文中提取的该阶段完整内容（包含自然语言描述和公式）：\n",
            f"```latex\n{phase.content}\n```\n",
        ]

        # Inject parameter table (always shown so LLM knows concrete values)
        if scheme_params:
            param_table = format_param_table(scheme_params)
            lines.append(
                f"\n### 方案参数（所有循环用这些值展开）：\n"
                f"{param_table}\n"
                f"\n当看到 [n] → {{1,...,n}}，[ℓ] → {{1,...,ℓ}}，u ∈ U → 选 u=1，\n"
                f"j ∈ {{2,...,ω_max}} → j=2,3,...\n"
            )

        if pairing_id:
            lines.append(f"配对群已初始化，pairing_id: {pairing_id}，请直接使用此 ID。\n")
        else:
            lines.append("请先调用 init_pairing 初始化配对群（推荐 curve_type: a）。\n")

        # Add structured cross-phase element registry
        if elem_registry and elem_registry._elements:
            registry_table = elem_registry.format_for_prompt()
            lines.append(
                "\n### 可用的元素引用（之前阶段已创建，可直接使用）：\n"
                f"{registry_table}\n"
                "\n如果当前公式引用了之前的结果（如 g^α），直接使用表中的 elem_N 引用。\n"
            )

        # Closing instruction
        lines.append(
            "\n⚠️ 翻译规则：\n"
            "1. 仔细阅读 LaTeX 文本，逐句理解自然语言描述和公式\n"
            "2. 只翻译该文本中明确写出的公式，不要添加额外内容\n"
            "3. 循环结构（\\{...\\}_{i∈[ℓ]}）必须用上面的参数值展开，每个 (i,j) 独立调用工具\n"
            "4. 每个数学运算（^, ·, e(), H(), ∏）对应一个 MCP 工具调用\n"
            "5. 开始翻译，不要先做分析或解释"
        )
        return "\n".join(lines)


def _event(event_type: str, data: dict) -> dict:
    return {"event": event_type, "data": data}
