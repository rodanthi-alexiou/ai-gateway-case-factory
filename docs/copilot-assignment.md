# Assigning issues to Copilot

After this setup is reviewed and merged into the default branch, assign an issue
to Copilot normally. You do not need to paste an RPI prompt each time.
The default repository instructions route assigned work to the `assigned-issue`
skill. You can also select **RPI AI Gateway** in GitHub's custom-agent selector;
it uses the same instructions rather than a second workflow.

## What happens

1. Copilot verifies the offline skill bundle, reads the issue and checks its
   dependencies. Missing skills, unknown prerequisite status or incomplete
   prerequisites stop affected work.
2. It creates or resumes issue-specific RPI state, reuses adequate evidence,
   plans and critiques, implements eligible repository work, and runs acceptance
   and refinement reviews. Explicit planning-only or paused tasks stay bounded.
3. It delivers its changes and public-safe evidence for review through the host's
   PR flow. It does not merge or deploy. A blocked run reports the exact evidence,
   permission or decision needed instead of claiming acceptance.

Automation here means repository guidance for the agent, not a new issue-event
bot, assignment trigger, merge bot or permission grant. Enable Copilot cloud
agent access for the repository/account through GitHub's normal settings.
Availability, runtime limits, firewall access, host permissions and required
human approvals still apply. Repository instructions guide behavior; they are
not an authorization or network sandbox.

## Included skills and provenance

`.github/skills/` includes seven RPI lifecycle skills from
[microsoft/hve-squad](https://github.com/microsoft/hve-squad) and
`use-ai-gateway` / `manage-ai-gateway` from
[Azure/aigateway](https://github.com/Azure/aigateway). Full referenced Markdown
assets and both MIT licenses are included. `upstream-lock.json` records immutable
source commits, upstream paths and SHA-256 digests. Upstream files are unmodified;
repository-specific behavior lives in `assigned-issue`.

This is the portable skill portion, not the desktop plugin runtime. Canvases,
plugin slash commands, migration/feedback tools and named HVE helper agents are
not installed. Phases can run in the main agent. The local desktop's enabled or
disabled plugins do not determine cloud skill availability.

Run locally with Python 3.11 or newer (no third-party dependencies):

```shell
python tools/check_copilot_setup.py
python -m unittest discover -s tests -p test_copilot_setup.py
```

`.github/workflows/copilot-setup-steps.yml` runs those checks before cloud agent
work and on relevant pull requests. It uses read-only repository permissions,
does not persist checkout credentials, installs no plugins and needs no Azure
credentials. GitHub may still start the agent after a failed setup job, so the
assigned-issue skill repeats the verification and stops on failure.

For an update, choose immutable upstream commits, review the changed skill
bodies and referenced assets, preserve their licenses, import the complete
selected directories, and refresh file hashes/source paths in the lock through
a reviewed PR. Do not update hashes just to silence an unexplained mismatch.
The checker verifies local integrity and packaging, not publisher authenticity
or Azure capability support. `.gitattributes` preserves upstream bytes across
Windows and Linux checkouts.

## Scope and sensitive context

Default assignments may change repository files and perform offline checks.
Azure deployments/writes, authentication or identity changes, secret retrieval
and live model/MCP calls require separate explicit authorization. Do not add
credentials to the setup job. Product commands and mandatory case-level controls
still need official evidence; skill examples alone do not prove support.

Existing local research and grounding packs contain INTERNAL material. They are
not required by the bootstrap and are not imported, sanitized or published by
this setup. Review and sanitize any context needed by a cloud assignment before
making it available in this public repository. Local uncommitted plans are not
visible to GitHub's cloud agent. Include only reviewed issue-specific context;
do not stage all local tracking/grounding files to make assignment work.

GitHub issues own backlog state and dependencies; assignments do not
automatically change issue states or complete prerequisite work. Start with an
eligible issue, not the entire dependency chain at once.

## Host configuration

`.github/copilot-instructions.md` is the GitHub cloud-agent entrypoint.
`.github/github-app.yml` supplies the corresponding routing instruction for the
desktop app; accept its configuration in the app if prompted. It does not
configure GitHub cloud-agent repository access or install a plugin.

No hosted assignment has been exercised merely by adding these files. After
merging the reviewed setup, run the setup workflow and use a bounded eligible
issue to confirm that the session logs show bundle verification, RPI evidence
and an honest completion or blocked result.

References: [GitHub agent skills](https://docs.github.com/copilot/how-tos/copilot-on-github/customize-copilot/customize-cloud-agent/add-skills),
[custom agents](https://docs.github.com/copilot/how-tos/copilot-on-github/customize-copilot/customize-cloud-agent/create-custom-agents),
[setup steps](https://docs.github.com/copilot/how-tos/copilot-on-github/customize-copilot/customize-cloud-agent/customizing-the-development-environment-for-copilot-coding-agent),
and [app repository configuration](https://docs.github.com/copilot/reference/github-copilot-app-reference/repository-configuration).
