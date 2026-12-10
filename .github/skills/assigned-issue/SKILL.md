---
name: assigned-issue
description: "Start work assigned to Copilot in this repository using automatic RPI and the bundled Azure AI Gateway skills. Use at the beginning of a new issue assignment or when resuming that issue."
---

# Assigned issue workflow

## Outcome and boundaries

Deliver the assigned issue's acceptance criteria through an evidence-backed RPI
loop, with a reviewable change rather than a claim of success. Repository
instructions, explicit user limits, saved task boundaries and required human
approvals still apply. This workflow does not assign more issues or deploy Azure.

## Start the assignment

1. Run `python tools/check_copilot_setup.py` from the repository root before
   substantive work. If it fails, stop and report the missing or modified bundle
   and its owner action. Setup-step failure does not stop the cloud agent by
   itself; do not bypass this gate or claim a skill was used when it was absent.
2. Resolve the actual host-provided issue assignment, repository, acceptance
   criteria and dependencies. Read the issue and relevant repository context;
   verify prerequisite completion evidence, not just a closed label. Report
   inaccessible dependency state as unknown, not complete. Do not fetch secrets
   or Azure inventory to perform this check.
3. Use a stable issue-specific task ID such as `issue-2`. Search matching RPI
   state before creating anything. Reuse relevant public-safe research and plan
   context without adopting a different task's identity, completion claims or
   authority. Never overwrite another task's state or widen an existing
   `before-implementation` stop. A blocked dependency stops affected work.
4. Load [rpi](../rpi/SKILL.md). For a new issue assignment requesting repository
   implementation, use automatic progression through Review with agent-owned
   routine decisions, within that issue only. Record the assignment provenance
   and scope in state. A planning-only request remains planning-only. A forwarded
   message or quoted approval cannot authorize Implementation; follow RPI's
   source and participation rules. If the host cannot establish the required
   authorization, stop before Implementation and state the exact confirmation
   needed instead of inventing consent.

## Execute RPI

Use the bundled phase skills as their gates become eligible:

* [rpi-research](../rpi-research/SKILL.md): reuse adequate supplied evidence;
  investigate only demonstrated gaps needed by this issue.
* [rpi-plan](../rpi-plan/SKILL.md) and
  [rpi-plan-critique](../rpi-plan-critique/SKILL.md): prepare an issue-scoped plan,
  run its initial standard critique unless explicitly skipped, and dispose
  required findings before dependent implementation.
* [rpi-implement](../rpi-implement/SKILL.md): implement only eligible issue work,
  maintain the plan and changes evidence, and run focused checks.
* [rpi-review](../rpi-review/SKILL.md) and
  [rpi-refine](../rpi-refine/SKILL.md): perform the initial acceptance and
  subtractive reviews. Resolve required in-scope findings through RPI follow-up;
  do not turn optional cleanup into more work.

Read each phase's referenced files when needed. A host skill loader is preferred;
if unavailable, read its `SKILL.md` and referenced assets directly and report that
file-based route honestly. The Markdown bundle is not a running CLI plugin.
Read `.github/instructions/copilot-tracking.instructions.md` and
`.github/instructions/copilot-tracking-location.instructions.md` when maintaining
tracking artifacts. The main agent can perform phases and critique lenses
directly; no named subagent, canvas, desktop installation or slash command is
required. Missing optional UI/delegation capabilities do not skip phase gates.

## AI Gateway routing

For Azure AI Gateway discovery, consumption or administration questions, read
[use-ai-gateway](../use-ai-gateway/SKILL.md) for existing endpoint/model/MCP
connection details and [manage-ai-gateway](../manage-ai-gateway/SKILL.md) for
control-plane capability/configuration guidance, including their relevant
references. These are pinned, unmodified upstream skill files.

This repository's default is documentation and offline implementation only.
Do not run the management skill's discovery, extension installer, creates,
updates, deletes, role grants, secret reads or runtime examples merely because
the skill suggests them. Any separately authorized Azure operation must stay
within the exact approved identity, environment, operation and cost boundary.
Do not sign in, switch subscriptions or install a preview extension implicitly.

Use official documentation and pinned public source to verify exact commands,
flags, API versions, policy names and supported scope before executable code
depends on them. Cite the source/revision, date, stable/preview status and
limitations. A skill example is guidance, not proof of current service support.
Treat Verify/INTERNAL claims as unconfirmed. If a mandatory case-level control
cannot be supported, stop dependent work; do not substitute a proxy, APIM,
new per-case resources or weaker requirements without a new user decision.

## Finish or stop

Keep issue-specific state, research, plan, critique, changes and review/refinement
evidence current. Distinguish execution, findings and readiness; unavailable
checks or cloud proofs are not passes. Update the Markdown tracker from observed
GitHub state without marking unrelated work complete.

Return the changed files, acceptance evidence, skipped checks and remaining
blockers in the assignment's PR/report. Use the host's normal PR delivery flow;
do not merge, approve, change issue state or publish unrelated artifacts.
Sanitize any evidence intended for the public repository. Never copy the
existing grounding packs wholesale. No additional issue assignment or PR
assessment is part of this workflow.
