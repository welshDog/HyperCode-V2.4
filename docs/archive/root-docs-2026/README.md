# Old root docs (moved 2026-12-07)

About 100 reports, handovers, session notes and idea docs used to sit in the repo root. They were moved here with `git mv` (history kept), sorted by theme. They are a historical record, not current guidance. For the current state, read `WHATS_DONE.md`, `CLAUDE.md` and `AGENT-START.md` in the root.

| Folder | What is in it |
|---|---|
| `agents-build/` | agent build status, guides and summaries (Aug 2026) |
| `docker-and-infra/` | Docker cleanup, compose and daemon fixes, Grafana Cloud, DHI pilot, Railway vars, cron notes |
| `health-and-tests/` | health checks, test reports, verification reports, checklists |
| `handovers-and-sessions/` | session handovers, snapshots, completion summaries, the dev report |
| `skillweaver/` | the SkillWeaver docs |
| `stripe/` | Stripe integration and end-to-end test notes |
| `trae-and-fcc/` | Trae IDE guides and the FCC quick start |
| `ideas-and-research/` | research, vision, roadmap and strategy notes |

Files with no extension got `.md`, and the emoji prefixes were dropped from two names.

Kept in the root on purpose: files that code, CI, tests or the secret scanner refer to by path (for example the DMR set used by `check_dmr_deployment.sh`, `NEXT_SESSION_HANDOVER_2026-08-19.md` read by a test, and the files listed in `.gitleaksignore`), plus `Docker_Skill.md`, `HYPERFOCUS-MODE-COMPLETE.md` and `SESSION_COMPLETION_AGENT_BUILD.md`, which `MASTER-INDEX.md` points at.
