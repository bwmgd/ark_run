# gamedev-core

工作室核心插件，提供 4 个核心角色（`studio-lead`、`dev`、`asset-producer`、`verifier`）、全局规则、工作流 Skills 与生命周期 Hooks。

## 包含内容

- **Rules**：`rules/core.md`（全局语言、目录边界、完成定义与提交规范）、`rules/docs.md`（设计/生产文档规范）
- **Agents**：
  - `studio-lead`（主 Agent：`mainAgent: true`）
  - `dev`（代码执行者：`model: inherit`）
  - `asset-producer`（资源生产：`model: flash`，优先接入 `gflow` MCP 负责 2D 资产、角色一致性、2K 放大、旁白及经批准的视频片段，并保留 `image-generator` / `gemini-api` 降级通道）
  - `verifier`（独立验收与评审：`model: inherit`，无 `edit_file` 权限）
- **Skills**：10 个工作室核心工作流 Skills：
  - 立项与规划：`start`、`brief`、`art-direction`、`plan-tasks`、`asset-spec`
  - 执行与导航：`build-feature`、`build-milestone`、`next-step`
  - 收尾与发版：`cut`、`release`
- **Hooks**：
  - `gamedev-session-context`（`SessionStart` -> `hooks/session_context.py`：注入 `project.yaml` 当前阶段/引擎/强度摘要）
  - 配合仓库根目录 `.githooks/commit-msg`（`commit_msg_check.py`）校验英文 Conventional Commits。

## 运行时约束与设计依据

> 精简保留对模板结构长期有效的 Antigravity 运行时约束：

1. **自定义 Agent 工具白名单与权限隔离**：`verifier` 不配置 `edit_file`，保证工具级只读代码边界；`swarm` 不可写入静态 `tools:`（需由用户输入 `/swarm` 动态注入协调器工具）。
2. **Skills 布局约束**：Agent Frontmatter 的 `skills:` 仅解析 `agents/` 下的私有子目录且始终继承全局 Skills，因此技能统一采用标准 `plugins/<name>/skills/` 目录布局。
3. **MCP 工具继承**：已启用的 MCP 工具（含懒加载 `call_mcp_tool`、`list_resources`、`read_resource`）会被子 Agent 自动继承，无需重复写入 `tools:`。
4. **`PreToolUse` Hook 中性放行**：不打印任何标准输出直接 `return 0` 才算中性放行；打印 `{}` 会被运行时视为空原因拒绝调用。
5. **工作区插件按项目启停**：如需在特定项目中停用某个工作区插件，可在对应 `plugin.json` 中设置 `"disabled": true` 并随仓库提交。
