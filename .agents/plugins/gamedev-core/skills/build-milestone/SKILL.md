---
name: build-milestone
description: >-
  GodotGameTemplate studio workflow: coordinate parallel execution of 3+
  independent ready tasks in a milestone using Antigravity Swarm with
  cross-model verification. Prepares disjoint file ownership, worker briefs,
  and post-landing integration.
---

# Build Milestone — Parallel Swarm Execution

Run multiple independent task cards in parallel via Antigravity `/swarm`, keeping shared engine files safe and verifying across models.

## Preconditions (Check All Before Starting)
1. At least **3** `ready` task cards in the current milestone have all dependencies satisfied.
2. Their `允许修改的文件` lists are **strictly disjoint** (no two tasks touch the same file).
3. Shared engine files (`project.godot`, `export_presets.cfg`, autoload/input-map configs) are NOT assigned to any parallel task.
4. The user agrees to run the milestone in parallel (remind them that swarm consumes quota faster than single-agent runs).

## Launch Paths

Check whether the `swarm` tool is active in the current session:

- **Path A — `swarm` tool IS active** (user started `/swarm`):
  1. Read the built-in `swarm_pane` skill first.
  2. Read `swarm.worker_model` and `swarm.verifier_model` from `project.yaml`.
  3. Call `swarm` (`action: "title"`) to name the milestone swarm.
  4. For each task card, add one worker (`name: "t-xxx"`):
     - Pass `workspace: "share"` for isolated working copies.
     - Pass `model: swarm.worker_model` if non-empty.
     - Use the **Worker Brief Template** below.
  5. Instruct/pin the swarm's `@verifier` worker to read `.agents/plugins/gamedev-core/agents/verifier.md`, follow its QA evidence rules (`production/qa/`), and use `model: swarm.verifier_model` if configured in `project.yaml`.

- **Path B — `swarm` tool is NOT active** (normal `studio-lead` turn):
  1. Do **not** attempt to call `swarm` (custom agents do not mount `swarm` statically).
  2. Present the milestone's disjoint task table and output a **ready-to-copy `/swarm` prompt** for the user that includes:
     - Each `T-xxx` task card path and its exact disjoint file ownership;
     - The explicit exclusion of shared files (`project.godot`, `export_presets.cfg`, autoloads, input maps);
     - Instruction for every worker to read and follow `.agents/plugins/gamedev-core/agents/dev.md`;
     - Instruction for `@verifier` to read `.agents/plugins/gamedev-core/agents/verifier.md` and run on `swarm.verifier_model` (if set in `project.yaml`).

## Worker Brief Template
```text
Your role: read `.agents/plugins/gamedev-core/agents/dev.md` and follow all its rules.
Task card: production/tasks/T-xxx-<slug>.md
You own ONLY: <exact file paths/globs>
Do NOT touch: project.godot, export_presets.cfg, autoload/input-map settings, or any other task's files.
Done when: all acceptance criteria in the task card pass AND your self-check command output is posted on the board.
```

## Post-Landing Steps (After All Workers & Verifier Finish)
1. Run one serial `dev` integration task to merge/apply any shared-file wiring (`project.godot`, `.tscn` scene hookups, autoloads, input maps). Never edit `.tscn` scene wiring or GDScript in `studio-lead`.
2. Run one full integration verification pass via `verifier` so combined milestone evidence lives in `production/qa/evidence/M<n>/`.
3. Update task cards and `production/backlog.md` to `done`, and create **one Conventional Commit per completed task card**.
4. Report milestone results to the user in Simplified Chinese and kill finished swarm workers (if running as coordinator).
