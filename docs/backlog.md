# Backlog and implementation task index

GitHub issues are the canonical backlog and own issue state. This file is a
manual snapshot, observed on **2026-12-10**; refresh it when issues, their
scope, dependencies, or state change. An issue's state does not by itself prove
that its acceptance criteria or prerequisite evidence are complete.

The table is the current implementation task index: each plan task covers the
scope and acceptance criteria of its linked issue. There is no separate
checked-in implementation plan being mapped here. When a plan adds or splits
tasks, update this index so every planned task maps to a stable backlog ID and
an actual issue; reflect issue scope changes here as well.

Assign each backlog ID to one issue and never reuse it, even if the issue is
closed or removed. Retain retired IDs in the index. This is a new issue-based
index, not a claim that unread source records were migrated.

| Backlog ID | Issue and title | Plan task | Dependencies | Observed issue state |
| --- | --- | --- | --- | --- |
| F-01 | [#1 Maintain backlog and plan traceability](https://github.com/rodanthi-alexiou/ai-gateway-case-factory/issues/1) | Establish and maintain backlog traceability | None | Open |
| F-02 | [#2 Verify gateway capabilities and deployment bindings](https://github.com/rodanthi-alexiou/ai-gateway-case-factory/issues/2) | Verify gateway capabilities and bindings | F-01 | Open |
| F-03 | [#3 Define case contracts and approved catalogs](https://github.com/rodanthi-alexiou/ai-gateway-case-factory/issues/3) | Define case contracts and catalogs | F-02 | Open |
| F-04 | [#4 Validate case contracts locally and in pull requests](https://github.com/rodanthi-alexiou/ai-gateway-case-factory/issues/4) | Validate contracts locally and in PRs | F-03 | Open |
| F-05 | [#5 Bootstrap the shared hub and finite case capacity](https://github.com/rodanthi-alexiou/ai-gateway-case-factory/issues/5) | Bootstrap the shared hub and case capacity | F-02, F-04 | Open |
| F-06 | [#6 Establish OIDC and prove per-case isolation](https://github.com/rodanthi-alexiou/ai-gateway-case-factory/issues/6) | Establish OIDC and prove isolation | F-04, F-05 | Open |
| F-07 | [#7 Apply approved contracts idempotently](https://github.com/rodanthi-alexiou/ai-gateway-case-factory/issues/7) | Apply approved contracts idempotently | F-04, F-06 | Open |
| F-08 | [#8 Expire cases and open reviewable removal PRs](https://github.com/rodanthi-alexiou/ai-gateway-case-factory/issues/8) | Expire cases and open removal PRs | F-07 | Open |
| F-09 | [#9 Generate safe per-case overview pages](https://github.com/rodanthi-alexiou/ai-gateway-case-factory/issues/9) | Generate safe case overviews | F-03, F-07 | Open |
| F-10 | [#10 Add issue intake and the onboard-case skill](https://github.com/rodanthi-alexiou/ai-gateway-case-factory/issues/10) | Add intake and onboarding skill | F-04, F-07 | Open |
| F-11 | [#11 Document positioning, graduation and quickstart](https://github.com/rodanthi-alexiou/ai-gateway-case-factory/issues/11) | Document positioning and quickstart | F-09, F-10 | Open |
| F-12 | [#12 Demonstrate acceptance with synthetic rehearsals](https://github.com/rodanthi-alexiou/ai-gateway-case-factory/issues/12) | Demonstrate acceptance with rehearsals | F-01, F-06, F-08, F-09, F-10, F-11 | Open |
