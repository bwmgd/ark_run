---
name: start
description: >-
  GodotGameTemplate studio workflow: interactive Godot 4.x project kickoff.
  Detects current project state, asks one decision at a time (idea, platforms,
  display orientation & renderer, rigor, project metadata), writes
  project.yaml, delegates Godot scaffolding to dev, and hands off to brief.
  Use when starting a new game project or when stage is concept /
  game/project.godot is missing.
---

# Start — Studio Kickoff (Godot 4.x)

Guide the user through setting up a new Godot 4.x GDScript game project in `GodotGameTemplate`, one decision at a time.

## Steps

1. **Detect current state.**
   - Read `project.yaml` and check `game/project.godot`.
   - If `project.stage` is not `concept` or `game/project.godot` already exists, ask the user via `ask_question` whether to keep the existing configuration (and jump to `next-step`) or reconfigure from scratch.

2. **Collect decisions one at a time** (use `ask_question` for discrete choices; put the recommended option first; ask one question per turn or per step without overwhelming the user):
   1. **Game idea**: Ask the user to describe their game idea in their own words. Keep their phrasing verbatim for `design/game-brief.md`.
   2. **Target platforms**: Choose `platforms.primary` (`android`, `windows`, `web`, `wechat`, `douyin`, `ios`, or `macos`) and optional `platforms.planned` targets.
   3. **Display orientation & renderer**:
      - Choose `display.orientation` (`portrait` or `landscape`, plus optional custom `width` / `height`; default `0` uses `720x1280` for portrait and `1280x720` for landscape).
      - Ask whether the game is `2D` or `3D` to set `engine.godot.dimension` (`2d` or `3d`) and `engine.godot.renderer` (`compatibility`, `mobile`, or `forward_plus` for desktop 3D). If `web`, `wechat`, or `douyin` is in `primary`/`planned`, force `engine.godot.renderer: compatibility`, standard Godot edition (no `_mono_`), and single-threaded Web export (`variant/thread_support=false`).
   4. **Process rigor**:
      - `light` — **(Recommended)** brief + task cards + runtime/screenshot QA (`verifier`), minimal paperwork.
      - `full` — adds per-system design docs, performance budgets, and full code review in `verifier`.
   5. **Project metadata**: Ask for `project.name` (human title + lowercase slug) and `studio_id` (reverse-DNS segment, e.g. `indie`, used for package IDs like `com.<studio_id>.<slug>`).

3. **Write `project.yaml`.**
   - Update `project.name`, `project.studio_id`, `project.stage: brief`, `engine.name: godot`, `engine.version` (`"auto"` so `scaffold.py` detects `godot --version`, or explicit `"4.x"`), `engine.godot.dimension`, `engine.godot.renderer`, `display.*`, `platforms.*`, and `rigor`. Leave `art.direction: ""` to be decided freely during `art-direction`.

4. **Configure Git hooks (if available).**
   - Check if `.githooks/` exists; if so, run `git config core.hooksPath .githooks`.

5. **Delegate initial Godot scaffolding.**
   - Invoke `dev` (`TypeName: "dev"`) instructing it to read `project.yaml` and execute the `godot-setup` skill (`python .agents/plugins/gamedev-godot/skills/godot-setup/scripts/scaffold.py`, no hardcoded orientation override) to initialize `game/`.

6. **Verify & Hand Off.**
   - Re-read `project.yaml` to verify `stage: brief` and valid YAML values, and confirm `game/project.godot` and skeleton files exist.
   - Recommend running the `brief` skill next.
