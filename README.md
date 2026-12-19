# GodotGameTemplate

面向 Antigravity 的 Godot 4 游戏开发工作室模板。

- **Godot 4.x（GDScript）**：多平台游戏开发模板（支持 Android / iOS / Web / Windows / macOS 及按需微信 / 抖音小游戏），画幅方向、渲染器（`compatibility` / `mobile` / `forward_plus`）与美术风格均在立项阶段自由选择，在 `Platform` 自动加载层统一隔离平台差异。

## 前置要求

- **通用**：Python 3.10+（macOS 用户请确保 `python` 命令在 `PATH` 中可用，例如为 `python3` 建立软链接/别名，以便 Git 与插件 Hooks 正常执行）、Git
- **Git 提交校验 Hook**：克隆本仓库后建议执行一次 `git config core.hooksPath .githooks`（`start` 流程也会自动配置），强制校验英文 Conventional Commits 格式。
- **Godot 路线**：Godot 4.x（推荐 **标准版，不带 `_mono_`**；导出 Web / 小游戏时必须使用标准版，`.NET` 版不包含 Web 导出模板），需安装与 `godot --version` 完全匹配的导出模板；若目标包含 Android 需配置 Android SDK 与 JDK 17；若目标包含微信/抖音小游戏，需按需接入匹配版本的 `AnranS/godot_for_minigame` 导出插件及对应开发者工具 CLI（详见 `godot-minigame-pipeline` 技能，勿将微信安装目录直接加入 `PATH`）。
- **美术/音频增强（可选）**：若已配置 `gflow` MCP，`asset-producer` 会自动优先使用它进行 2D 资产生成、角色一致性维护、2K 放大、旁白合成以及经确认后的视频预告生成（未配置时自动降级为内置 `image-generator` 与 `gemini-api-cli`）

## 使用方式

1. 在 Antigravity 中打开本模板仓库（建议先克隆为你的游戏项目仓库）。
2. 在界面右上角的 **Agent 选择器** 中选择 **`studio-lead`** 作为主 Agent。
3. 直接对 `studio-lead` 说：**"开始新项目"**，按一问一答的引导完成立项（玩法想法、目标平台、画幅与渲染器、强度档位、项目元数据、Brief、美术方向、任务拆解）。
4. （可选）随时运行 `python .agents/plugins/gamedev-godot/skills/godot-android-pipeline/scripts/android_preflight.py` 自动按 `project.yaml` 体检本机 Godot 与目标平台导出环境。

## 执行模式

- **单功能开发（日常）**：`build-feature`（`studio-lead` 调度 `dev`、`asset-producer`、`verifier` 串行/小规模并行完成单张任务卡）。
- **里程碑并行**：`build-milestone`（当存在 3 张以上文件互不冲突的就绪任务卡时，使用 Antigravity `/swarm` 并行推进并做跨模型验收）。
- **疑难 Bug / 时序与物理难题**：主 Agent 建议时由你手动触发 `/boost`。
- **跨天大型重构或引擎迁移**：主 Agent 建议时由你手动触发 `/teamwork`。

## 同步上游知识库

`gamedev-knowledge` 与 `gamedev-godot` 中的上游领域知识裁剪同步自 `awesome-gamedev-agent-skills`：

```bash
python tools/sync_gamedev_skills.py            # 按 tools/gamedev-skills.lock.json 锁定的版本同步
python tools/sync_gamedev_skills.py --dry-run  # 仅下载校验，不修改工作区
python tools/sync_gamedev_skills.py --ref v3.0.1
```

## 致谢与许可

- 工作流与分工思路参考 [Claude-Code-Game-Studios](https://github.com/donchitos/claude-code-game-studios)（MIT）。
- 引擎与游戏开发领域知识 Skills 裁剪自 [awesome-gamedev-agent-skills](https://github.com/gamedev-skills/awesome-gamedev-agent-skills)（Apache-2.0）。
- 发行级游戏 UI 单锚点视觉设计与去“AI 味”规范适配自 [game-ux-ui-skill](https://github.com/SillyToolValley/game-ux-ui-skill)（MIT）。
- 微信 / 抖音小游戏按需导出工具链对接 [godot_for_minigame](https://github.com/AnranS/godot_for_minigame)（MIT，未内嵌源码或二进制模板）。
- 详见 [THIRD_PARTY_NOTICES.md](./THIRD_PARTY_NOTICES.md)。
