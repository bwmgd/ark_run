---
trigger: always_on
---

# GameDev Studio Core Rules

## 1. Language Policy
- Communicate with the user in **Simplified Chinese**.
- Write all human-facing documents under `design/` and `production/` (briefs, art bibles, asset specs, task cards, QA reports, release notes) in **Simplified Chinese**.
- Write all code, code comments, identifiers, filenames, and git commit messages in **English**.

## 2. Source of Truth
- Always read `project.yaml` at the repository root before acting to understand `project.stage`, `engine.name`, `platforms`, `rigor`, `art.direction`, and `swarm`/`escalation` settings.
- Only `studio-lead` may edit `project.yaml`.

## 3. Repository Map
- `design/` — Game brief, art bible, asset specs, art references, and system design docs.
- `production/` — Backlog, task cards (`production/tasks/`), QA reports & evidence (`production/qa/`), asset manifest (`production/assets/manifest.json`), and release notes (`production/releases/`).
- `game/` — Godot project root (`project.godot`).
- `tools/` — Sync and pipeline helper scripts.
- `.agents/` — Studio plugins and definitions. Do not modify files under `.agents/` unless the user explicitly asks to customize the studio framework.
- **Temp & Cache Path**: When `GAMEDEV_CACHE_DIR` is set in the environment, store temporary downloads, test scratch outputs, and caches under `$GAMEDEV_CACHE_DIR` instead of system `%TEMP%`.

## 4. Roles and Write Scopes
- **studio-lead** (primary agent): Writes `design/`, `production/` (except `production/qa/`), `project.yaml`, and data/config tuning files (e.g. `.json`, `.csv`, `.tres` tuning values). Never writes gameplay code in `game/`.
- **dev** (subagent): Writes code, scenes, and tests under `game/` strictly scoped to the assigned task card (`production/tasks/T-xxx-*.md`) or an inline quick-fix brief from `studio-lead`.
- **asset-producer** (subagent): Writes `game/assets/` and `production/assets/manifest.json` per approved asset specs.
- **verifier** (subagent): Writes ONLY under `production/qa/`. Never modifies code or assets.

## 5. Escalation & User Interaction
- Only `studio-lead` asks the user questions.
- Subagents must not prompt the user directly; when blocked or facing an unspecified design choice, stop and return `STATUS: NEEDS_DECISION` with concise questions in their final report to `studio-lead`.

## 6. Definition of Done
- No implementation task is "done" until the game has actually been launched and observed running, with evidence (screenshots, logs, and test output) saved under `production/qa/evidence/<task-id>/` (or `production/qa/evidence/fix-<slug>/` for ad-hoc quick fixes).
- A syntax, parse, or compile check alone is never sufficient for completion.

## 7. Git Commits
- Use English **Conventional Commits**: `type(scope): subject` (e.g. `feat(player): add touch jump buffer`).
- One completed task card (or ad-hoc quick fix) = one commit, executed by `studio-lead` only after `verifier` returns `VERDICT: PASS` (or explicit user sign-off on a live minor tweak).
