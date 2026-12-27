## Documentation Changelog

This file tracks documentation synchronization changes (what changed and why). It is separate from the product changelog.

### 2026-12-27

- `docs/HYPERCREW_DOCKER_RUNBOOK.md` and `docs/STATUS.md`: updated the default model used by `fcc-proxy`, because NVIDIA no longer serves the old one (HTTP 404), and noted where to look if it happens again.
- `docs/NEXT_SESSION_HANDOVER_2026-12-27.md` (new), `docs/STATUS.md`, `WHATS_DONE.md` and `docs/NEXT_TASKS.md`: brought up to date for 26 and 27 December. The last update was 30 October, and the weeks in between are marked as not written up.
- `docs/HYPERCREW_DOCKER_RUNBOOK.md`: added how to switch the crew off and on safely, and the AI answer limit (#952).
- `docs/NEXT_SESSION_HANDOVER_2026-12-27.md`, `docs/STATUS.md`, `WHATS_DONE.md` and `docs/NEXT_TASKS.md`: recorded the full crew job result, #951, #952, and the four crew apps left off on purpose. Later the same day: added the crew score (9 of 10, after an earlier test of 3 of 4 that was cut short by the memory safety limits), also in `docs/HYPERCREW_DOCKER_RUNBOOK.md`.
- `docs/AGENT_SECRET_FILES.md`: added `hypercode-core` as a holder of the shared inter-agent key, because it calls `safety-shepherd`.
- `CLAUDE.md`: corrected the dashboard token's expiry date to 2027-01-22.

### 2026-12-26

- `docs/DOCUMENTATION_INVENTORY.md`: the HyperStudio entry now points at `docs/archive/hyperstudio-platform`, because that unused folder was archived (#947). `docs/notes/PORTAL.md` no longer lists `dashboard-rebuild`, which was removed in the same PR.

### 2026-12-24

- `QUICKSTART.md`, `docs/performance/resource-caps.md`, `agents/README.md` and `agents/agent-factory/README.md`: corrected the lite-mode command, which was missing `--profile agents` (and in the first two the base compose file), so no crew agents started. Updated the list of lite agents to match `docker-compose.agents-lite.yml` (#913).

### 2026-12-22

- `docs/WSL_RESTART_RUNBOOK.md` (Postgres damaged row): added the encrypted archive on the Brain Box Pi as a restore source, because the daily off-site job now copies it there (#890).

### 2026-12-05

- `docs/testing-matrix.md` (Load & Performance Tests): removed the Prometheus regression-gate row and `prom-regression.py` from Config, because those files were deleted in #776 (only the retired `health.yml` used them). Corrected Frequency: `performance.yml` runs on `workflow_dispatch` only, not on push to `main`. This entry was missed in #776.

### 2026-10-20

- Updated the 2026-10-20 handover: `agents/mission-executor` moved from open to done (FastAPI/Starlette/pydantic upgrade with real tests and a CI job).

- Added `docs/NEXT_SESSION_HANDOVER_2026-10-20.md`: the leaked-secret rotation and where the old values also lived, the green security gate (#685-#688), the hyperhealth upgrade and its rollback, traps learned, and the open items. No secret values.

### 2026-10-19

- Added `docs/superpowers/plans/2026-10-19-hyperhealth-fastapi-upgrade.md`: an evidence-backed plan to clear the remaining hyperhealth dependency advisories (FastAPI/Starlette upgrade, drop the unused pyOpenSSL and slowapi, add a smoke test and CI job). Plan only; no dependency changes yet.

### 2026-10-18

- Marked NEXT_TASKS C11 fixed (iac-scan and weekly Trivy wiring) and recorded the two advisory gates and their backlog.

- Recorded the Dependabot triage and policy (NEXT_TASKS C10/C11 and the new policy section, handover, WHATS_DONE).

- Marked NEXT_TASKS C6 done (gate e2e re-enabled, PR #633) and recorded the two serious axe findings.

- Marked NEXT_TASKS C5 done (No Legacy Paths cleanup, PR #632); mcp configs left open for a decision.

- Marked NEXT_TASKS C4 done (stale unit tests repaired, PR #631); WHATS_DONE updated.

- Added `docs/NEXT_SESSION_HANDOVER_2026-10-18.md` (CI recovery, leaked-secret finding) and a new C1-C9 section in `docs/NEXT_TASKS.md`.
- Docs CI repaired: terminology rule now scans only the canonical files (199 old matches in 45 historical docs); lychee `--exclude` quoting, quoted `docs/**/*.md` glob, removed `--exclude-mail` (gone in lychee 0.23). The link check is advisory until the 106 broken links are cleaned up (NEXT_TASKS C9).

### 2026-04-20

- Canonical docs synchronized to current V2.4.2 behavior and naming:
  - Standardized docs hub references to `docs/INDEX.md` (case-correct).
  - Fixed broken/incorrect documentation links in `docs/README.md`, `docs/DOCUMENTATION_*` files, and doc index pointers.
  - Updated Mission Control documentation to match current WebSocket endpoints and dashboard panes.
- Documentation governance tightened:
  - Updated `docs/DOCUMENTATION_PROCESS.md` to include versioning guidance and explicit ownership model.
  - Aligned documentation CI checks to current canonical file locations and reduced false positives.

### 2026-03-19

- `README.md`
  - Fixed BROski API endpoint paths to include `/api/v1/...` to match actual router prefixes.
  - Replaced placeholder Discord invite with an explicit “to be published” note to prevent stale links.
- `QUICKSTART.md`
  - Removed references to non-existent `.env.agents.example` and `docker-compose.agents.yml`.
  - Standardized commands to `docker compose` and documented compose profiles for agents.
  - Clarified that `START_HERE.md` is for the MCP Gateway + Model Runner profile, not the base stack.
- `docs/API.md`
  - Corrected auth route to `/api/v1/auth/login/access-token` and clarified it uses form-encoded data.
  - Fixed invalid JSON example by removing inline comments.
  - Added a copy-paste login example consistent with FastAPI OAuth2 flow.
- `docs/INDEX.md`
  - Updated language to avoid “Ollama-only” framing and reflect multiple Ollama-compatible runtime options.
- `docs/ai/brain-architecture.md`
  - Standardized wording to “Ollama-compatible API” and added Model Runner configuration option.
- `docs/DOCUMENTATION_INDEX.md`
  - Converted to a Docker report index with correct links into `docs/reports/`.
  - Added explicit pointer to `docs/index.md` for repo-wide canonical documentation.
- `CONTRIBUTING.md`
  - Fixed corrupted heading character and updated project structure to match current directories.
  - Added documentation standards, review checklist, and validation expectations.
- `docs/DOCUMENTATION_PROCESS.md`
  - Added a documented review process and a maintenance schedule to keep docs synchronized.
  - Added an explicit rule to avoid pasting `.env` contents and to rotate secrets if exposed.
- `docs/screenshots-gallery.md`
  - Removed broken in-repo image links and converted the file into a screenshot inventory with recommended storage location.
- `docs/assets/README.md`
  - Documented where to store versioned documentation assets and how to manage screenshots.
- `DEPLOY_THROTTLE_IMPROVEMENTS.sh`
  - Standardized displayed commands to `docker compose` to match current tooling.
- `THROTTLE_AGENT_IMPROVEMENTS_COMPLETE.md`
  - Updated deploy commands to `docker compose` for consistency.
- `backend/app/api/v1/endpoints/tasks.py`
  - Removed a stale inline comment referencing a removed queue integration.
- `.gitignore`
  - Added `docs/outputs/` to prevent committing generated output artifacts.
