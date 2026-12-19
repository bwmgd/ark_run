---
name: build-feature
description: >-
  GodotGameTemplate studio workflow: implement and verify one ready task card
  end-to-end. Orchestrates asset-producer (if needed), dev, and verifier in a
  review loop with automatic model escalation and commits only after PASS with
  runtime evidence. Use for everyday single-feature development.
---

# Build Feature — Single-Task Execution Loop

Execute one `ready` task card from `production/tasks/` through `dev` and `verifier`, then commit upon passing.

## Steps

1. **Select a ready task card.**
   - Read `project.yaml` (`rigor`, `escalation.pro_after_rejections`, `escalation.boost_after_rejections`, `project.stage`).
   - Pick the next `ready` task card (`production/tasks/T-xxx-*.md`) whose dependencies are `done`.
   - Set its status to `in-progress` (and update `production/backlog.md`).

2. **Produce missing assets in parallel (if needed).**
   - Check the task card's `所需资源` against `production/assets/manifest.json` and the asset spec's `产出路线` / `负责角色`.
   - Invoke `asset-producer` (`TypeName: "asset-producer"`) ONLY for missing assets owned by `asset-producer` (`generated`, `opensource`/`cc0`, or static `.svg` files) in parallel with or prior to `dev`.
   - Runtime `vector-code` visuals (Godot `Polygon2D`/`Line2D`/`StyleBoxFlat`/shaders or procedural synth audio) are implemented directly by `dev` inside the task card without calling `asset-producer`.

3. **Delegate implementation to `dev`.**
   - Invoke `dev` (`TypeName: "dev"`, `Model: "inherit"`) with the task-card path and clear instruction to implement only the task card's scope and run its self-check.
   - If `dev` returns `STATUS: NEEDS_DECISION`, check `design/game-brief.md` and `design/art-bible.md`. Answer `dev` via `send_message` using its `conversationId`; only ask the user if the choice affects player experience or scope.
   - If `dev` returns `STATUS: BLOCKED`, resolve the missing dependency or inform the user.

4. **Verify independently with `verifier`.**
   - Once `dev` returns `STATUS: DONE`, update the task card status to `review`.
   - Invoke `verifier` (`TypeName: "verifier"`, `Model: "inherit"`) passing: task-card path, `dev` report (`CHANGED`, `HOW_TO_RUN`, `SELF_CHECK`), `rigor`, and the current review round `r<n>`.
   - For UI/HUD/menu/overlay tasks, also pass the UI single-anchor path (`design/art-refs/ui/...`) from `design/art-bible.md` or the task card so `verifier` compares multi-state screenshots side-by-side against the anchor and `game-ui-tells.md`.

5. **Handle the verdict.**
   - **If `VERDICT: FAIL`**:
     - Increment `尝试次数` on the task card.
     - If `attempts < escalation.pro_after_rejections`: send the verifier's `REPORT` and `FINDINGS` to the **same** `dev` conversation via `send_message` to fix and re-run self-check, then re-verify with `verifier`.
     - If `attempts == escalation.pro_after_rejections`: spawn a **fresh** `dev` subagent with `Model: "pro"` and pass the task card + verifier report.
     - If `attempts >= escalation.boost_after_rejections`: stop the loop, report the blockers to the user in Simplified Chinese, and recommend running `/boost`.
   - **If `VERDICT: ESCALATE`**:
     - Review the issue with the user before retrying.
   - **If `VERDICT: PASS`**:
     - Verify that screenshot/log evidence files actually exist under `production/qa/evidence/<task-id>/` and that `production/qa/<task-id>-r<n>.md` exists.
     - Update task status to `done`, update `production/backlog.md`, and set `project.yaml` `project.stage: production` (if still `planned`).
     - Stage and commit with English Conventional Commits (`type(scope): subject`, one task card per commit).

6. **Report to user.**
   - Summarize in Simplified Chinese: task ID and commit hash, what changed, QA report and evidence paths, and what the user should manually playtest.

## Fast-Track: Ad-Hoc Quick Fixes (No Task Card Required)

When the user asks for a small mid-project adjustment, route it by change radius (skipping task-card paperwork without skipping verification):

- **Tier 0 — Pure numeric / config tuning** (`.json` / `.csv` / `.tres` values only): `studio-lead` edits directly, runs a quick check, and commits `chore(balance): <subject>` or `fix(tuning): <subject>`.
- **Tier 1 — Small bugfix / UI micro-tweak** (no new feature, `<= 3` files, no architecture or state-machine change):
  - Skip creating `production/tasks/T-xxx-*.md` and editing `production/backlog.md`.
  - `studio-lead` sends a concise inline fix brief (`SCOPE`, `ALLOWED_FILES`, `EXPECTED_BEHAVIOR`, `CHECK`) directly to `dev` (preserving `studio-lead`'s no-gameplay-code boundary).
  - Verify lightly via `verifier` (affected `test_runner.gd` / `--filter=` + screenshot/log saved under `production/qa/evidence/fix-<slug>/`), unless the user explicitly inspects a minor visual tweak live and waives screenshot capture.
  - Commit as `fix(<scope>): <subject>`.
- **Tier 2 — New feature, `> 3` files, or core gameplay/architecture change**: do **not** use Fast-Track. Add a normal `T-xxx` task card to `production/backlog.md` (or defer to Post-MVP) and follow the full `build-feature` loop above.
