---
name: plan-tasks
description: >-
  GodotGameTemplate studio workflow: decompose the approved brief and art bible
  into production/backlog.md and concrete task cards under production/tasks/.
  Marks swarm-eligible independent tasks with disjoint file ownership and acts
  as the mandatory user approval gate before execution begins.
---

# Plan Tasks — Backlog & Task Cards (Execution Gate)

Break the approved design into executable, verifiable task cards before invoking `dev`.

## Steps

1. **Read design inputs.**
   - Read `project.yaml`, `design/game-brief.md`, and `design/art-bible.md`.
   - Inspect existing files in `game/` to avoid file-ownership collisions.

2. **Design milestones & task breakdown.**
   - Group MVP features (`F-01`, `F-02`, ...) into milestones (`M1` = first playable core loop, `M2` = content/UI/polish).
   - Keep each task card small enough for one focused `dev` run and one verifiable test/screenshot pass.
   - Explicitly partition **允许修改的文件** so parallelizable tasks have **disjoint file ownership**; shared engine files (`project.godot`, `export_presets.cfg`, autoloads, input maps) must belong to a single setup/integration task and never to parallel swarm workers.
   - **UI / HUD / Menu task cards**: Must reference the approved UI single anchor (`design/art-refs/ui/...`), list the licensed UI font asset (`A-font-*` in `所需资源`, never engine default fallback), and define **multi-state screenshot acceptance criteria** (e.g., `title`, `hud`, `pause`, `gameover`, plus stressed states) verified against `game-ux-ui-design` (`references/game-ui-tells.md`).

3. **Write `production/backlog.md` and task cards.**
   - Use [backlog.template.md](./resources/backlog.template.md) for `production/backlog.md`.
   - Write each task card to `production/tasks/T-xxx-<slug>.md` using [task-card.template.md](./resources/task-card.template.md) in **Simplified Chinese**.
   - Mark `可并行(Swarm)` = `是` only for tasks with zero shared-file overlap and no unresolved dependencies.

4. **User approval gate.**
   - Present the milestone plan, task list, and swarm-parallel candidates to the user.
   - **Do NOT start `build-feature` or `build-milestone` until the user explicitly confirms the backlog.**
   - Upon confirmation:
     - Update `project.yaml` `project.stage: planned`.
     - Create one clean baseline commit (`chore(init): commit kickoff brief, art bible and backlog`) staging `project.yaml`, `game/` scaffold, `design/`, `production/backlog.md`, and `production/tasks/` so the first `build-feature` commit (`T-001`) contains only `T-001` changes.

## Verification
- Confirm `production/backlog.md` and all `T-xxx-*.md` task cards exist, every card lists `允许修改的文件` and testable `验收标准`, `project.yaml` shows `stage: planned`, and `git status` is clean after the baseline commit.
