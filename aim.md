# 开源项目方案：AI-Endpoint-Toolkit (AET)

**定位**：一个基于 MCP 协议的智能体环境外科医生与协议透视镜。

**愿景**：一句话接管本地 AI 编程工具链（Codex, Claude Code, VS Code/Cursor 等）的“脑机接口”，解决模型切换时的路由劫持、环境变量幽灵以及第三方 API 伪兼容问题。

## 1. 核心痛点调研与社区现状 (Background & Motivation)

在多模型混用的时代，本地 AI Agent 的配置地狱已经成为开发者最大的时间黑洞。结合社区舆论与报错日志，我们提取出以下硬核痛点：

### 1.1 客户端层：配置覆盖与环境变量幽灵

* 开发者在 Claude Code/Codex 中切换模型源时，常常需要面临多层级配置的冲突，拿Claude Code举例，全局的 `~/.claude/settings.json` 与项目级的 `.claude/settings.local.json` 之间的优先级覆盖。
* 社区中流传着大量手写的脆弱脚本，用于在 Kimi、GLM 和官方模型间切换，这些脚本通常通过强行覆写 `ANTHROPIC_BASE_URL` 或清除现有环境变量来实现路由更改。
* Codex 允许通过 `~/.codex/config.toml` 或者项目作用域下的 `.codex/config.toml` 来配置 MCP 服务器和模型端点。
* **痛点总结**：配置散落在文件（TOML/JSON）、环境变量和 IDE 缓存中。用户“以为”切到了 GLM，但由于某个幽灵环境变量的劫持，请求依然发给了 Dashscope，最终导致 `401 Unauthorized`。

### 1.2 服务端层：第三方 API 的“伪兼容”灾难

许多第三方网关自称兼容 OpenAI 协议或者某某其他协议，但在高阶 Agent 交互（特别是 Tool Calling 和 Streaming）时直接暴毙。

* **时序强校验崩溃**：严格的第三方 OpenAI 兼容提供商或本地模型在处理 Tool Calls 时，如果 `[assistant + tool_calls]` 消息没有被严格跟随 `[tool]` 响应消息（例如被其他消息打断），会直接抛出 `400 Bad Request` 协议违规错误。
* **流式输出（Streaming）碎片化**：在对接本地 LLM 或部分第三方 API 时，流式传输的函数调用参数（arguments）可能会出现 Delta 块错误截断，导致解析器报出 `EOF while parsing a value` 或 `unsupported call` 错误。
* **网关特性截断**：某些网关未能正确穿透 `anthropic-beta` 等特定请求头，导致 Claude Code 的部分实验性高级特性直接失效。

---

## 2. 整体架构与理论模型 (Architecture)

为了严谨地解决配置覆盖问题，我们首先要在 Sub-Agent 1 中建立一个配置状态的拓扑模型。配置的最终有效值 $C_{eff}$ 可以表示为不同优先级状态空间的并集覆写：

$$C_{eff} = \left( C_{env} \oplus C_{workspace} \oplus C_{global} \right) \times M_{provider}$$

其中 $\oplus$ 表示高优先级覆盖低优先级的运算符，$M_{provider}$ 是特定模型供应商的特征矩阵（包含其特定的 URL 路径结构、Header 要求等）。

项目由一个主控 MCP Server 和两个核心 Sub-Agent 构成。

---

## 3. Sub-Agent 1: 客户端环境与路由配置器 (Config-Surgeon)

**核心职责**：接管本地配置乱象。当你对 Agent 说“把我的 Claude Code 切到 Z.AI 的 GLM 模型，Key 是 XXX”时，它能瞬间理清 $C_{eff}$ 并完成无损修改。（这里Claude Code和Z.AI 的 GLM 模型都是举例，实际可以是任何AI工具和模型，比如Codex和kimi）

### 核心功能需求：

* **多维度配置扫描图谱**：
* 扫描目标：`.bashrc`/`.zshrc` 中的幽灵环境变量（如 `ANTHROPIC_BASE_URL`）。
* 扫描目标：Claude Code 的各级 `settings.json` 文件。
* 扫描目标：Codex 的各级 `config.toml` 文件。


* **一键环境外科手术 (Switch Provider)**：
* **操作动作**：自动将提供的 `base_url`、`api_key` 和 `model` 注入到正确的层级。
* **冲突抑制**：如果发现环境变量中有冲突的旧 Key，通过 MCP 协议向终端返回警告，甚至提供一键注释掉 `.zshrc` 中冲突行的能力。
* **安全回滚**：所有修改前自动生成 `.bak.timestamp` 备份快照。


* **MCP 工具暴露**：
* `scan_active_routes()`: 返回当前所有 AI 编程工具实际指向的端点树状图。
* `switch_endpoint(target_tool, provider, api_key, base_url, model)`: 执行核心切换逻辑。



---

## 4. Sub-Agent 2: 服务端协议透视镜 (Protocol-Inspector)

**核心职责**：在 Sub-Agent 1 完成切换前（或用户主动排障时），向目标 `base_url` 发射一组精心设计的“极限测试用例”，诊断其是否具备真实的 Agent 驱动能力。

### 核心功能需求：

* **握手与 Schema 保真度测试**：
* 发送带有复杂 JSON Schema 的请求，验证第三方网关是否会吞掉描述字段或强行改变数据类型。
* 验证网关是否支持并转发了诸如 `anthropic-version` 等必需的请求头。


* **Tool-Calling 压力测试**：
* **时序攻击测试**：模拟发送带有中断信息的 Tool Call 序列，侦测服务端是否会像某些严格网关一样抛出协议违规错误。
* **并发调用测试**：发送 Parallel Tool Calls，检查服务端返回的 `tool_call_id` 是否错乱。


* **Streaming Delta 鲁棒性校验**：
* 请求服务端以流式输出一段极长的代码片段作为函数参数。
* 拦截并解析流，检测是否会出现 Delta 碎片化截断导致 JSON 解析失败的底层 Bug。


* **MCP 工具暴露**：
* `run_protocol_audit(base_url, api_key, protocol_type)`: 运行全套协议审计，返回一份红绿灯测试报告（HTML/Markdown 格式）。



---

## 5. MCP 桥接与执行流 (The Execution Flow)

通过将该工具打包为 MCP Server，它能够完美融入现有生态。VS Code 可以通过安装扩展并在工作区配置文件 `mcp.json` 中配置服务器参数来集成 MCP。Codex 用户可以通过 CLI 命令（如 `codex mcp add <server-name> -- <stdio server-command>`）将其添加为 stdio 服务器。JetBrains IDE 用户也可以在设置菜单中手动添加 MCP 服务器连接。

**完整的用户 User Story 交互链路**：

1. **触发**：用户在 Claude Code 或 Cursor Chat 中输入：“我的 Codex 连不上第三方 OpenAI 接口了，帮我查查。”
2. **路由诊断**：大模型调用本项目的 `scan_active_routes()` 工具，发现本地 `OPENAI_API_BASE` 指向了错误的旧网关。
3. **协议体检**：大模型建议更换，用户给出新的中转 API。大模型调用 `run_protocol_audit()`，Sub-Agent 2 报告该 API 的 Streaming Tool Calls 存在碎片化风险（警告用户可能会遇到参数解析 EOF 错误）。
4. **实施修复**：用户确认后，大模型调用 `switch_endpoint()`，Sub-Agent 1 自动备份 `~/.codex/config.toml`，写入新配置，并建议用户在终端执行 `unset OPENAI_API_BASE`。

