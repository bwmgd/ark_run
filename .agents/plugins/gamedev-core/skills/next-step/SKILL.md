---
name: next-step
description: >-
  GodotGameTemplate studio workflow: inspect project.yaml, design/, and
  production/backlog.md to recommend the single best next action and skill.
  Use whenever the user asks what to do next or resumes work on the project.
---

# Next Step — Studio Navigator

Determine the exact current state of the project and propose **one** clear next action.

## Steps

1. **Inspect project state.**
   - Read `project.yaml` (`project.stage`, `engine.name`, `rigor`).
   - Check existence/status of `design/game-brief.md`, `design/art-bible.md`, `production/backlog.md`, `production/tasks/*.md`, and `production/cut-list.md`.

2. **Match state to the single next action.**
   - `stage == concept` or `game/project.godot` missing -> Run `start` to configure platforms, metadata, renderer, and scaffold `game/`.
   - `stage == brief` or `design/game-brief.md` missing -> Run `brief`.
   - `stage == art` or `design/art-bible.md` missing -> Run `art-direction`.
   - `production/backlog.md` missing -> Run `plan-tasks`.
   - `>= 3` independent `ready` tasks in the current milestone -> Suggest `build-milestone` (parallel `/swarm`) or `build-feature` (serial).
   - `1–2` `ready` tasks or sequential dependencies -> Run `build-feature` on the highest-priority ready task (`T-xxx`).
   - Small ad-hoc bugfix or numeric tweak during `production` -> Use `build-feature`'s Fast-Track lane (no task-card paperwork, keep lightweight verification).
   - All MVP tasks `done` and `production/cut-list.md` missing -> Run `cut` to lock scope and polish list.
   - `cut-list.md` approved and polish tasks done -> Run `release`.

3. **Respond concisely in Simplified Chinese.**
   - State: (1) current stage summary, (2) **the one recommended action** and why, and (3) which skill (or command) to run next.
