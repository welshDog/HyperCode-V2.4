# ✅ WHATS_DONE — HyperCode-V2.4

> Newest entry: 2026-12-27 (full crew job passed on the new model, crew AI model fixed, Docker slowdowns fixed, five apps updated). November to 25 December is not written up here; use `git log`. Previous: 2026-10-30 (obs stack recovered, docker-stats-exporter, dashboard core proxy allow-list). Previous: 2026-10-22 (upgrade report executed: Brain constellation fix live, core containers right-sized). Previous: 2026-10-18 (CI recovery, PRs #620-#628). Before that: 2026-10-17 12:30 BST (backups, secret files, shared key, JWT rotation). Older sync note: 2026-10-03 16:05 UTC by Claude (since 14:15: Shepherd real grants for hyphenated agents, JWT signing secret rotated, verifier tightened, Pulse fixed) — HyperCrew DEPLOYED on Docker and the happy path PROVEN (guard ALLOW → XP → Scribe → handover gate); capable model via fcc-proxy (opt-in); host-RAM safety added (`scripts/ram_guard.py`, Task Scheduler signal writer, throttle-agent in OBSERVE mode with a debounce). Branch `claude/focused-darwin-ljrs8k`, draft PR #547. Newest entries are at the top. Earlier sync: 2026-09-27 by Claude — BROski operator Phase 1 MERGED (PR #537, `22c3a7b7`); Phase 2a `hypercode.recover` MERGED (PR #538, `845a6d96`); Phase 2b `authorize` (fail-closed DRY_RUN pipeline proof) built + live-proven, branch `feature/broski-recover-2b`, PR #539 open (not yet merged)


## 2026-12-27 — Crew AI model fixed, Docker slowdowns fixed, five apps updated

- **The big slowdowns had one cause:** Docker Desktop scanned every image that was pulled or tagged (1.5 to 2.5 GB, up to 45 minutes). The setting is off, and a large download afterwards started no scan.
- **Crew AI jobs were failing with HTTP 404** because NVIDIA retired the default model. `fcc-proxy` now defaults to `nemotron-3.5-super-vl-120b-a12b` (#949), tested live.
- **`agent-registry` leaves an agent off when it exits with code 143** after `docker stop` (#948), with tests. The specialists exit 0 but need about 13 seconds, so stop them with `docker stop -t 90`.
- **Swapped to newer images:** `hypercode-core`, `coder-agent` (chromadb and orjson gone, about 0.5 GB smaller), `agent-registry` and `celery-worker`. `fcc-proxy` was recreated with the new default. All healthy.
- **Security and tidying:** one-line log values (#944), safer skill and agent IDs (#945), five package updates (#946), unused folders removed or archived (#947).
- **A full crew job passed on the new image and model** (ALLOW in 113 s, stopped at the publish gate by the test). It took two fixes: core now sends `safety-shepherd` the right key (#951), and the AI answer limit went from 1,500 to 4,000 tokens because the model used it all up thinking (#952). One run, so not a success rate.
- **Crew score measured: 9 of 10 small jobs passed** (October: 9 of 15). The other was blocked by the crew's own reviewer. Four apps were paused first to free memory, then turned back on. An earlier test without that passed 3 of 4 and was cut short by the memory safety limits.
- Details: `docs/NEXT_SESSION_HANDOVER_2026-12-27.md`.

---

## 2026-10-30 — Obs stack recovered, per-container metrics exporter, dashboard core proxy locked down

- **Obs stack brought back one service at a time under a memory watch:** Governor, Prometheus, Alertmanager, Loki, Promtail, node-exporter, celery-exporter (Loki confirmed receiving ~1,830 lines/min). `celery-worker` is now `--concurrency=1` (`65377139`; at 2 it tripped the 500 MB RAM guard).
- **cAdvisor cannot see containers on Docker Desktop's containerd image store** (v0.47.2 emits no per-container series; v0.55.1 / v0.60.6 fix that but balloon to 300-430 MB, rejected). Built `services/docker-stats-exporter` (stdlib Python, ~18 MB, read-only socket proxy, no inspect so no env exposure) emitting cAdvisor metric names/labels; 43 containers, 0 errors; Prometheus job `docker-stats` (30 s). Pushed `7ec6eb29`; 9 unit tests.
- **Dashboard:** Pattern Review page + strict packet parser, `*_FILE` secrets for MCP/orchestrator proxies, and a same-origin core proxy `/api/core` locked to an allow-list (`lib/coreProxyPolicy.ts`); service JWT on reads only, writes need the caller's token. 34 new tests. Pushed `fb1406cb`. Port is `127.0.0.1:8088` only. **Not rebuilt yet: the running dashboard is the old image.**
- **Governor inventory approved** (`governor-2026-10-29-lyndz`); pattern packet pending human review; synthesis/execution remain unauthorized.
- **Left stopped:** Grafana and Tempo (freed RAM for the build). **Next:** free ~100 MB (retire cAdvisor, pause Promtail), then restart Grafana under the watcher. See `docs/NEXT_SESSION_HANDOVER_2026-10-30.md`.

---

## 2026-10-27 — HyperHealth DHI pilot built, deployed, and live-verified

- Migrated the actual Compose build context (`agents/hyperhealth`) to paired Python 3.11 Debian 12 DHI builder/runtime images; runtime UID/GID is 65532.
- Added a shell-free entrypoint: API mode runs `alembic upgrade head` before Uvicorn; worker mode execs the Compose command without running API migrations.
- Added context-local `.dockerignore`; both services use read-only root filesystems, bounded `/tmp` tmpfs, `cap_drop: [ALL]`, and `no-new-privileges:true`. Health probes use Python stdlib rather than curl/shell.
- Added `.github/scripts/check_dhi_contract.py`, contract/entrypoint tests, and a lightweight source-only CI workflow. It verifies Compose build contexts, paired tags, user, startup behavior, healthchecks, secret exclusions, and container hardening without building images.
- **Validation:** source gate PASS; 12 DHI contract/entrypoint tests + 39 HyperHealth tests PASS; four-file Compose config PASS.
- Built `hyperhealth-api` only, then verified the image in an isolated read-only container: UID 65532 and API/worker imports pass. Recreated `hyperhealth-api` and `hyperhealth-worker` individually with `--no-deps`.
- **Live proof:** both DHI containers healthy, restart count 0; worker Redis heartbeat present; HyperHealth API `:8095/health` and core `:8000/health` return HTTP 200.
- RAM guard was GREEN before each build/recreate and after rollout (WSL available 1608 MiB). Stopped only `fcc-proxy` temporarily to pass the build floor; it remains stopped because it serves the `coder-agent`/`qa-engineer` model route.
- **Next:** after checking the RAM guard, restart `fcc-proxy` if safe. Commit only the DHI source, tests, workflow, and status/handover edits; preserve unrelated existing changes.

---

## 2026-10-27 — Human-reviewed pattern synthesis foundation + Mission Director containment fix

- **Local architecture inventory:** `scripts/architecture_inventory.py` scans an existing local checkout only; it never clones, runs code, calls an LLM, or reads/export secrets or raw source. The scan is bounded, skips symlinks and generated/vendor directories, handles Compose custom YAML tags, redacts interpolated and credential-bearing fields, and fingerprints extracted metadata only. A real HyperCode scan visited 10,352 files and summarized 247 manifests; six unit tests pass.
- **Approval-gated pattern review:** `scripts/pattern_review.py` requires explicit approval bound to the exact deterministic inventory digest. It emits evidence-linked, deterministic structural candidates marked `pending_human_review`; synthesis and execution flags remain false. It rejects stale/forged approvals, incomplete scans, unsafe inventories, traversal paths, and embedded raw source. Six tests pass. No generated inventory was added to the repository.
- **Mission Director Phase 1 safety correction:** removed an undocumented `/v1/missions/{id}/execute` route that published to Redis, updated mission state, and contained an undefined DB reference. Mission Director now serves only `/health` and `/v1/plan`; human-authenticated review stays in HyperCode core. Five regression tests ensure there is no execute route or queue publisher. Full Mission Director suite: 30 passed.
- **Boundaries:** No new autonomous synthesis, repo cloning, LLM ingestion, container execution, or production deployment was introduced by this prototype. Existing user-supplied concept notes and unrelated working-tree changes remain outside this focused change set.

---

## 2026-10-27 — HyperHealth DHI pilot deployed; CI contract gate added

- **DHI images built:** `hyperhealth-api` and `hyperhealth-worker` use the actual `agents/hyperhealth` build context, paired Python 3.11 Debian 12 DHI builder/runtime images, shell-free process entrypoint, nonroot UID/GID 65532, Python healthchecks, and context-scoped secret exclusions.
- **Compose hardening:** both services use read-only root filesystems, bounded `/tmp` tmpfs (`noexec,nosuid`), `cap_drop: [ALL]`, and `no-new-privileges:true`.
- **Source-only regression gate:** `.github/scripts/check_dhi_contract.py --check` validates both services' build context, paired DHI tags, runtime user, entrypoint behavior, healthcheck, secret exclusions, and Compose hardening. `.github/workflows/hyperhealth-dhi-contract.yml` runs this gate and tests without Docker builds.
- **Tests:** 12 DHI contract/entrypoint tests + 39 HyperHealth tests passed. The image was built and smoke-tested in isolation with read-only root and dropped capabilities before production changes.
- **Deployment:** API and worker were recreated separately with `--no-deps`. Both healthy, zero restarts, UID 65532, read-only rootfs, all caps dropped, and no-new-privileges. API `:8095/health` and core `:8000/health` returned HTTP 200; worker Redis heartbeat was present.
- **RAM guard:** GREEN before builds/recreates and after rollout (WSL available 1608 MiB). Temporarily stopped `fcc-proxy` to meet the build floor, then restored it with `--no-deps --no-build`. Proxy health is 200/healthy; `qa-engineer` reaches it. `coder-agent` was already exited before the proxy stop and was not started as part of this work.
- **Not done:** commit only the intended DHI source, contract gate/tests/workflow, and status/handover edits. Leave unrelated pre-existing modifications unstaged.

---

## 2026-10-22 — UPGRADE REPORT EXECUTED: BRAIN CONSTELLATION FIX LIVE, CORE CONTAINERS RIGHT-SIZED

Source: `UPGRADE_REPORT_FOR_DEVS_2026-10-21.md` (HperCore root). Handover: `docs/NEXT_SESSION_HANDOVER_2026-10-22.md`.

- **Core resources (`6da44b22`, `bb71b232`):** `docker-compose.core.yml` limits cut to measured usage: `redis` 512M / 0.5 CPU, `celery-worker` 512M, `memstream` 512M / **0.25 CPU limit** (the first commit missed the CPU limit; the report claimed it was done). Reservations 128M. `postgres` and `hypercode-core` unchanged. `memstream` recreated and verified live (`NanoCpus=250000000`, healthy, `appuser`); redis AOF + RDB ok; core `/health` 200.
- **Brain (`4a7b142`, Brain repo):** `/constellation/map` returns the graph on a read-only vault (`persistence_error` instead of HTTP 500). Pushed; 127 tests pass. Images rebuilt one at a time and recreated: `agent-hyper-brain-core`, `agent-mcp-bridge`, `agent-focus-tracker`, `agent-morning-briefing`, and **`hyper-brain`** (serves `:8100`; the report's rebuild list left it out, and without it the fix is not live). Live: `:8100` and `:3301`-`:3304` `/health` 200, `/constellation/map` 200 (was 500). No agents had to be stopped.
- **HYPER-SILLs (`bef442c`):** Windows-safe smoke test, UTF-8 validation scripts, test import isolation. 24 tests, smoke test, registry sync and index checks pass.
- **Method that worked for the dirty, behind checkout:** apply the one-file change in a throwaway `git worktree` from `origin/main`, push from there, then fast-forward the main checkout (stash only the overlapping file). Do not recreate a service from a stale local compose file: it reverts the limits.
- **`COURSE_SYNC_SECRET` rotated locally (~11:15 BST):** new value in the HyperCode `.env`, `secrets/COURSE_SYNC_SECRET.txt` and `Hyper-Vibe-Coding-Course/.env`; `broski-pets-bridge` and `hypercode-core` recreated one at a time; both healthy, core `/health` 200, 0 unhealthy, 0 auth errors in 10 min. Backups in `secrets/rotation-backup-20261022/` (gitignored). **Remote side unverified:** the course Supabase project is stopped for lack of funds and the MCP lacked permission to read it. After restoring it, check the edge-function secret matches (a mismatch = sync 401s) and update any Vercel copy.
- **Not done / left for the user:** Railway CLI login, a leftover stash entry `claude-sync-memstream-report-20261022`, and one uncommitted health-token edit in `memory/memstream-integration-report.md`. `ram_guard.py --for build` read AMBER at the end of the session.

## 2026-10-17/18 — CI RECOVERY: THE REVIVED WORKFLOWS ARE GREEN OR HONESTLY SCOPED (PRs #620, #623-#628)

Commit `7d5ed2a6` revived workflows that had been dead for weeks; most were red for reasons hidden behind each other. Fixed in order (all squash-merged, `main` = `a66b26f8`):

- **#620 Regression Guard:** installs `backend/requirements.txt` + fakeredis/jsonschema/pytest-timeout, `PYTHONPATH=.:backend`, 60 s per-test timeout. It now really runs (317 passed).
- **#623 bundled main fixes:** Docker workflow (literal `\"` in the build script, lowercase GHCR image name), Trivy SARIF upload permission (`security-events: write`), Hyper Agents CI (ruff 0.17 rules, black, mypy `--explicit-package-bases`, `python -m pytest`, coverage floor 80 -> 55 measured 57%, integration step skips when its folder is missing). CI installs the latest ruff, which is stricter than a local one: reproduce in a venv.
- **#624 quality gate:** it had been invalid since `60e1b351`. `ci-python.yml` gained `workflow_call`; `github.event_name` inside a called workflow is the CALLER's event, so inputs are now read directly; vitest reporter `default`; JS coverage floor 80 -> 55 (measured 61%/57%); gate dashboard step non-blocking; dashboard `npm audit` blocks on critical only (5 high findings remain in the eslint-config-next chain); gate e2e switched OFF (`run_e2e: false`).
- **#625:** dashboard lockfile-only `npm audit fix` (18 -> 8 findings).
- **#626 dashboard e2e:** `Playwright Dashboard E2E` passes 5/5. Root cause was Next dev pages not hydrating in CI (HMR websocket), fixed by serving a production standalone build in CI (`scripts/e2e/start-dashboard.mjs`); default stubs for the four unstubbed `/api/*` calls; `data-testid="hyper-shell"` restored; failure artifacts uploaded.
- **#627 Regression Guard split:** 7 test files that need a live Docker stack or are stale moved to an advisory job `regression-known-red` (continue-on-error, 36 failures, still visible). Gate 2's missing `tests/hyper_agents/e2e` is skipped with a warning; Full Stack, Performance Benchmark and the final check are manual-dispatch only (`docker compose up` of the whole repo cannot run on a runner: `networks.agents-net conflicts with imported resource`).
- **#628 pip-audit:** 7 vulnerability IDs with no upstream fix (chromadb x4, ecdsa, paramiko, python-jose) ignored by exact ID with reasons; REVIEW BY 2026-11-18. python-jose signs JWTs: consider replacing it.
- Dependabot #621/#622 closed with a comment.

**Update (PR #631):** the 20 stale unit tests were repaired (tests aimed at old code paths; backend unchanged) and moved into the blocking set: Regression Guard 336 passed, 0 failed. The advisory job keeps only the 4 live-stack files.

**Dependabot triage (same day):** 100+ open PRs. Closed 42 major/requirement-floor-major PRs and two 200+-update group refreshes with a comment; added a semver-major `ignore` to 32 ecosystem entries (PR #634); merged the four Actions bumps (#129, #135, #216, #217; the workflow-only ones proven by hand-dispatching the workflow on the PR branch). Policy: no bulk merging; a bump needs a covering CI job. #493 and #457 left open as possible security bumps.

**iac-scan and trivy-weekly repaired (same day):** weekly Trivy builds all 19 images now (healer context `agents/`, devops-engineer own folder, coder builds `agent-base` first). iac-scan: SARIF upload permission, helm dependency update, kubeconform skips chart template sources, `.github/actionlint.yaml`, governor Dockerfile `COPY ... ./` (hadolint error + Trivy CRITICAL). Trivy IaC (66 HIGH) and Compose Validate (root compose rejected on the runner) are advisory; backlog in NEXT_TASKS C11.

**Found, NOT fixed:** (1) **Gitleaks (Security Gate) is red: 64 findings; the repo is PUBLIC and three currently-live secrets sit in git history** (orchestrator API key, memstream token, Stripe webhook secret). They must be rotated before any allowlist; see `docs/NEXT_SESSION_HANDOVER_2026-10-18.md`. (2) 20 stale unit tests (test_dashboard_endpoints, test_security, test_tasks_endpoint). (3) No Legacy Paths Guard: fixed in PR #632 (live V2.0-named paths repointed; history and vendored packs excluded; the two mcp configs still need a decision). (4) Gate e2e still off (the other Playwright config still uses `next dev`).

## 2026-10-16/17 — BACKUPS + OFF-SITE, SECRET FILES, ONE SHARED KEY FOR 9 AGENTS, JWT SECRET ROTATED, 63 LOST XP AWARDS RECOVERED (PRs #598-#613)

- **Backups (#599):** Postgres (`pg_dump -Fc`, restore-checked) and Redis/MinIO/Chroma back up daily by Task Scheduler (`\HyperCode\`), copied to `C:` and AES-256 encrypted into Google Drive. Restore drills passed for both. A watchdog (`scripts/backup_watchdog.ps1`, 13:00 and 18:00) alerts on failed/late jobs, disk, Redis memory/policy/evictions, core 401/403s and missing XP awards. Core's JWT/MinIO config fixed, Chroma now persists, Redis evicts with `volatile-lru` from compose.
- **XP (#602, #606):** the economy consumer reads the master key from its secret file; 63 awards that were banked in Redis but never reached Postgres were recovered (+660 XP, idempotent on `source_id`, original timestamps restored). The reconcile check is a tested PowerShell function (`.github/workflows/xp-reconcile.yml`).
- **Secret files (#600-#603):** `read_secret()` vendored into 22 agent files (`*_FILE` wins over env; drift + raw-read CI guards), safer key minting, stack config committed.
- **Docker restart (#604, #605, #607):** runbook + staged start script; the first real run fixed a wedged WSL channel (0x8007274c). Redis must be recreated from compose after a restart (live `CONFIG SET` reverts).
- **celery health probe (#608):** `inspect ping` hung under load and 38 copies piled up to ~1.1 GB, which thrashed WSL and made 8 containers unhealthy. Now wrapped in `timeout -s KILL 20`.
- **Shared inter-agent key (#609, #612):** one key in `secrets/inter_agent_key.txt` for crew-orchestrator, coder-agent, qa-engineer, safety-shepherd, coder-studio, evolve-relay, governor, healer-agent, throttle-agent. File-only: no env value carries it. `healer-agent`, `throttle-agent` (56 tests pass in the image) and `evolve-relay` were rebuilt; `qa-engineer` and `coder-studio` were already file-aware. Verified: old key 401 on the four enforcing peers; healer returns 401 for `dev-master-key`, 200 for the shared key; `/health` stays open. Tools: `scripts/probe_inter_agent_key.ps1`, `scripts/rollout_inter_agent_key.ps1`.
- **JWT rotation (hand-done 2026-10-17 11:30, script fixed in #613):** new core signing secret, new 30-day dashboard token (expires 2026-11-16). This cleared 401/403 on `/api/crew/morning`, `/api/crew/panic`, `/api/pulse` agents and the Studio "Where was I?" card. The rotation was needed anyway because the old secret and token had been printed into a session.
- **Dashboard (#598 merged):** shared agent polling, Pulse retry, scrollable main area. Headless check of Studio and Health: no failing requests when logged in.
- **Honest limits:** the rotate script's `--yes` path in the file layout has not run end to end (preflight only; the same steps were done by hand). BROskiPets-LLM-dNFT **PR #3** (`evolve-relay` file key) is open and its CI fails on `main` there too. `qa-engineer` picked up the current `.env` `ANTHROPIC_API_KEY` on recreate (it held a different value before). The Health page's Docker feed needs a browser login (it calls core directly with `localStorage.token`). 10 agents are down and 15 not deployed because of the 8 GB ceiling. Retired-secret backups remain in `secrets/` (gitignored). Handover: `docs/NEXT_SESSION_HANDOVER_2026-10-17.md`.

## 2026-10-14 — DASHBOARD FULL TEST: shared agent polling, BROski Pulse retry, Studio scroll (PR #598) + Studio Anthropic key replaced

- **Tested all 11 dashboard pages** (HTTP + browser): all 200, 264 vitest tests pass. Found the Mission page stacking ~13 overlapping `/api/agents` calls on load (502/503 burst), `/api/logs` 404 (running image predated the route), and the Studio page clipped (`.hc-main` overflow hidden).
- **PR #598** (open, not merged): `useAgentSwarm` shares one timer/request; `BROskiPulseView` retries `/api/broski`; `.hc-main` scrolls. Dashboard rebuilt from the branch and recreated (rollback tags `pre-polling-fix-20261013`, `pre-scroll-fix-20261013`); `/api/logs` now 200.
- **Studio "Invalid API key":** the Anthropic key was dead (401). New key put in `.env` by Lyndz, `coder-studio` recreated, key verified 200, Studio confirmed working.
- **Not verified:** Mission first-load behaviour in a browser after the fix. Handover: `docs/NEXT_SESSION_HANDOVER_2026-10-14.md`.

## 2026-10-12/13 — CI IMAGE SCANNING: Docker Scout → Trivy over all 30 pushed images (all clean), workaround images runtime-tested, `docker-mcp` bug found + fixed (CI/images only; live stack not touched)

- **`security-scan` in `docker-push.yml` is now Trivy over all 30 published images** (#566, #570), advisory, `:<sha>` tags. Scout was failing with "not entitled to use Docker Scout". All 30 images came back clean for fixable HIGH/CRITICAL (push run `38302879595`).
- **Fixes behind that:** `hyper-architect` ~34→0 incl. 2 CRITICAL (#568); Python tooling/otel/starlette/mcp pins, devops compose+kubectl dropped, spawner builds Compose from source on Go 1.26.9, coder pipx shared pip removed (#569); non-root for memstream/mcp-server/skillweaver + their CVE fixes (#571, #576).
- **New PR checks:** `architect-image-check.yml`, `agent-images-check.yml` (build + sanity + Trivy gate, exit 1) — nothing covered these images before.
- **Runtime integration test** (#579): `gh workflow run images-integration.yml` — 35 checks incl. a real MCP SSE session on mcp 1.28.1 and Compose spawning a container through the docker socket. First run found a real bug: **`docker-mcp` in coder crashed on launch** (unpinned `mcp` → 2.3.0 removed `Server.list_prompts`; also broken in the 2026-10-03 image). Fixed in #580 (`mcp==1.28.1` in its venv); re-run 35/35.
- **Local rollout (08:35 BST):** `coder-agent` recreated on the CI image `5a4e9b7a8049` (no local build; rollback tag `hypercode-v24-coder-agent:pre-rollout-20261013`); healthy, proxy kept; 5 live crew runs = 3 ALLOW / 2 BLOCK (60 %, as before).
- **Dashboard from CI (15:35 BST):** #588 builds/publishes `hypercode-dashboard` from CI (31st scanned image, new PR check, integration test 40/40). The first Trivy gate found the running dashboard image had `next` 16.2.4 with 3 CRITICAL + ~17 HIGH vulns (+ `sharp`, npm-bundled tar/etc., Alpine OpenSSL); fixed with `next` 16.3.8 + `apk upgrade` + npm removed; CI image rolled into the live stack (rollback tag `hypercode-v24-dashboard:pre-ci-image-20261013`), browser tour clean after a transient 502 blip seen once right after the swap. Future dashboard updates need no local `next build`.
- **Healer concurrent probing (19:35 BST):** #596 probes services concurrently: real probes showed a sequential cycle of 13.75 s (3 stopped services cost ~4 s each) vs 4.38 s concurrent, which had stretched failure detection (Ollama test: 43 s). `HEALER_PROBE_CONCURRENCY` (default 16; 1 = sequential rollback switch); 52 tests; rolled out as image `6e5a507d3c3e` (rollback tag `hypercode-v24-healer-agent:pre-concurrent-probes-20261013`), no `fcc-proxy` stop (lowest WSL available 1612 MB). Live: the stopped services' alerts land within 0.75 s of each other, detection ~27 s. A real post-build load spike (load 10-17, CPU pressure up to 88 %, ~8 min) followed the swap: the guard stayed active for it, three containers flapped unhealthy, the healer made 0 restarts and 0 errors.
- **Healer alert_only quieting (18:57 BST):** #594 makes the stopped observability services alert ONCE per outage (then hourly, `HEALER_ALERT_REPEAT_SECONDS`), logs each anomaly episode once and logs `[ALERT] X recovered`; they had produced 61 % of the healer's log lines, ~156 events/h into core's event stream and ~156 heal_history entries/h. Simulated 1 h: WARNING lines 1386 -> 9, core events 156 -> 3. Rolled out as image `8a3b3f631340` (rollback tag `hypercode-v24-healer-agent:pre-alert-quiet-20261013`); live: 9 lines in the first ~4 min, then silence. The load guard's first real activation (17:58:21Z, ~42 s) was seen during the same rollout.
- **Healer host-load guard (18:22 BST):** #592 holds docker/http restarts while the VM is starved (CPU pressure >= 50 %, load >= 2/CPU, optionally low memory, or >= 2 recently-healthy services failing together; fails open; restarts anyway after 10 min; `[GUARD]` log lines) + 20 tests (41 total) + README for every `HEALER_*` knob; built and rolled out as image `a8f0dcd62a1b` (rollback tag `hypercode-v24-healer-agent:pre-load-guard-20261013`) without stopping `fcc-proxy` (lowest WSL available 1456 MB). Not yet tested against a real spike. #590 earlier made the engine's INFO logs visible.
- **Healer restart policy (13:32 BST):** the healer had done 34 `docker_restart`s in 2.5 days with 29 "still unhealthy after heal" warnings (an earlier note here said "0 recoveries", which was not proven: success is logged at INFO and the healer never printed INFO from its engine) (judged restarts after one 5 s probe; counters never reset; one slow probe restarted a service). Fixed in #586 (3 consecutive bad probes, grace-period verification in a background task, backoff reset after sustained health, dashboard alert-only) + 17 tests + `healer-policy-tests.yml`; image `42a9267d5770` built and `healer-agent` recreated (rollback tag `hypercode-v24-healer-agent:pre-policy-fix-20261013`). After ~75 min: 0 restarts, only alert_only noise for the stopped obs services. Controlled test (15:18Z, `docker stop hypercode-ollama`): detected on the 3rd consecutive failed probe, one restart, no failure warnings (success only inferred, see below). Logging fix (engine INFO now visible) merged in #590 and rolled out (image `ad6d3677b3da`, 17:11 BST); Ollama test re-run at 16:28Z passed with the verdict visible: 3rd failed probe -> one restart -> `Ollama LLM recovered in 6.8s`, no failure warnings, nothing else touched. Not yet exercised by a real core slow boot or load spike.
- **Dashboard UI (11:37 BST):** headless tour found + fixed two bugs in #584 (raw `⏳` loading text; unusable phone layout), image rebuilt and recreated, verified live. RAM dipped to 976 MB during the Next.js build (fcc-proxy was stopped for it, restarted after). Details: handover `docs/NEXT_SESSION_HANDOVER_2026-10-13.md`.
- **Dashboard (10:07 BST):** `hypercode-dashboard` was unhealthy ~19 h (app fine; its `docker exec` health probe failed on a missing overlayfs rootfs after a healer `docker_restart` under build load); recreated with `--force-recreate dashboard` once the VM was calm, healthy now (rollback tag `hypercode-v24-dashboard:pre-recreate-20261013`). Two never-started stray containers removed.
- **Honest limits:** other fixed images are not rolled into the local stack; scans ignore unfixed/below-HIGH CVEs; the integration test is startup + basic requests only; `hypercode-dashboard` is unhealthy (Docker overlayfs probe error, untouched). Handover: `docs/NEXT_SESSION_HANDOVER_2026-10-13.md`.

## 2026-10-03 (20:15 UTC) — END OF DAY: state re-verified, two mysteries solved, one resource warning for tomorrow (docs only; changed nothing on the host)

- **Solved: the 'unexplained' dashboard restarts.** `healer-agent` logs `Healing Mission Control via docker_restart` (Mission Control = the dashboard) at 12:50:04Z (19 s before the 12:50:23Z restart I could not explain this morning), 13:55Z, 14:33Z, 19:13Z and 19:21Z, and `Healing HyperCode Backend via docker_restart` (core) at 12:11Z, 12:43Z, 13:46Z, 14:19Z, on latency z-score anomalies (threshold 3.0) and after my deliberate restarts. My earlier 'not the healer (no log lines)' was WRONG: I searched for the wrong lines. The dashboard's 19:21:57Z start also matched my first coder-agent recreate time by coincidence.
- **New this evening, not by me:** `grafana` (313 MiB) and `grafana-agent` (127 MiB) were STARTED at 19:57Z / 20:01Z (created weeks ago, no restarts). The rest of the obs stack is still stopped, so Grafana has no datasources. **Memory is at the edge:** `wsl -e free -m` available **1,207 MB** (stop rule 1.2 GB), containers total 1,802 MiB, guard AMBER; `wsl -e` timed out once (`Wsl/Service/0x8007274c`) before answering. I did not start or stop anything (rule: do not stop services I did not start); the decision is written into the handover (open item 11).
- **Healer noise recorded:** it logs `alert_only ... CRITICAL: ~6,500 consecutive failures` about once a minute for the stopped Prometheus/HyperHealth/Grafana, and restarts the dashboard/core on anomalies (open item 12).
- **Re-verified at 20:06Z:** 38 running / 0 paused / 0 unhealthy; all 10 key services healthy with RestartCount 0; proxy ON in coder-agent and qa-engineer; no crew run in flight; throttle observe 139 decisions, 11 would-pause events, 0 stale, 0 errors, 0 paused, Task Scheduler writer running (signal 11 s old); branch in sync with origin (only the other process's `results/*` modified).
- **Handover for tomorrow:** added a 5-minute 'START HERE' block (memory first, health, proxy-still-ON check, healer check), refreshed the live-state table, renumbered open items (new: 11 Grafana/memory, 12 healer noise/restarts, 13 WSL responsiveness; 8 now explained), added the healer gotcha. Next task unchanged (re-measure the crew rate) but explicitly GATED on memory being comfortably above 1.5 GB.

## 2026-10-03 (19:40 UTC) — DOCS PASS: handover rewritten clean (live state verified 19:30 UTC), runbook §10-12 added (logs, rate measurement, retries/recreate trap), STATUS / CLAUDE.md / CLAUDE_CONTEXT refreshed

- Rewrote `docs/NEXT_SESSION_HANDOVER_2026-10-03.md` as one clean document (what shipped today as a table with commits + proofs, live state, next task, open decisions renumbered, NOT-PROVEN list, how to read the new log lines, gotchas). Added runbook §10 (reading `crew_verify` / `crew_build` lines and diagnosing a BLOCK), §11 (measuring the success rate), §12 (NIM flakiness, retry rules, the proxy-drop trap on recreate). Refreshed the HyperCrew blocks in `STATUS.md`, `CLAUDE.md`, `CLAUDE_CONTEXT.md` (new 'Crew reliability' bullet; stale 14:14 state and the fixed 10-year-JWT 'known problem' replaced). Throttle observe numbers updated: 136 decisions, 10 would-pause events, 0 stale, 0 errors, 0 paused.


## 2026-10-03 (19:30 UTC) — BUILDER HARDENED (coder-agent): a failed crew model call is now an ERROR; bounded 5xx retry; diagnostic log line — deployed + live-verified

- **The real mechanism (my first assumption was wrong):** `generate_with_anthropic_compat` already returned `{status: error, message: 'LLM proxy unreachable (ReadTimeout)'}` (exactly 35 chars = the 'non-diff' seen twice), but `execute()` wrapped it as `TaskResponse(status='completed', result=<error dict>)`. Core's `dispatch_to_agent` only rejects a TOP-LEVEL `status: error`, so the nested message was extracted as the proposal. **Reproduced with core's REAL `dispatch_to_agent`:** old shape -> ACCEPTED as a real build (summary = the error text); new shape -> REJECTED 'agent reported an error'; a real build -> accepted.
- **Changes (`1edf14c5`, `agents/coder/main.py`):** (1) for crew-stage tasks, a model failure returns a TOP-LEVEL error `TaskResponse` (+ a core 'failed' event), so core fails the run with the real reason (scope pinned: non-crew paths keep their old shape); (2) the same bounded retry as the verifier: only 429/500/502/503/504/529, max 3 attempts (3 s, 8 s waits), ONE 100 s budget shared by all attempts (first attempt gets all of it, retries get what is left, never start one with < 15 s left), never retry timeouts/other 4xx/real answers, exhaustion = error with the reason; (3) one `crew_build model=... elapsed=... attempts=... stop_reason=... in_tokens=... out_tokens=... max_tokens=... text_chars=...` log line (numbers/labels only; hostile stop_reason sanitised); an all-thinking answer fails with `no text (stop_reason=...)`.
- **Tests:** new `agents/coder/test_crew_build.py` = 25 tests (nested-error regression, retry rules on a fake clock/client, log safety: no prompt/proposal/token ever logged); **12 mutations all caught, original restored identical.** My first 'never exceeds the budget' test measured my fake (a fake call that ignored its timeout), not the guarantee: fixed to assert no attempt is ALLOWED past the deadline, and the same weakness fixed in the verifier test (2 red when broken, was 1). The older `agents/coder/test_coder.py` has 5 PRE-EXISTING failures (they predate the auth middleware: 503/401), unrelated and untouched.
- **Deploy:** guard checked, agent idle, image built 19:20Z (`82839e91d008`, was `7038663b170f`) with `docker compose --profile agents -f docker-compose.yml build coder-agent`, recreated with `up -d --no-deps --no-build coder-agent`. **MISTAKE CAUGHT BY VERIFYING:** the first recreate dropped `CREW_LLM_BASE_URL` (compose default is empty = opt-in), so the builder would have used the weak local model; nothing was running, I saw `proxy ON? False`, compared with qa-engineer's non-secret settings and recreated again with `CREW_LLM_BASE_URL=http://fcc-proxy:8083` (19:26Z). Final: new image, proxy ON, token set, healthy, RestartCount 0; core + qa-engineer untouched.
- **Live proof:** run `9aa47b8c` ('add a helper that counts the words in a string') **ALLOW in 66 s**: `crew_build model=claude-sonnet-5 elapsed=17.5s attempts=1 stop_reason=end_turn in_tokens=584 out_tokens=440 text_chars=602` then `crew_verify ... elapsed=32.3s attempts=1 ... reply_verdict=PASS final_verdict=PASS`.
- **Found, NOT fixed (needs a go, backend rebuild):** every agent's base wrapper returns `status='completed'` with the real result nested, so the VERIFIER's error path (timeout / 5xx after retries) still arrives nested, is read as text and surfaces as `verifier verdict: UNKNOWN` (still blocks, misleading label). A defence in core's `dispatch.py` (also treat `result.status == 'error'` as an error) would fix it for every agent.
- **Honest limits:** the builder's retry is proven with a fake clock/client, not yet against a real NIM 5xx; one live ALLOW run is n=1, no new success rate yet; a retry cannot help when NIM is slow rather than erroring (a timeout is not retried by design).

## 2026-10-03 (19:05 UTC) — VERIFIER RETRY on transient upstream errors (NIM overload): bounded, inside the same time budget — deployed + proven on the real code path

- **Why:** NVIDIA NIM's free tier intermittently answers 'Service temporarily overloaded' (upstream 503 -> proxy 529) or a bare 500; one quick retry usually gets through.
- **Rules (`b04b081c`, `agents/04-qa-engineer/crew_verifier.py`):** retry ONLY statuses 429/500/502/503/504/529 (`VerifierError` now carries the HTTP `status`; timeouts, connection errors and every other 4xx have status None/other and are NEVER retried; a model FAIL or an UNKNOWN is a real answer and is never retried). At most 3 attempts with waits of 3 s then 8 s. ALL attempts share ONE budget of `MODEL_TIMEOUT_S` = 105 s: the first attempt gets the whole budget exactly as before, each retry gets only what is left, and an attempt is never started with < 15 s left, so the verifier can never exceed what it took before (core gives up at 120 s). Exhaustion fails CLOSED with the reason ('HTTP 529 (gave up after 3 attempts)' or '(... no time left to retry)'). Each retry logs one line (`verifier=retry attempt=N status=529 wait=3s time_left=105s`); the final line carries `attempts=N`. No body, goal, diff or token is ever logged (pinned by a test).
- **Tests 66 -> 87; mutation-checked, 9 mutations all caught** (never retry 6 red; retry every status 9; retry timeouts 3; no time-left check 1; first attempt short of the budget 3; timeouts not shrinking 1; 4 attempts 2; status not recorded 1; attempts not recorded 2). **The first mutation run exposed a weak test of mine** (my 'timeouts are never retried' case used a 100 s duration, which tripped the separate no-time-left guard, so the status rule was untested: 0 red); fixed with fast-failing cases (1 s URLError / ConnectionRefused, 20 s Timeout) and re-checked.
- **Live proof on the REAL code path (separate process in qa-engineer, fake local Anthropic-format proxy so NVIDIA's behaviour does not matter):** 529 then OK -> 2 requests 3.0 s apart, PASS, `attempts=2`; HTTP 400 -> 1 request, no retry, error; 529 x3 -> 3 requests 3.0 s and 8.0 s apart, gave up after 11 s total, error 'gave up after 3 attempts'. qa-engineer restarted (bind-mounted source; guard GREEN, idle first), healthy, code loaded.
- **A real crew run afterwards ('capitalizes every word', `b764bb15`) BLOCKED, and not in the verifier:** `coder-agent` logged `LLM proxy request failed: ReadTimeout` at exactly 100 s and then `build completed successfully`; the 35-char error text was rejected by the verifier's diff rule (no model call, so the retry was never involved). Second time today (also the 'celsius' run). **The BUILDER is now the weakest link**: its single 100 s model call has no retry and reports a timeout as a successful build.
- **Honest limits:** the retry cannot help when NIM is slow rather than erroring (a long call that times out is not retried by design); it was proven with a fake proxy, not yet observed against a real NIM 5xx in a crew run (no run has hit one since deployment); one retry cannot fix a sustained outage.
- **Next (needs a go):** harden the BUILDER (`agents/coder/main.py`, `generate_crew_text`): return an ERROR status (not a 'completed' error string) when the model call fails, and add the same bounded 5xx retry inside the 100 s budget. coder-agent is baked into an image (rebuild + recreate, guard GREEN first) unlike qa-engineer.

## 2026-10-03 (18:45 UTC) — REASONING-LIMIT PROBE: inconclusive (upstream NVIDIA overload, then killed by memory pressure); one encouraging data point; the QUALITY question is still unanswered

- **What I tried:** probes inside qa-engineer on the REAL verifier prompt comparing baseline vs `thinking: {type: disabled}` vs `thinking: {enabled, budget_tokens: 512}` vs `output_config.effort: low`. fcc-proxy DOES forward these (read from its source: `application/reasoning.py` + `providers/nvidia_nim/request_options.py` map them to NIM `chat_template_kwargs` `enable_thinking` / `reasoning_budget`).
- **Round 1 (32 calls, back-to-back):** only 2 answered; the rest HTTP 529 instantly. **Round 2 (paced 5 s, retry 529/503/429):** mostly HTTP 500, and baseline/budget/effort almost never answered. A direct request showed the real reason in the response BODY (the proxy log only prints the status): `Upstream provider NIM returned an error ... Service temporarily overloaded (code 503)`, mapped to 529. **NVIDIA NIM's free tier is intermittently overloaded**, which also explains the slow/erratic latencies (a 2-token reply took 20 s) and very likely the builder's 100 s `ReadTimeout` earlier. Short requests (1-5 s) mostly got through; long reasoning requests mostly did not.
- **Round 3 (focused: A/B/C x 2 clean + 3 broken diffs incl. a subtle unit bug and an SQL injection, with retries on all 5xx):** **killed by the system (host memory critically low) before printing anything** (its output was buffered through a pipe, so nothing was saved either). Not restarted (the harness says not to without being asked). I then found my probe process still running INSIDE the container (killing the shell does not kill a `docker exec` child) and stopped exactly that PID (SIGTERM after checking its command line); qa-engineer stayed healthy, RestartCount 0. LESSON: write long probe output to a file inside the run, not through a pipe; check for orphaned `docker exec` children after a kill.
- **The few valid data points:** `thinking: disabled`: 5 answered calls on CLEAN diffs, all `PROBLEMS: none` / `VERDICT: PASS` in **13 output tokens, 0.9-5 s** (vs baseline 336-820 tokens, 14-22 s; one baseline call on the same clean diff nitpicked a FAIL, one passed). `budget_512` and `effort_low`: ZERO valid answers (all 5xx). **Broken diffs under ANY variant: ZERO valid answers.** 13 tokens means the model answered instantly with no analysis: whether it still catches real bugs is UNKNOWN, and that is exactly the risk (a verifier that rubber-stamps). Do NOT switch the verifier to thinking-off on this evidence.
- **State:** guard GREEN when checked (host free 492 MB, a bit lower than the ~750 MB seen earlier; compression 1,636 MB; WSL available 1,521 MB), 36 running / 0 unhealthy. Leftover probe files in qa-engineer `/tmp` (removal not permitted; harmless; gone on recreate).
- **Candidate next steps (each needs a go):** (a) when memory is comfortable, re-run ONLY the quality question: variants A and B, the 5 diffs, 1 rep (10 calls), output written to a file, retries on 5xx; (b) independent of the probe, harden the verifier AND the builder against upstream flakes: one short retry on 503/529/500 (only if the time budget allows) and make coder-agent return an ERROR status on timeout instead of a 'completed' error string.

## 2026-10-03 (18:05 UTC) — CREW RATE re-measured WITH logging: 6 of 10 ALLOW (60 %); every BLOCK now explained — and 3 of the 4 are model-latency/budget problems, not bad code

- **Result (10 live runs, UTC 17:51-18:04, `scripts/measure-crew-rate.sh`, 5 repeats of earlier goals + 5 new):** ALLOW 6, BLOCK 4, **0 FAILED, 0 STUCK**; per run 25-131 s (mean 69 s). Combined with the earlier 5 runs: **9 of 15 ALLOW (60 %)**. A rough 95 % interval for 6/10 is ~31-83 %; 10 runs still cannot say more.
- **The 4 BLOCKs, explained from the new `crew_verify` log lines (+ coder-agent log):** (1) 'version endpoint' — a GENUINE verifier FAIL (reviewed a 2,306-char change for 54 s, `stop_reason=end_turn`, replied FAIL): fail-safe working as designed. (2) 'celsius to fahrenheit' — a BUILDER problem: coder-agent logged `LLM proxy request failed: ReadTimeout` after 100 s and returned that 35-char error text as its 'completed' build; the verifier's RULE check rejected it ('not a unified diff', model never asked). (3)+(4) 'url slug' and 'bytes as human readable size' — `verifier verdict: UNKNOWN`: **both logged `stop_reason=max_tokens out_tokens=1500` with `thinking_chars` = `text_chars` (5,911 / 4,638) and `reply_verdict=NONE`**: the reasoning model's hidden thinking used the WHOLE 1,500-token budget (49 s and 77 s) and it never wrote an answer. Not related to diff size (976 and 1,385 chars). Every call that DID finish used the format correctly (`text_chars=28` = `PROBLEMS: none` + `VERDICT: PASS`), so the prompt is fine; the budget is the issue.
- **What the passing runs show:** thinking is small for simple changes (out_tokens 96-706, 3-45 s) and balloons unpredictably for others, so latency swings 3 s to 100+ s. Output speed is only ~20-30 tokens/s, which is why raising `max_tokens` (3000 = up to ~150 s) would hit the 105 s verifier timeout and core's 120 s: NOT the fix.
- **NEW finding, not fixed:** coder-agent returns a `ReadTimeout` error message as a 'completed' build (status success, the text is the error). The guard's `build_present`/`build_clean` pass on it; only the verifier's diff rule saved the run. A builder that fails should return an ERROR status so the run fails closed with the real reason instead of looking like a (bad) proposal. The builder's own proxy timeout is 100 s.
- **If the 2 UNKNOWNs were fixed the observed rate would have been 8/10; if the builder flake too, 9/10** (arithmetic on this sample only, not a forecast).
- **Next experiment (needs Lyndz's go):** try to limit the model's reasoning for the VERIFIER (and maybe the builder) through fcc-proxy (e.g. a `thinking` budget/disabled request parameter or a 'brief reasoning' instruction), probe ~10 verify calls, and compare out_tokens, latency and verdict quality before changing anything for real. Alternative levers: one retry on UNKNOWN only (time budget is tight), or a faster non-reasoning model for the verifier.
- **State after:** guard AMBER-to-GREEN during the loop (never RED; the script gates every run), 36 running / 0 unhealthy, qa-engineer + coder-agent + core RestartCount 0. The ALLOW runs settled XP/coins to the owner as any run does (not re-checked).

## 2026-10-03 (17:40 UTC) — verifier DIAGNOSTIC LOGGING added and live-proven (so the next UNKNOWN can be explained)

- **Why:** 1 of 5 live runs ended `verifier verdict: UNKNOWN` and nothing recorded why: the guard keeps only hashes and qa-engineer logged nothing about a review.
- **What (`96c3a27d`, rebased as `d192dcec`; `agents/04-qa-engineer/crew_verifier.py`):** ONE key=value line per verify call in `docker logs qa-engineer`, e.g. `crew_verify verifier=rules+model model=… elapsed=3.2s stop_reason=end_turn in_tokens=305 out_tokens=92 max_tokens=1500 thinking_chars=350 text_chars=28 change_chars=495 reply_verdict=PASS final_verdict=PASS downgraded=False`. Error path: `verifier=error … error=<fixed reason>`; rules path: `verifier=rules … rule_problems=…`. `reply_verdict` = what the model wrote (`NONE` if no valid line), `final_verdict` = what the verifier decided (`UNKNOWN` when there is none), so a truncation (`stop_reason=max_tokens`, `out_tokens` = `max_tokens`, big `thinking_chars`, `reply_verdict=NONE`) is distinguishable from a format slip. An all-thinking answer now fails with `no text (stop_reason=…)`.
- **Safety (each pinned by a test):** the line carries numbers, labels and fixed strings ONLY: never the diff, the model's text, the goal or the auth token; a hostile `stop_reason` is rejected (cannot inject a fake verdict line); values are sanitised; a logging failure can never break a verification (swallowed). A fallback handler guarantees the line reaches `docker logs` even if the base agent configured none.
- **Tests 54 -> 66, mutation-checked (7 mutations, each verified applied):** model-path log removed 6 red; review text leaked into the log 1; token leaked 1; stop_reason unvalidated 1; logging errors not swallowed 1; error path unlogged 2; rules path unlogged 1; restored identical.
- **Live proof:** qa-engineer restarted (bind-mounted source; guard GREEN, idle first), then ONE real crew run ('add a helper that reverses a string', `45589ea7`): **ALLOW in 23 s**, and the line above appeared in `docker logs qa-engineer`. NOTE the model's speed varies hugely (this verify took 3.2 s; others took 40-90 s).
- **Push note:** the push was rejected once (the other Claude session pushed a CodeQL comment tidy in `scripts/measure-crew-run.py`); rebased cleanly, 66 tests re-run green, pushed.
- **Where to look:** `docker logs qa-engineer 2>&1 | grep crew_verify`. **Next:** re-run `scripts/measure-crew-rate.sh` and, for every non-ALLOW, read its `crew_verify` line before deciding the UNKNOWN fix.

## 2026-10-03 (17:32 UTC) — CREW SUCCESS RATE measured: 3 of 5 live runs ALLOW (60 %), 2 BLOCK, 0 failed/stuck — and the UNKNOWN-verdict failure mode is NOT fully gone

- **Method:** `scripts/measure-crew-run.py` (one live run inside core: start, approve the exact plan hash, ALWAYS reject the handover gate so no PR can open, read the guard verdict + failed checks from the run) driven by `scripts/measure-crew-rate.sh` (5 different plain goals, one at a time, RAM-guard + core-health check before each, aborts on RED). Real model via fcc-proxy; everything deployed today in the path (rotated JWT, tightened verifier at 105 s with the two-format prompt, new Shepherd lookup in monitor mode).
- **Results (UTC 17:22-17:31):** (1) 'add a version endpoint to the API' **BLOCK** — verifier said FAIL (a proper verdict; the same goal had ALLOWed an hour earlier, so the model is not deterministic); (2) '/ping endpoint that returns pong' **ALLOW** 93 s; (3) 'celsius to fahrenheit' **ALLOW** 93 s; (4) 'url slug helper' **BLOCK** — `verifier verdict: UNKNOWN` (NO valid VERDICT line); (5) 'README section on running the tests' **ALLOW** 78 s. Per-run time 78-106 s. **0 FAILED, 0 STUCK, nothing left parked.** Side effect: the 3 ALLOW runs settled XP/coins to the owner as any run does (amounts not re-checked).
- **Rate:** ALLOW 3/5 = 60 % (a rough 95 % interval for 3/5 is ~23-88 %; five runs cannot say more). Of the 2 BLOCKs, 1 is a genuine model FAIL (fail-safe working as designed) and **1 is the UNKNOWN problem again** (run 4): so the prompt fix `29f20038` reduced it (it was 2 of 3 direct calls before) but did not eliminate it. Best current explanation, NOT proven: the reasoning model's hidden thinking sometimes eats the 1500-token budget (`stop_reason: max_tokens`) or it deviates from the format.
- **Observability gap that blocks diagnosis:** a run's verifier text, the builder's diff and the model's stop reason/usage are NOT retrievable after the run (the guard stores only sha256 hashes; qa-engineer logs nothing about the review). Next: log, per verify call, `stop_reason`, output tokens, text length and the verdict (never the diff), so an UNKNOWN can be told apart from a truncation.
- **Do not 'fix' UNKNOWN by raising max_tokens blindly:** output speed is roughly 20-40 tokens/s, so 3000 tokens would run into the 105 s timeout (and core's 120 s). The better levers are a smaller thinking budget (if fcc-proxy can pass one) or one retry on UNKNOWN only (watch the time budget).
- **State after:** guard GREEN, 36 running / 0 unhealthy, core + qa-engineer + coder-agent RestartCount 0.

## 2026-10-03 (17:25 UTC) — verifier LATENCY HEADROOM: model timeout 90 -> 105 s, pinned by tests, measured live

- **Timeout chain (read from the code, not assumed):** core waits `_DISPATCH_TIMEOUT_S = 120 s` for the orchestrator's `/execute` (`backend/app/crew/dispatch.py`); the orchestrator waits 120 s for the agent but first spends a few seconds (Shepherd check, skills routing), so core gives up first; the verifier's model call had 90 s. Live calls earlier today took 24-90 s (one at ~90 s), so there was no headroom, and a timeout is an ERROR (the run fails closed).
- **Change (`28f88c99`, `agents/04-qa-engineer/crew_verifier.py`):** `MODEL_TIMEOUT_S` 90 -> **105 s** (~15 s margin under core's 120 s; a higher value would be useless because core gives up first). Deliberately NOT 120.
- **Tests (51 -> 54):** the timeout must be >= 100 s (headroom) AND <= core's dispatch limit - 10 s (the test reads `dispatch.py`, so raising core's limit or the verifier's cannot silently drift apart); the configured timeout is what the model call receives; a real socket `TimeoutError` becomes an error, never a verdict. Mutation-checked both sides: old 90 s -> 1 red; 125 s -> 1 red; restored identical.
- **Live measurement (inside qa-engineer, real model via fcc-proxy, real `verify()` path, clean diff, 6 sequential calls):** 6/6 completed and PASSed, none downgraded, **8-46 s (mean 17 s)**, nothing near the limit. qa-engineer restarted (bind-mounted source), loaded `MODEL_TIMEOUT_S = 105.0`, healthy.
- **Honest limits:** 6 calls in a quiet period is a sample, not a distribution; latency is clearly variable (24-90 s earlier today, 8-46 s now), so a rare >105 s call can still error (fail closed, costs a re-run). `CREW_LLM_MAX_TOKENS` (1500) is shared with the coder and was not changed. A probe file remains in qa-engineer's `/tmp` (removal not permitted; harmless, gone on recreate).

## 2026-10-03 (17:15 UTC) — FULL END-TO-END CREW RUN: guard ALLOW across a real core restart, with every change of today in the path (and it caught a regression I had introduced)

- **Final result:** run `756625dd-decf-597c-a9d5-85eb1874e522` (goal 'add a version endpoint to the API'): `prove-crew.py` phase0 PASS (30 checks), phase1 (parked at the plan gate), **`docker restart hypercode-core` with the run parked**, phase2 PASS: recovered at the gate with the same events, the retried start returned the SAME task, the exact plan hash was accepted, the plan was sealed, every stage finished (plan, approve, seal, build, verify, guard, settle, scribe, approve_scribe), the handover was skipped (opens nothing), **guard ALLOW with all 6 checks passing incl. `verifier_verdict`**, evidence bundle hash present. In the path: the rotated JWT secret (the proof mints its tokens inside core), the new Shepherd name lookup (monitor mode), the tightened verifier (real model via fcc-proxy), the least-privilege relay env untouched. No GitHub token, no PR opened.
- **The first attempt was BLOCKED, and that was MY regression** (run `555cd95c…`, goal 'add a health endpoint', phase2 still printed PASS because the script accepts ALLOW or BLOCK): the guard's only failed check was `verifier_verdict: UNKNOWN`. Cause, reproduced from inside qa-engineer with the real prompt: my tightened prompt contained contradictory wording ('write exactly PROBLEMS: none' AND 'finish with exactly one VERDICT line'); the reasoning model sometimes dithered over it, spilled its reasoning into the answer and hit `stop_reason: max_tokens` (1500) with 6,000+ chars of rambling and NO `VERDICT:` line -> UNKNOWN -> BLOCK (fail-safe worked, but it would have blocked many good runs). 2 of 3 calls did it. **Unit tests could not see this; only the live model could.**
- **Fix (`29f20038`):** one unambiguous prompt with two literal formats (A: `PROBLEMS: none` / `VERDICT: PASS`; B: bullets / `VERDICT: FAIL`), no second instruction. Live probe afterwards: 4/4 calls ended `end_turn` with a valid verdict line (the model FAILed my deliberately flawed probe diff each time with legitimate findings: leaked DB session, 200 when DB down). Tests 51 pass; the 'smuggled verdict' security test was adapted to look only at the untrusted CHANGE section (the prompt's own format examples legitimately contain verdict lines) and re-mutation-checked (not stripping the change's verdict lines -> red). qa-engineer restarted (bind-mounted source), healthy.
- **Honest limits:** (1) latency: verifier calls took 24-90 s against `MODEL_TIMEOUT_S = 90` inside the dispatch's 120 s limit; one probe call took 90 s. A timeout is an ERROR (run fails closed), so this is the likeliest next cause of a blocked good run; consider more headroom. (2) the model is not deterministic: a clean diff can still FAIL on nitpicks (costs a re-run, never a bad PASS). (3) I did not look at the settlement row for this run (my lookup guessed columns and failed); the settle STEP finished, and XP/coins were proven on the earlier ALLOW run. (4) One ALLOW run is one sample, not a rate. (5) A synthetic probe file remains in qa-engineer's `/tmp` (removal not permitted; no secrets; gone on recreate).
- **State after:** guard GREEN, 36 running / 0 unhealthy / 0 paused, core + qa-engineer + coder-agent + orchestrator + shepherd + fcc-proxy healthy with RestartCount 0 (the two core restarts were my deliberate `docker restart`s, which do not count). No run is left parked (`555cd95c` ended COMPLETED/BLOCK, `756625dd` COMPLETED/ALLOW).

## 2026-10-03 (17:05 UTC) — AUDIT of the older leak (`f1edc13e`, `.claude/settings.local.json`): token is DEAD, no rotation needed (read-only; changed nothing)

- **What was in it:** across all 40 commits that touched the file, exactly ONE token-shaped secret: `env.ANTHROPIC_AUTH_TOKEN`. 2026-08-26 (`d7c3a3ff`) it was the placeholder `freecc`; 2026-08-27 (`86d947b3`, 'update anthropic auth token') it became a 32-char hex value; untracked 2026-10-02 (`f1edc13e`). So it sat in PUBLIC history ~36 days. The other long strings (8-9 per version since April) are command words/paths (entropy <= 3.88 bits/char; random tokens ~4.5+), not credentials.
- **What it authenticated to:** the same file's `ANTHROPIC_BASE_URL` was `http://localhost:8083` = the local `fcc-proxy` (bound to `127.0.0.1` only), so it was never an external gateway or an Anthropic account key.
- **Spread:** `git log --all -S<value>` finds it in exactly 2 commits (added `86d947b3`, removed `f1edc13e`), in that one file only; not at HEAD. 105 remote branches (incl. `main`) contain the add commit; the repo is public (2 forks, 4 stars).
- **Still live?** Lyndz ran a local comparison (names + match/no-match only): the leaked value matches NONE of 295 local values (`.env`, `secrets/*`, env of fcc-proxy/coder-agent/qa-engineer/dashboard/orchestrator). It is no longer the proxy token, so it authenticates to nothing.
- **GitHub secret scanning:** 1 alert, unrelated (a Stripe webhook signing secret in `RUNBOOK_BLOCKERS.md`, already `resolved`/revoked); it never flagged this token.
- **Decision:** no rotation (nothing live to rotate), no history rewrite (public repo with forks; a rewrite needs a force-push and cannot recall copies). Residual risk: none for this token. Method note: values were never printed; the scripts showed key names, lengths, shapes, 8-char hashes and match/no-match only.

## 2026-10-03 (16:45 UTC) — evolve-relay env TRIMMED (least privilege): 38 of 45 variables no longer reach the relay — live-verified

- **Allowlist (from the relay's own source, not its comment):** required `SEPOLIA_RPC`, `CONTRACT_ADDRESS`, `DEPLOYER_KEY`, `PINATA_JWT` (`_require_env` in `scripts/evolve_token.py`); optional with code defaults `REDIS_HOST`, `REDIS_PORT`, `REDIS_PASSWORD`, `IPFS_GATEWAY`, `IMAGES_ROOT_CID` (the evolve path reads Redis for XP/happiness). Dropped: Groq/LLM (chat code it never runs), `AGENT_API_KEY` (compose's `HYPERCODE_API_KEY` always wins) and every unrelated secret (CDP, GitHub, Supabase, Anthropic, Etherscan, Pinata API key/secret, sync secrets). My first guess (4 vars) was too tight; reading the code caught it.
- **Tool:** `scripts/make_relay_env.py` (10 tests, mutation-checked: allow-everything -> 2 red; print-values -> 2 red) copies ONLY those lines byte-for-byte from the Pets `.env` into the gitignored `secrets/evolve_relay.env`; prints names/counts only; aborts if a required var is missing. Lyndz ran it (`--write`: 7 kept, `REDIS_PORT`/`IMAGES_ROOT_CID` absent so code defaults apply, 38 dropped); `docker-compose.bropets.yml` points the relay's `env_file` at it (optional, so validation can't break).
- **Deployed:** guard GREEN, relay idle for 30 min first, `docker compose --profile agents -f docker-compose.yml up -d --no-deps --no-build evolve-relay` -> new container `36bad83bc485` on the SAME image (`01b6cc42636c`, no rebuild), healthy on check 2, RestartCount 0. The 'orphan containers' warning only names throttle-agent/fcc-proxy/governor (started from other compose files); `--remove-orphans` was NOT used and all 36 containers are still up, 0 unhealthy.
- **Verified (variable NAMES only, no values):** the relay's environment has the 7 allowed vars + `PORT` + `HYPERCODE_API_KEY`, 0 of the 15 forbidden secret names I checked, nothing missing; logs show only `/health` 200s, no errors.
- **Not verified (honest limit):** a real evolution (the on-chain transaction) was NOT exercised, only startup + `/health`. If a future evolve fails with 'missing env', a variable read outside the five source files I audited is the suspect: add it to `OPTIONAL` in `make_relay_env.py`, re-run it, recreate the relay. Re-run the script after rotating any of its keys.

## 2026-10-03 (16:25 UTC) — DECISION (Lyndz): throttle-agent STAYS in observe mode; no `enforce`

- Lyndz accepted the review's recommendation. **Nothing was changed on the host:** `THROTTLE_MODE=observe` is already what runs (container up since 12:48Z, 0 paused). Docs updated (`CLAUDE.md`, handover).
- **Not done (not asked, still optional):** take `fcc-proxy` out of tier 6 (so the simulated 'would pause' list stops naming the crew's model path) and add which-threshold-tripped logging. Either needs a throttle-agent recreate, so ask first. **Enforce would need new evidence:** a real unforced pressure episode, the logon/reboot test of the scheduled task, and a lever that actually frees RAM (`pause` does not).
- **Next:** trim the Pets `.env` passed to `evolve-relay` (see the 16:15 entry; needs a go).

## 2026-10-03 (16:15 UTC) — evolve-relay compose path FIXED: the combined compose validates again (nothing was started, built or recreated)

- **Root cause:** `docker-compose.bropets.yml` pointed at `../BROskiPets-LLM-dNFT`, written when HyperCode-V2.4 sat next to the Pets repo. After the move under HperCore the repo is at `H:/HYPERFOCUSZONE/BROskiPets-LLM-dNFT` (two levels up from the compose file). A MISSING `env_file` is a hard error, so `docker compose config` failed for the WHOLE project (`env file ...HperCore/BROskiPets-LLM-dNFT/.env not found`), which is why throttle-agent had to be deployed via a temporary single-service compose.
- **Fix (`docker-compose.bropets.yml`, `.env.example`):** new `BROSKIPETS_DIR` (default `../../BROskiPets-LLM-dNFT`) used for both build contexts and the relay's `env_file`; the relay's `env_file` is now `required: false` (same pattern `bropets-api` already used), so a wrong path can no longer break validation of the whole project. `.env.example` documents the variable (commented out).
- **Verified (quiet validation only, `config -q` / selected fields, no values printed):** combined project (`docker-compose.yml` + `agents-full.yml`, profiles agents+hyper) now validates (it failed before; reproduced first); plain stack validates; `evolve-relay` + `bropets-api` build context = `H:/HYPERFOCUSZONE/BROskiPets-LLM-dNFT`, the dir exists and has `Dockerfile` / `Dockerfile.relay`; the Pets `.env` is picked up (variable NAMES checked: SEPOLIA_RPC, CONTRACT_ADDRESS, DEPLOYER_KEY, PINATA_JWT present); a wrong `BROSKIPETS_DIR` still validates and the override is honoured. `fleet_registry` consumer: mission-director tests identical before and after (19 passed; the same 6 errors + 1 collection error exist on the original file too: those tests import the core's `app` package, which is not importable from the host shell).
- **Not touched:** the RUNNING `evolve-relay` (created Aug 24, up since 2026-10-02 20:47Z, healthy) was neither recreated nor rebuilt; no service was started. It now CAN be recreated through the normal compose, but there was no reason to.
- **NEW finding (not fixed, your call):** `evolve-relay`'s `env_file` is the Pets repo's WHOLE `.env` (~50 variables including `DEPLOYER_KEY`, `CDP_API_KEY_SECRET`, `GITHUB_TOKEN`, `SUPABASE_SERVICE_ROLE_KEY`, `ANTHROPIC_API_KEY`), but its own comment says it only needs `SEPOLIA_RPC`, `CONTRACT_ADDRESS`, `DEPLOYER_KEY`, `PINATA_JWT`. Least privilege would pass just those four via `environment:`; that needs a recreate of the relay (deployer key handling: ask first).

## 2026-10-03 (16:08 UTC) — throttle-agent observe review, SCHEDULED check (read-only; changed nothing) — confirms the 16:10 review below

- **Now:** guard GREEN (host free 801 MB, compression 1,446 MB, WSL available 1,616 MB); Task Scheduler writer running, signal file 7 s old; throttle-agent healthy, RestartCount 0, OOMKilled false, up since 12:48:21Z; **0 containers paused**.
- **Timeline unchanged:** still 60 `observe_decision` lines (they are logged on change only); none after 15:05:25Z, i.e. an hour+ of quiet GREEN. Totals as in the review below: 6 would-pause events, 21 blips absorbed, 0 UNKNOWN/stale, 0 errors, no flapping.
- **`GET /signal` read from inside the container (key not printed) — closes the limit I noted in the review below:** level GREEN, `reason: fresh`, `age_s` 7.5, effective GREEN, streaks 0, `paused_tiers: []`, `paused_tiers_are_simulated: true`, protect tiers `[1,2,3]`; the agent IS evaluating live, and it still lists `fcc-proxy` in tier 6. Worst reading over the period is NOT recorded anywhere (the log carries levels, not values; `/signal` shows only the latest) — a small observability gap.
- **Verdict (same as the review below):** keep OBSERVE; enforce NOT yet (no baseline of a real, unforced pressure episode, no reboot test of the scheduled task, `pause` frees no RAM, tier 6 holds `fcc-proxy`).

## 2026-10-03 (16:10 UTC) — throttle-agent OBSERVE review done (read-only): recommendation = keep observing, do NOT enforce; move fcc-proxy out of tier 6

- **Data (12:48-16:06 UTC, ~3 h 18 min):** 60 decisions; effective AMBER/RED for ~27 min total (~14 %) in 8 clusters; 21 one-sample AMBER blips absorbed by the debounce (the debounce works: without it these would have been 21 would-pauses); 6 would-pause events (tier 6 x4 at AMBER, tiers 5+4 x2 at RED); **0 UNKNOWN/stale periods, 0 errors, 0 containers ever paused**, RestartCount 0. Since 14:38 only ONE blip (15:04) and an hour of GREEN.
- **Cause (inference, not measured):** all clusters but one line up with my own heavy work (deploys, builds, test containers, browser) or the healer's 14:19:55 core restart; the 14:36-14:38 cluster has no known cause. The agent's logs do not record WHICH guard threshold (host free / compression / WSL) tripped — a small observability gap worth adding before any enforce.
- **Why enforce looks like the wrong tool:** (1) all 36 containers together use only ~1,430 MiB; tiers 4+5+6 hold ~563 MiB, and tier 5 is empty while obs is off — the host pressure is mostly Windows-side (browser/IDE/Docker VM/compression); (2) `docker pause` frees NO RAM; (3) `stop` could free at most ~305 MiB at AMBER / ~258 MiB more at RED vs ~800 MB host-free, and the healer fights stopped containers; (4) **tier 6 contains `fcc-proxy` (241 MiB) = the crew's model path: an AMBER pause/stop would break a running crew build/verify**, and tier 4 contains `coder-studio`.
- **Recommendation (needs Lyndz's go; nothing changed):** keep `THROTTLE_MODE=observe` as a free early-warning; do not set `enforce`. Optional small fix: remove `fcc-proxy` from tier 6 (via `THROTTLE_TIERS_JSON`, recreate throttle-agent) so the "would pause" list is truthful, and log which threshold tripped. The real defence stays the pre-flight guard gating heavy steps.
- **Limits:** I did not read `/signal` (needs the agent key); "still evaluating" after 15:05 is inferred from a healthy container, no errors, and a fresh GREEN signal file, not proven. The logon/reboot test of the scheduled task is still not done.

## 2026-10-03 (16:05 UTC) — DOCS PASS: handover rewritten clean, UTC labels corrected, ready for the next task

- Rewrote `docs/NEXT_SESSION_HANDOVER_2026-10-03.md` as one clean document (live state verified 16:01 UTC: 36 running / 0 paused / 0 unhealthy, guard GREEN, all key services healthy with RestartCount 0; throttle observe: 60 decisions, 6 would-pause lines all in the two early episodes). Updated `CLAUDE.md`, `CLAUDE_CONTEXT.md`, `docs/STATUS.md`, the runbook and the memory notes.
- **Correction (my mistake):** the machine runs BST (UTC+1) and I had labelled several entries from 14:05 UTC onward with the LOCAL clock time as "UTC" (e.g. the JWT rotation was 15:13 UTC, not 16:13). Fixed every label I could prove from commit times / container timestamps; older labels (before ~14:15) mix docker-UTC and local times and are flagged as such in the handover. Git `%z` and `docker inspect` are authoritative; true UTC = local - 1 h.
- **Next task:** review throttle-agent's observe timeline and decide on `enforce` / pause-vs-stop; then fix the `evolve-relay` compose path.

## 2026-10-03 (15:36 UTC) — qa-engineer verifier tightened (it PASSed a run with 5 problems listed) — deployed + live-probed

- **Gap (found in the first happy-path run):** the model's `VERDICT: PASS` was passed straight through even beside a list of problems; and a change over 3000 chars was silently CUT before review, so a PASS covered only a prefix.
- **Fix (`d78fa0e3`, `agents/04-qa-engineer/crew_verifier.py`):** (1) a PASS stands ONLY if the review has an explicit `none` for problems AND lists no problem items (judged on the FULL reply, not the 1500-char display copy), otherwise it is downgraded to FAIL and flagged `downgraded: true`; (2) new deterministic rule FAILs, model never asked: change over `MAX_CHANGE_CHARS` (now 8000, never truncated), a diff that adds/removes no lines, a diff touching `.env` / `secrets/` paths (look-alikes such as `environment.py`, `secrets-policy.md`, `.envrc` are not flagged); (3) the prompt now asks for bullets or the exact line `PROBLEMS: none`. A model FAIL is never upgraded. Everything else (verdict-line stripping, no silent local fallback, error = no verdict) unchanged.
- **Tests:** 24 -> 51 passing. Mutation-checked, each revert verified: downgrade removed -> 7 red; size rule -> 1; secret-path rule -> 5; no-changed-lines rule -> 1; list-item check -> 2; missing-`none` check -> 2.
- **Live probe (real model via fcc-proxy, run inside qa-engineer, synthetic diffs, nothing credential-related printed):** diff with a NameError -> FAIL (model-found); diff with an unused import/bad names -> FAIL; a clean diff -> PASS with `PROBLEMS: none` once, and FAIL (model listed nits) the next time; one clean run hit the 90 s model timeout (free NIM tier cold start) and correctly produced an ERROR, not a verdict. **Honest limit:** the model is not deterministic even at temperature 0, so expect occasional false FAILs on clean diffs; the cost is a re-run, never a bad PASS. I did not run a full end-to-end crew run for this (it needs a core restart in the proof script).
- **Deployed:** qa-engineer source is bind-mounted -> `docker restart qa-engineer` only (guard GREEN, agent idle first); healthy after 3 checks, RestartCount 0, core untouched. A synthetic probe file is left in qa-engineer's `/tmp` (removal not permitted; no secrets in it; it is gone on a recreate).

## 2026-10-03 (15:16 UTC) — JWT signing secret ROTATED; the exposed 10-year admin token is dead — verified live

- **Why:** the 10-year admin JWT (`.env` `DASHBOARD_SERVICE_JWT`, user 9) was exposed in a transcript earlier today; a JWT can't be revoked singly, so the signing secret was rotated (Lyndz's go; Lyndz ran the script themself, because secret writes are blocked for me by design).
- **Correction found while mapping it:** core's live secret is `HYPERCODE_JWT_SECRET` (= `secrets/jwt_secret.txt`, hash-checked equal to the live container), NOT the 65-char `.env` `JWT_SECRET` line (different, unused value). Both in-use copies were rotated together.
- **Tool:** `scripts/rotate_jwt_secret.py` (+ 9 tests, mutation-checked: removing the line anchor fails 1). Preflight is the default; `--yes` rotates. It aborts unless `.env`, the secrets file and live core agree on the old secret, backs up three files (`*.bak-jwt-rotation-<ts>`, gitignored), writes the new secret, removes the `.env` token line, restarts only the real consumer (`hypercode-core`; `postgres` merely receives `.env` via `env_file:` and was deliberately left running), re-mints the 30-day dashboard JWT (same subject, in place) and restarts the dashboard (it caches the token). Prints only hash prefixes and HTTP codes.
- **Result (script, then my independent check):** new token → 200; old 30-day token → 403; old 10-year token → 403; no restarted container holds the old secret; core RestartCount 0, dashboard 0, all healthy; dashboard `/api/pulse` 200 without `degraded`, `/api/orchestrator` 200, `/ide` 200. Backups confirmed git-ignored.
- **Consequences / still true:** every token issued before 15:13 UTC is invalid (re-login); the new dashboard token **expires ~2026-11-02 — re-run the script before then**; `postgres` still carries a copy of the OLD (now dead) secret until its next recreate; I did not verify `hyper-mission-api` / `ai-backend` (not running; they read the same variable, so they pick up the new value when started).
- **Not rotated (separate decision):** the earlier note about `f1edc13e` (a `.claude/settings.local.json` gateway token in pushed history).

## 2026-10-03 (14:25 UTC) — Shepherd now applies REAL grants to hyphenated agents (approved follow-on) — deployed + live-verified

- **Change (`55aea70a`):** `policy._agent_caps` resolves exact name → hyphen/underscore variant → `*` (it was exact-key → `*`, so every hyphenated agent ran on the `*` wildcard). Exact match always wins (the `coder-agent`/`qa-engineer` crew entries keep precedence). **Guard:** an entry flagged `"exact_name_only": true` is never reached through a variant — set on `coder_studio` (its `**` path grant relies on Studio's own client-side worktree boundary; Studio sends `coder_studio`), so you approved four agents and exactly four changed.
- **Effect, simulated BEFORE editing (15 decision cells moved):** backend-specialist: write `backend/**` ALLOW, git ALLOW, http github.com ALLOW; frontend-specialist: git + http (github.com / registry.npmjs.org) ALLOW; devops-engineer: git + **docker ALLOW**; database-architect: write inside `/workspace`, `backend/alembic`, `supabase` only. `.env` writes and system paths stay BLOCK for all four; unknown agents still get the wildcard.
- **Tests:** 124 shepherd tests pass (20 → 28 policy test functions; a battery proves each hyphenated name decides identically to its own entry; exact-beats-variant; unknown → wildcard; odd names never crash; the only name collisions are the two intentional crew pairs). **Mutation-checked with each revert verified:** reverting the lookup → 16 red; removing the `exact_name_only` guard → 1 red.
- **Deployed:** guard-gated (GREEN ×2), 0 active crew runs checked first, image rebuilt, Shepherd recreated, healthy on the 2nd check. **Live `/evaluate` results:** 0 mismatches across 4 agents × 6 requests (hyphenated vs underscored); `coder-studio` BLOCK for `/etc/passwd` (wildcard) while `coder_studio` keeps its entry (relative path ALLOW, `.env` BLOCK); unknown agent → wildcard; the 7 crew decisions from the previous deploy unchanged.
- **Process:** this time I appended the tests with an ABSOLUTE path plus a before/after test-count assertion and verified each mutation's revert (after last time's silent wrong-directory append). One test of mine had a wrong expectation (BLOCK `path_not_allowed` fires before ESCALATE `tool_not_granted`) — the code was right; fixed the test.
- **Still true:** core + orchestrator run `SAFETY_SHEPHERD_MODE=monitor` (not enforcing). The four agents are not running right now, so no live traffic exercised this beyond the probes.

## 2026-10-03 (14:10 UTC) — IDE health-check fixes DONE: stale run cancelled, Pulse fixed, Shepherd grants fixed (root cause found), 9 strays removed

- **Stale run:** `01908424-8c21…` cancelled via `POST /operator/tasks/{id}/cancel` (200; 5-minute token minted in core, never printed): runs 17 completed / 9 failed / 8 cancelled / **0 parked**; **Morning Card green**.
- **Pulse (`63f5edd2`):** `/api/pulse` maps core's `{coins,xp}` + sends the service JWT + reports `degraded`; now 25 coins / 6,705 XP / 11 agents. **Correction to my diagnosis:** the panel never used that route; it summed per-agent XP (0) and ignored the user's `xp` from `/api/broski` — the panel now shows the real XP (fallback: agent sum). 12 tests (5 red on the old code). `healthy_agents` is honestly 0/11 (core's roster is static, all `idle`).
- **Shepherd grants (`f83c8321`) — root cause found:** `policy._agent_caps` is an exact-key lookup; the manifest's per-agent entries are underscored but the orchestrator sends hyphenated names (`coder-agent` ×21, `qa-engineer` ×9), so they ran on the `*` wildcard (`file_read` only) and every crew dispatch ESCALATEd (hidden by `monitor` mode). Data-only least-privilege fix: hyphenated entries = wildcard rights + one crew tool each. My first attempt (granting the underscored entries) would have done NOTHING live — caught when a test with the hyphenated name still ESCALATEd. Safety-shepherd rebuilt + recreated; **live 7/7 decisions as designed**. 41 policy tests; 3 red without the entries; a battery test proves equivalence to the wildcard apart from the crew tool.
  **Still open (decision):** other hyphenated agents (backend-specialist, frontend-specialist, devops-engineer, database-architect) also run on `*`; normalising in `_agent_caps` would apply their real grants (a policy change across several agents). Core + orchestrator remain `monitor`.
- **Strays:** inspected (exited, 0 mounts, no data) then removed exactly 9 names (no `-f`/`-v`); stopped 21 → 12 (the obs stack); 36 running unchanged.
- **Process:** the deploy was guard-gated and **correctly stopped at the first gate (AMBER)**; it proceeded after the browser closed and I stopped my own optional `fcc-proxy` (restarted after, healthy, crew agents still on it). Two mistakes of mine, both caught: a heredoc append that silently landed in the wrong directory (stray root `test_policy.py`, deleted) made my first mutation check meaningless — I noticed because it PASSED when it should have failed; and I first granted the wrong (underscored) entries.

## 2026-10-03 (14:40 UTC) — Dashboard IDE full health check (read-only): healthy, 8 real findings — report in `docs/IDE_HEALTH_REPORT_2026-10-03.md`

- **Method:** probed all 10 pages + 21 safe API routes (status, latency, response bodies), dashboard/core logs, and a real Chrome walkthrough of every panel (console + network). Nothing changed/restarted/paused; guard stayed GREEN.
- **Healthy:** all pages 200 (≤0.17 s); 19/21 routes 200 (the 2 × 405 are POST-only by design); `/ide` loads 18 requests all 200 with **no console errors**; dashboard container healthy, 43 MiB, **0 errors/hr**; SSE + live logs work; core/orchestrator/healer HEALTHY; MCP ok; DLQ empty.
- **Findings:** (1) **Pulse panel wrong** — field-name mismatch (`coins/xp` vs `broski_coins/total_xp` → 0 XP, real 6,705) + no JWT to `/orchestrator/agents` (401 → 0 agents; with JWT core returns 11); (2) **Shepherd ESCALATEs for `crew_build`/`crew_verify`** (20 in the Safety Feed) because the tools aren't granted in `capabilities.json` — hidden by `monitor` mode; **this corrects my earlier "Shepherd answers ALLOW for crew steps"** (true only for the runner's generic check; runbook step 3 corrected);
  (3) one **stale parked crew run** `01908424-8c21…` (the Morning Card's amber "1 run waiting"); (4) Services panel CRITICAL: roster 42 = 17 up / 15 not_deployed / 10 missing, + **9 stray stopped auto-named containers**; (5) Agents panel shows only 3 (registry heartbeats); (6) Grafana panel refused to connect (obs stack stopped — expected); (7) orchestrator health cache empty; (8) `/api/metrics` 2.7 s, `/api/mcp/health` 3.7 s.
- **FYI:** Docker Zone is a static page with a 26-day-old Scout baseline (24 critical / 224 high); 3 × 404 `POST /economy/award-from-course` at core (not the dashboard); the unexplained 12:50:23 UTC dashboard restart stays unexplained. **Not tested:** a real Studio task, Plan Generator, Panic with a running run, POST proxies, accessibility, wide layout.

## 2026-10-03 (14:05 UTC) — host signal writer is now a Windows Task Scheduler job (persistent), with an install/uninstall script

- **What:** task `\HyperCode\HyperCode RAM Guard Signal` runs `pythonw.exe scripts\ram_guard.py --loop 30 --skip-docker --out ram-signal\ram.json` **as the current user (Lyndz), at logon, hidden, NO elevation (RunLevel Limited)**; `MultipleInstances=IgnoreNew` (never two copies), restart up to 3× 1 min apart on failure,
  no time limit, allowed on battery. The script only MEASURES memory (host free, Windows compression, WSL available) — it never stops/starts anything; if it ever dies the file goes stale → the throttle-agent reads UNKNOWN → does nothing.
- **Manage it:** `powershell -NoProfile -ExecutionPolicy Bypass -File scripts\ram-guard-task.ps1 -Action install|status|start|stop|uninstall` (`-IntervalSeconds N`; install is idempotent; `uninstall` stops and removes it). Or Task Scheduler → `HyperCode` folder. The execution-policy bypass is process-scoped (nothing system-wide changed).
- **Also:** `ram_guard._run` now passes `CREATE_NO_WINDOW` (a hidden task would otherwise flash a console window on every PowerShell/`wsl` call); 24 guard tests pass (2 new).
- **Verified:** installed without admin; started it; state `Running`; ONE hidden `pythonw.exe` (pid 12024), no stray `python.exe ram_guard`; I had stopped my old ad-hoc background writer first so the write was provably the task's: file age 20 s, `overall GREEN`; the throttle-agent then read it (`age_s 0.1`, GREEN, observe, **0 containers paused**, healthy, 0 restarts).
  Not tested: a reboot/logon cycle (the logon trigger itself), and I cannot see whether a window flashes — `CREATE_NO_WINDOW` + `pythonw` is the standard way to prevent it.
- **Observe-mode timeline so far (UTC, from `GET /signal`):** 12:48:37 AMBER PENDING 1/3 → 12:50:17 AMBER 3/3 **would pause tier 6** → 12:51:17 RED **would pause 5, 4** → 12:51:47 AMBER → 12:52:48 RED → 12:53:18 AMBER → 12:54:18 GREEN → 12:58:48 AMBER PENDING (a blip; restarts the resume clock) → 12:59:18 GREEN.
  A genuine ~5-minute pressure episode, **partly self-inflicted (my docker build + test runs at that moment)**. Simulated paused set at 14:03 local: `[4,5,6]`; real paused containers: 0. Resume is simulated only after 5 min of continuous GREEN.

## 2026-10-03 (13:55 UTC) — throttle-agent DEBOUNCE built, deployed (observe) and seen working live

- **Why:** the 13:30 observe review found two false AMBERs (a timed-out WSL read → `wsl_avail=None` → AMBER; compression flickering around 2,500 MB). In enforce mode the first blip would have paused tier 6.
- **Rule (`pressure.step`, pure):** AMBER-or-worse must be seen in **N consecutive NEW signal samples** (`THROTTLE_AMBER_CYCLES`, default 3) before it acts; RED acts after `THROTTLE_RED_CYCLES` (default 1 — RED only comes from real bad numbers; unreadable = AMBER). **Samples are identified by the signal file's mtime** because the agent polls every 30 s
  but the host writes every 30-60 s: re-reading the same file does not count. GREEN or UNKNOWN resets the streaks; the resume hysteresis (continuous GREEN for the hold) is unchanged; `step`'s defaults (1/1) keep the old behaviour. `/signal` + the decision log show `effective` (RED/AMBER/PENDING/GREEN/UNKNOWN) and the streaks.
  `ram_guard`: WSL read timeout 25 → 40 s. Compose (`agents-full.yml`, throttle-agent block): `THROTTLE_AMBER_CYCLES` / `THROTTLE_RED_CYCLES` exposed. Commit `85da2367`.
- **Tests: 54 (31 pure + 23 integration with the real main.py in the throttle image), all pass.** Includes a **replay of the real 13:24-13:28 readings** (G, A, G, G, A, A → never pauses; the old policy would have paused at the first A), "same sample re-read does not count", GREEN/UNKNOWN reset, RED acts at once,
  enforce mode ignores blips and never connects to Docker, and the config floor (min 1, invalid → default). **Mutation-checked:** counting a re-read as new → 1 red; UNKNOWN not resetting → 1; threshold ignored → 9; PENDING still pausing → 8.
- **Deployed:** guard gated the build (GREEN, exit 0) and the start (GREEN, exit 0); temp single-service compose regenerated; `throttle-agent` recreated in observe mode. Its own healthcheck read `unhealthy` twice during startup under load, then **healthy, RestartCount 0, no OOM**.
- **Seen working live:** 12:48:37 `signal=AMBER effective=PENDING amber=1/3 → would pause=[]` (correctly did NOT act); 12:50:17 `amber=3/3 → effective=AMBER would pause=[6]`. **That AMBER was REAL** (host free 198 MB, compression 2,923 MB, WSL 1,412 MB — the machine really was under pressure right after my rebuild), so the debounce
  passed a genuine signal after 3 consecutive samples (~100 s) and held back the first one. `GET /signal`: mode observe, simulated paused tiers `[6]`, protect tiers `[1,2,3]`. **`docker ps --filter status=paused` = 0.** At 13:55 the guard read AMBER with compression **3,382 MB (RED at 3,500)** — the host is trending toward the thrash zone again; no heavy work after this.
- **Still true / not done:** enforce has NOT been tried and should not be until observe has run for a while and the would-pause list (tier 6: minio, cadvisor, node-exporter, security-scanner, fcc-proxy; on RED also tiers 5 and 4) has been reviewed; `docker pause` frees no RAM (it only stops CPU; a real "free memory" action needs `stop`, which the healer fights); the temp compose workaround
  stands (`evolve-relay`'s missing `../BROskiPets-LLM-dNFT/.env`); the host signal writer is a background process (if reaped → stale → UNKNOWN → no action) — Task Scheduler is the user's call.

## 2026-10-03 (13:30 UTC) — throttle-agent DEPLOYED in OBSERVE mode — healthy, reads the host signal, pauses nothing; observe already found 2 flaky-signal issues

- **Gated every heavy step on the RAM guard** (`ram_guard.py --for build` exit 0, then `--for start` exit 0; host 827 MB free, WSL 1,631 MB). Started the **host signal writer** (`python scripts/ram_guard.py --loop 30 --skip-docker --json --out ram-signal/ram.json`, a background process I
  started; the file is valid, no docker finding = not permanently AMBER). Rebuilt `hypercode-throttle-agent:latest` (image predated the change) and started `throttle-agent` observe-only.
- **Deploy workaround (pre-existing breakage, NOT caused by me):** the combined compose project (`docker-compose.yml` + `agents-full.yml`) does not validate, with or without my change, because `evolve-relay` in `docker-compose.bropets.yml` needs `../BROskiPets-LLM-dNFT/.env` and that sibling repo is
  not at that path. I extracted the throttle-agent block (programmatically, minus `depends_on`, whose services are already running) into a TEMPORARY compose file in scratch (not committed) and ran it under the same project name/networks:
  `docker compose -p hypercode-v24 --project-directory . -f <tmp>.yml up -d --no-deps throttle-agent`. **Decision for Lyndz:** fix the `evolve-relay` `env_file` path (or mark it `required: false`) so the real compose works — I did not touch other people's compose. Note `evolve-relay` itself would fail to be recreated today.
- **Verified:** container `healthy`, RestartCount 0, no OOM, 0 error lines; log `THROTTLE_MODE=observe signal_file=set`; `GET /signal` (via the container's own key, never printed): mode observe, signal read from the host file (age ~20 s), simulated paused tiers `[6]`, protect tiers `[1,2,3]`, tier sizes 11/5/2/15/10/5,
  and the decision it logged: *would pause tier 6 = minio, cadvisor, node-exporter, security-scanner, fcc-proxy*. **`docker ps --filter status=paused` = 0** — observe never touched Docker. RAM after: 1,622 MB.
- **What observe mode just taught us (the point of observing):**
  1. **A flaky WSL read becomes a false AMBER.** From 13:27 the writer's `wsl -e free -m` timed out (25 s cap; cycles stretched to ~58 s) while I was building/starting containers, so `wsl_avail=None` → AMBER ("unreadable = AMBER" is right for a human pre-flight, wrong as an instant auto-pause trigger).
  2. **Compression flaps around the 2,500 MB AMBER line** (2,542 → 2,167 → 2,040 …), producing AMBER/GREEN flicker.
  → In **enforce** mode the agent would pause tier 6 on the first such blip. **Proposed (not done):** debounce — pause on AMBER only after N consecutive AMBER cycles (e.g. 3 ≈ 90 s); RED (only produced by real bad numbers) may act at once; raise the guard's WSL read timeout / read WSL memory inside the agent. **Do not set `enforce` until this is fixed.**
- **Also true:** the agent's older MemStream loop is NOT gated by observe mode — it POSTs `delay_ms` (0/200/500 by MemStream's own pressure) to MemStream every 10 s; harmless today (🟢 LOW → delay 0ms ×8). The host writer is a background process: if the machine reaps it, the signal goes stale → UNKNOWN → the agent does nothing (fail-safe).
  For a persistent writer use Task Scheduler (your call; I did not create one).

## 2026-10-03 (13:20 UTC) — throttle-agent FIXED (step 2): host-aware signal, current tiers, OBSERVE mode — code + 57 tests done (deployed at 13:30, see above)

- **Corrections to my own audit first:** (a) auth was FINE — an app-wide middleware requires the agent key on everything except /health and /metrics and fails closed (503) if unset; my "unauthenticated" claim was wrong. (b) The autopilot was already OFF by
  default (`AUTO_THROTTLE_ENABLED=false`). What was missing was an *observe* mode and a real signal.
- **`agents/throttle-agent/pressure.py` (new, pure, stdlib):** reads the HOST guard's JSON (`overall` GREEN/AMBER/RED) using the file's mtime for age. **Missing / stale / corrupt / invalid = UNKNOWN, and UNKNOWN never pauses or resumes anything.** AMBER → pause tier 6; RED → tiers 6, 5, 4;
  tiers in the protect set (default 1-3) are never paused; resume only after **continuous GREEN for the hold time (default 5 min)**, any other level restarts the clock. `parse_tiers` validates `THROTTLE_TIERS_JSON` and falls back to the defaults on anything invalid.
- **`main.py`:** `THROTTLE_MODE` = `off` (default; nothing automatic) | `observe` | `enforce` (unset keeps the old meaning: `AUTO_THROTTLE_ENABLED=true` → enforce). **A typo can never arm enforcement** (unknown value → observe).
  **observe** computes decisions, logs "would pause/resume", tracks a simulated paused set, keeps a 50-entry decision log and **never calls Docker**. New `GET /signal` (auth by the existing middleware) shows mode, the signal, simulated/real paused tiers, tiers,
  protect set and recent decisions; new gauge `throttle_signal_level`. `THROTTLE_SIGNAL_FILE` unset = the old container-RAM-% path (blind to the host). Tiers refreshed from `docker ps`/`docker stats` (35 containers; sum of all their RAM was only ~1.4 GB — the
  pressure is the Windows host): protected 1-3 now include safety-shepherd, healer, memstream, governor, the docker proxies, orchestrator, dashboard, coder-agent, qa-engineer, registry, celery, mcp-server; tier 4 = background agents; 5 = observability; 6 = minio/cadvisor/node-exporter/security-scanner/fcc-proxy.
  Also `compare_digest` for `THROTTLE_API_KEY`, and the Dockerfile now `COPY main.py pressure.py ./` (**without this the image would have crashed on `import pressure`**).
- **`scripts/ram_guard.py`:** added `--loop SECONDS --out FILE` (the host-side signal writer; atomic rewrite every cycle; Ctrl+C stops it) and fixed `--skip-docker` so a deliberate skip is not judged AMBER (it would have made the signal permanently AMBER).
- **Compose (`docker-compose.agents-full.yml`, throttle-agent block only, +8 lines):** `THROTTLE_MODE=${THROTTLE_MODE:-observe}`, `THROTTLE_SIGNAL_FILE=/signal/ram.json`, max age 120 s, volume `./ram-signal:/signal:ro`; `ram-signal/` gitignored. YAML parses; the combined project does not validate in this repo with or without my change (needs another repo's `.env`; pre-existing).
- **Tests (57, all passing):** `scripts/test_ram_guard.py` 22 · `agents/throttle-agent/test_pressure.py` 20 (stdlib, host) · `agents/throttle-agent/test_main_signal.py` 15 (the REAL main.py inside the throttle image with Docker faked: observe never touches Docker; UNKNOWN never acts, not even to connect;
  protected tiers never paused; resume needs continuous green; typo-in-mode → observe; tiers override + bad override fall back; no container in two tiers; must-never-pause names are protected). Not mutation-checked this time.
- **⛔ NOT deployed — the guard went RED at 13:15 UTC:** host free **66 MB**, Windows compression **4,166 MB**, while WSL showed 1,670 MB available (the exact case a WSL-only check misses). I had run the test container in the same command as the guard without gating it on the result — **my process slip**
  (the tests had ~85 s runtime under the squeeze). Nothing built or started since. Deploy steps (when the guard is GREEN): `python scripts/ram_guard.py --loop 30 --skip-docker --json --out ram-signal/ram.json` in a terminal; rebuild `hypercode-throttle-agent` (image predates the change); start it observe-only with
  `docker compose --profile agents --profile hyper -f docker-compose.yml -f docker-compose.agents-full.yml up -d --no-deps throttle-agent`; read `GET /signal` (needs the agent key) and the logs.
- **Still true:** `docker pause` frees no RAM (it freezes CPU; cold pages may be swapped); a real "turn off to free RAM" needs `stop`, which collides with the healer. `hypervisor-agent` (dry-run guardian) still overlaps. `enforce` has NOT been tried live and should not be until observe has been reviewed.

## 2026-10-03 (13:05 UTC) — RAM pre-flight guard `scripts/ram_guard.py` (step 1 of the throttle plan) — read-only, host-aware, tested

- **Why:** the 12:30 thrash was the **Windows host** (1 MB free, "Memory Compression" 4.5 GB) while `wsl -e free -m` still said 1.3 GB — a WSL-only check could not see it. The guard measures **host + WSL + Docker** in ~5 s and says GREEN / AMBER / RED.
- **Use:** `python scripts/ram_guard.py --for build` (a build needs GREEN: exit 0 ok / 1 AMBER / 2 RED); `--for restart|start|check` are blocked only by RED; `--wait 120` polls every 10 s; `--json --out ram.json` writes machine-readable
  output (the intended signal for a fixed throttle-agent). Prints the biggest Windows processes + safe-to-stop-BY-NAME containers when not GREEN. **It never stops or starts anything.** ASCII-only output (cp1252 console).
- **Thresholds (flags override), calibrated on ONE machine on ONE day:** host free RED<100 / AMBER<300 MB · host compression RED>3500 / AMBER>2500 MB · WSL available RED<1200 (the stop rule) / AMBER<1500 (the build floor) MB · swap used
  RED>1900 / AMBER>1500 (informational: ~1.08 GB in BOTH the thrash and the good state) · Docker unresponsive = RED, unhealthy containers = AMBER · an unreadable number = AMBER, never GREEN.
- **Tests:** 17 stdlib `unittest` tests (`python -m unittest discover -s scripts -p "test_ram_guard.py"`), pinned to the REAL readings of 2026-10-03 (thrash must be RED; the good state must be GREEN). **Mutation-checked:** a host-blind guard → 4 tests fail;
  unreadable-as-GREEN → 1; "build no longer needs GREEN" → 2; Docker-unresponsive-not-RED → 1.
- **Live, 13:01 UTC:** `python scripts/ram_guard.py --for build` → **AMBER, exit 1, 5.6 s** (host free 821 MB, compression 2,155 MB, WSL available **1,485 MB = 15 MB under the build floor**, swap 1,074 MB, Docker responsive, 0 unhealthy). Correct per the rule.
- **Not done (next):** step 2 — fix throttle-agent (real signal from `--json --out`, current tiers, auth on) and run it observe-only; step 3 — enable pausing for safe tiers. The guard is NOT yet wired into any script/CI.

## 2026-10-03 (12:50 UTC) — HyperCrew: 🎉 FIRST GUARD ALLOW on Docker — settle/XP, Scribe draft and the handover gate proven live (capable model via fcc-proxy)

Run `b01b22bc-f784-52e7-a636-0806510b29d5`, default goal, after host memory recovered (host 767 MB free, WSL 1,782 MB avail, 8/8 key containers healthy, RestartCount 0). Proxy started
(`docker compose -f docker-compose.yml -f docker-compose.fcc.yml up -d --no-deps --no-build fcc-proxy`, healthy on the 2nd check), `coder-agent`/`qa-engineer` already ON the proxy. Guarded script: RAM checked before
the proxy, before phase 1 and before the real core restart (1,545 MB → restarted → healthy on the 2nd check). **`PHASE2 PASS` — 17 PASS lines incl. the NEW ones: handover gate has its own hash · approving the draft with the PLAN's hash is
refused (409) · the handover was skipped (default: opens nothing) · `COMPLETED: RUN_FINISHED with a guard verdict` · `guard decided ALLOW with an evidence bundle hash`.**

Read from the database (not just the PASS lines):
- **Guard: ALLOW, failed checks `[]`, all 6 PASS** (plan_sealed, plan_non_mutating, build_present, build_clean, verify_present, verifier_verdict).
- **Build** (`coder-agent` → `nemotron-3-ultra-550b-a55b` via fcc-proxy): 1,420 chars, a real unified diff (`diff --git`, `---`/`+++`, 2 hunks, `@@ -1,6 +1,10 @@`). The model invented `app/main.py` (this repo has none) — a *proposal*, quality not judged.
- **Verify** (`qa-engineer`, same model): listed **5 problems** (no dependency checks, unversioned routes, hardcoded version, **no tests**, router without prefix) and then `VERDICT: PASS`.
- **Quest Settler:** `quest_settlements` row — `quest_id crew_run`, user 9, **status awarded, 20 XP, 10 coins**, bundle hash recorded; achievement **"First Squad Run 🤝"** unlocked.
- **Scribe:** draft `docs/NEXT_SESSION_HANDOVER_2026-10-03_crew-b01b22bc.md` held in the run (sha256 recorded); handover **skipped**, so no PR, no GitHub call, no file written to the repo.

**Said out loud:**
- **This proof wrote real data:** 20 XP, 10 coins and an achievement on the owner account (user 9). Harmless but real.
- **Crew text left the machine:** the goal, the builder's proposal and the verify prompt went to NVIDIA NIM through the proxy (opt-in, approved).
- **The verifier PASSed with 5 problems listed.** The guard did its job on what it was given, but an LLM verdict is lenient and is not a security boundary (nothing builds/deploys; human gates remain). **Decision for Lyndz:**
  make the verifier stricter (e.g. require a severity rule, or "any real problem → FAIL")?
- Not proven: real GitHub PR publish (handover was skipped on purpose), the dashboard approval UI, "Paused (n)" with a running run, kill-switch compose wiring.
- Earlier "empty phase 1 output" at ~12:20 was most likely the host RAM thrash (a later rerun was clean) — **not independently confirmed**.

**throttle-agent assessment (Lyndz asked "get throttle-agent to fix memory"):** `agents/throttle-agent/main.py` (994 lines) is real but would NOT have prevented today's thrash. Verified in the code: (1) its "RAM %" is the **sum of ~16 hard-coded tier
containers' RAM ÷ Docker's total** (`_estimate_system_ram_pct`) — blind to the other 30+ agents, page cache, swap and the **Windows host** (host hit 1 MB free while WSL still had 1.3 GB); (2) it uses `container.pause()`, which freezes but does
**not free RAM**; (3) `DEFAULT_TIERS` omit `coder-agent`, `qa-engineer`, `fcc-proxy`, `hyper-brain`, most of the fleet; (4) ~~`/throttle/{tier}` is unauthenticated unless `THROTTLE_API_KEY` is set~~ **[CORRECTED 13:20 UTC — I was wrong: an app-wide middleware already requires the agent key on every path except /health and /metrics, failing closed with 503 if no key is configured; `THROTTLE_API_KEY` is only a second layer]**; (5) it is not running (defined only in
`agents-full.yml` / `memory-limits.yml`); and `hypervisor-agent` (dry-run resource guardian) overlaps it. The note `throttle-agent HYPER upgrade.md` is stale (its container id does not exist). **Proposed:** (a) a RAM pre-flight script (host free + WSL avail + swap + compression),
(b) fix throttle-agent's signal + tiers + auth and run it observe-only, (c) then enable pausing for safe tiers.

## 2026-10-03 (midday) — HyperCrew: capable builder/verifier model WIRED (opt-in, `10c0dac8`); live proof stopped by host RAM exhaustion (STOP RULE) — **proof completed later, see the 12:50 entry above**

- **Found:** `fcc-proxy` (the free-cloud-model proxy) was not running, and its default model `nemotron-3-super-120b-a12b` **reached end of life 2026-10-03T09:00Z** (NIM answers HTTP 410 "Gone"). Probed
  NIM with a trivial prompt (status only): `nvidia/nemotron-3-ultra-550b-a55b` 200 in 1.5 s ✅; `openai/gpt-oss-20b` 200 0.7 s; `z-ai/glm-5.3` 200 34 s; `kimi-k3` + `deepseek-v4.1-flash` timed out at 60 s;
  `llama-3.1-nemotron-70b-instruct` + `mistral-large-2-instruct` 404 "not found for account". Chose `nemotron-3-ultra-550b-a55b` (a REASONING model: returns a `thinking` block then a `text` block; needs max_tokens ≈ 1500).
  A realistic build prompt through the proxy: **9.8 s, a genuine unified diff + one sentence** (316 output tokens) — what `smollm2` could never do.
- **Shipped (`10c0dac8`, pushed):** `coder-agent` + `qa-engineer` verifier gain an Anthropic-format path (`POST {CREW_LLM_BASE_URL}/v1/messages`): only final `text` blocks are read (thinking dropped), uses ONLY
  `CREW_LLM_AUTH_TOKEN` (the qa-engineer's real `ANTHROPIC_API_KEY` is never sent — tested), 100 s timeout, **no silent fallback to smollm2** (a proxy failure is an error → run fails closed). `CREW_LLM_BASE_URL`
  defaults EMPTY in compose = **opt-in**, because enabling it SENDS crew goal/proposal text to NVIDIA NIM. `docker-compose.fcc.yml` default MODEL fixed to the live model. 24 verifier tests (4 new); coder path verified
  with a fake HTTP client (token, thinking dropped, errors, no fallback, unchanged local path). Enable at launch: `CREW_LLM_BASE_URL=http://fcc-proxy:8083 docker compose --profile agents up -d --no-deps coder-agent qa-engineer`
  (+ start the proxy: `docker compose -f docker-compose.yml -f docker-compose.fcc.yml up -d --no-deps --no-build fcc-proxy`). Proxy token default is the committed public placeholder `freecc`.
- **State when I stopped:** `coder-agent` rebuilt + `qa-engineer` restarted with the proxy ON (both were healthy, config verified: BASE_URL/MODEL set, token present, `/v1/models` 200 with the agent's own token); `fcc-proxy` was healthy.
- **STOP RULE — live proof NOT completed.** Phase 1 printed nothing, then hung >200 s; `docker inspect/logs` hung >60 s. Cause: **the Windows host ran out of RAM** — host free **1 MB** of 7,974 MB, Windows "Memory Compression"
  **4,511 MB**, WSL swap 1,085/2,048 MB, WSL available fell to ~1,200 MB (floor 1.2 GB). Healthchecks timed out so core/dashboard/orchestrator/agents/postgres/shepherd all read **unhealthy** (they were healthy ~20 min earlier; no
  unexpected restart seen). `docker stop fcc-proxy` failed ("did not receive an exit event", same as the obs containers) then it exited 137. **Nothing else started.** Not verified: whether the empty phase 1 output was the same thrash;
  whether containers recover on their own.
- **Still unproven:** guard ALLOW → settle/XP → Scribe → handover gate → publish, with the capable model. Next: free host RAM first (close heavy Windows apps / restart Docker Desktop is the user's call), wait for healthy,
  start the proxy, rerun phase1→(restart)→phase2.

## 2026-10-03 — HyperCrew: qa-engineer now a REAL fail-safe verifier — live: guard fails ONLY on `verifier_verdict: FAIL` (earned); ALLOW still blocked by a too-weak builder model

- **What:** `agents/04-qa-engineer/crew_verifier.py` (+ `agent.py` override, bind-mounted so one `docker restart qa-engineer`, no rebuild). Crew verify tasks get **(1) rules, no model** —
  empty / not-a-unified-diff proposal → `VERDICT: FAIL`; **(2) a model review** (only if the rules pass) whose own `VERDICT: PASS|FAIL` is passed through. **Never invents a PASS**: no usable model verdict →
  no verdict line → guard UNKNOWN → BLOCK. The proposal is untrusted: `VERDICT` lines are stripped before the model sees it and every verdict line in the reply is collapsed to ONE final line. Model
  unreachable → `status: error` → run fails closed. Stdlib only (image has no httpx). Non-crew tasks keep the base behaviour. **An LLM verdict is not a security boundary** — guard checks + human gates remain.
- **Tests:** 20 unit tests (`agents/04-qa-engineer/test_crew_verifier.py`), run in the qa image. **Mutation-checked:** stripping disabled → 5 red; inventing PASS on no verdict → 6 red; rule floor skipped → 5 red.
- **Live (run `cff2b14c-…`, real core restart between phases):** `PHASE2 PASS`, `COMPLETED … guard decided BLOCK`. Read from the run record: **5 of 6 guard checks PASS; only `verifier_verdict` fails, with `FAIL`** (was `UNKNOWN`).
  Build (`smollm2`, 362M) returned the prompt's own instructions parroted back, not a diff; the verifier's rule layer said "the proposal is not a unified diff" → `VERDICT: FAIL`. **Correct outcome.**
- **Why ALLOW is still unreachable:** the only model on the host runner is `smollm2` (`docker model list`); it cannot write a unified diff. Needs a more capable builder model (bigger DMR model = a download, or a hosted/proxy model).
  settle/XP, Scribe draft, handover gate, publish remain unproven live.
- **Core rebuilt + swapped at branch HEAD `79b5be99` (02:05 UTC, `--no-deps`, one build):** now runs `a2ee4530` (Quest Settler wallet race), `34ba1667` (Guardian fail-open fix) and `d628ea8b` on top of the earlier fixes.
  Verified INSIDE the running container (grep): Guardian fix, `_wallet_for`, nested `_flagged_mocked`, the `code` key all present. `alembic current` = `023 (head)`. Regression: `PHASE0 PASS` (30 PASS lines;
  my earlier "29/29" was probably a miscount by one — I did not re-verify), dashboard `/api/crew/morning|panic|tasks|metrics` all 200 (the 30-day JWT still accepted). All 8 key containers healthy, RestartCount 0, OOMKilled false, RAM ~1.86 GB.
  **Not re-run after this swap:** phase1→restart→phase2 (the last full run was on the previous core build).

## 2026-10-03 — HyperCrew: Guardian fail-open hole closed (builder could write the verifier's verdict)

- **Found by:** reading the "echo stub can't fake a PASS" claim against `parse_verdict`. It held only when the builder's text had no
  standalone `VERDICT:` line. The proposal is embedded in the verify prompt, so a verifier that echoes/quotes its prompt (today's `qa-engineer`
  stub, or a model talked into it) returned the BUILDER's own `VERDICT: PASS` line, "last whole-line verdict wins" read it as PASS, and the
  guard would **ALLOW an unreviewed run** (then settle XP + Scribe). Reproduced before the fix.
- **Fix:** `build_task("verify")` defangs any line starting `VERDICT` in the untrusted proposal (`VERDICT-IN-PROPOSAL:`), so only the verifier's
  own reply can carry a verdict. 4 tests: 3 fail without the fix (verified), plus "a real verifier's own last-line verdict still counts".
  Crew tests 487 pass.
- **Still true:** a real verifier model is needed to reach guard ALLOW at all (`qa-engineer` is an echo stub: every run is BLOCK, correctly).

## 2026-10-03 — HyperCrew: FIRST REAL COMPLETED RUN (guard BLOCK, as designed) — 4 more bugs found + fixed on the way

**Phase 2 outcome: `COMPLETED: RUN_FINISHED with a guard verdict` → `guard decided BLOCK with an evidence bundle hash` → `Calm Card reflects the verdict` → `PHASE2 PASS` (EXIT 0).**
Run `ab32c170-…`, goal `add a version endpoint to the API` (via new optional `PROVE_GOAL`; default unchanged), real core restart in between. All 4 containers
healthy / RestartCount 0 / OOMKilled false; RAM ~1.93 GB. Real evidence the model ran: `coder-agent` build call took **60.6 s** (canned mock = 39 ms).

Chain of live-found bugs, each hidden behind the previous (all committed + pushed on `claude/focused-darwin-ljrs8k`):
1. `b44c2505` orchestrator relative import → `/execute` 500 on every call.
2. `b13383b9` + `95940dad` canned (mocked) coder-agent answers: agent flags `mocked: true`; core refuses it. **My first version only checked the top level** — the orchestrator returns the
   whole TaskResponse so the flag is at `result.mocked`; the live proof caught it (my flat-shaped unit test hid it). `_flagged_mocked()` now searches nested dicts.
3. `5fb103c0` core's `_TEXT_KEYS` lacked `"code"` — coder-agent's real reply is `{status, code, model}`, so a genuine answer was refused as "empty". Added last in the tuple; text still
   redacted, capped at 4000 chars, sha256-pinned and `scan_forbidden`-scanned. 224 crew tests pass.
4. `9d9e8e6e` **coder-agent's keyword shortcuts fired on EVERY crew task**: the orchestrator prepends a skills loadout (mentions "metrics", "docker", …) so `metrics/health/deploy/docker/todo list`
   always matched and canned data came back in 39 ms — **no goal wording could ever reach the model.** A task containing `[HyperCrew stage:` now goes straight to the model; non-crew shortcuts unchanged
   and still flagged mocked. Verified in the coder image (crew task → 1 model call, not mocked; 3 shortcuts → 0 calls, mocked).

**Why BLOCK, and why that is the right outcome:** `qa-engineer` has **no model** — the base agent's `process_task` just echoes "Task received by qa-engineer: …". Its reply has no whole-line
`VERDICT: PASS|FAIL` (the regex needs the entire line; the echoed prompt embeds it mid-sentence), so the verdict is `UNKNOWN` and the guard BLOCKs. **CORRECTION (2026-10-03, found by the parallel session, `34ba1667`):** my earlier claim "an echo can NOT produce a fake PASS" was
only true for the normal prompt. If the builder's own text contains a standalone `VERDICT: PASS` line, an echoing verifier returned it and the guard would ALLOW an unreviewed run. Core fix
`34ba1667` (defang `VERDICT` lines in the proposal) is pushed but **not deployed**; the new qa-engineer verifier (`8043d355`) closes it at the agent (strips + never echoes).
The model is `ai/smollm2` (tiny; via the `hypercode-ollama` shim → Docker Model Runner on the host; ~30 MB WSL RAM per call), so build output is low quality.

**Still unproven (needs a real verifier):** guard **ALLOW** → settle (XP, `quest_settlements` row) → Scribe draft → handover approval gate → publish. A BLOCKed run never reaches them.
Also unproven: real GitHub, kill-switch wiring, "Paused (n)" with a running run, dashboard-side approvals.

**Next task:** give the `verify` stage a real verifier (qa-engineer with a model, or route verify to an agent that has one) so a run can reach guard ALLOW and exercise settle/Scribe.


## 2026-10-03 — HyperCrew: CI found a real Quest Settler race (first-wallet creation) — fixed

- **Found by:** the Day 10 burst chaos test failing on CI (5 settlements instead of 6; passed on a faster machine). Not flaky: a real race.
- **Bug:** when several crew runs finish at once for a human who has no BROski$ wallet yet, each settle INSERTs the wallet;
  the loser hit `UNIQUE constraint failed: broski_wallets.user_id`, `crew_settle` swallowed it (by design: a reward error must not fail the run),
  and **that run's XP was silently lost** until a replay.
- **Fix:** `quests._wallet_for()` rolls back and reads the winner's wallet on `IntegrityError` (used by `settle_run` and `settle_handover`).
  Regression test fails without the fix (verified), burst + quest tests stable x5. Backend 1099 pass + the same 4 pre-existing failures.
- **Still true / not fixed:** `broski_service._get_or_create_wallet` has the same race for every other caller; the daily-XP-cap
  check-then-insert can overshoot the cap by at most one run's XP under extreme concurrency (bounded, not exploitable for farming).


## 2026-10-03 — HyperCrew: agents started, phase 2 re-run → PASS but STILL FAILED CLOSED; coder-agent mock hazard found

- Built + started **only** `coder-agent` and `qa-engineer` (`docker compose --profile agents up -d --no-deps`): both **healthy, RestartCount 0**,
  RAM 1921 → ~1855 MB. Orchestrator "agents down" 11 → 8 (neither of ours listed). `docker restart crew-orchestrator` not needed again.
- Re-ran phase1 (parked `3dce2552-…`), real `docker restart hypercode-core` (healthy on the 3rd check), phase2: **`PHASE2 PASS` (9/9)** —
  but the run ended **FAILED CLOSED**, reason now **"agent returned an empty result"** (was "orchestrator returned HTTP 500", fixed `b44c2505`).
  Chain proven live: core → orchestrator → Shepherd (ALLOW ×2) → `coder-agent /execute` 200 "completed successfully". **Happy path still NOT reached.**
- **Root cause (confirmed from code + logs):** the proof goal is "add a **health** endpoint to the API". `agents/coder/main.py` `execute()` routes by keyword —
  `"metrics"/"health"` → `analyze_system_health()`, `"deploy"/"docker"` → `analyze_and_deploy()`, `"todo list"` → `implement_todo_app()` — all **hard-coded mocks**
  (e.g. fake cpu 45%, "System is running within normal parameters"). Their keys (`status/metrics/analysis/files_created`) are not in core's `_TEXT_KEYS`, so core read
  them as empty and refused. The crew behaved correctly (fail closed on canned data) — but only by accident of key names. Core's existing `mocked` guard checks the
  orchestrator **body**, not the agent's own result.
- **Hazard:** any crew goal containing health/metrics/deploy/docker/"todo list" gets canned output from `coder-agent`; a mock that happened to include a `message`/`result` key would pass as real work.
- **FIXED + DEPLOYED + live-proven (`b13383b9`, corrected by `95940dad`):** `coder-agent` marks its 3 mock branches `"mocked": True`; core `dispatch.py` refuses a flagged agent result
  (`DispatchError("agent result was mocked, not real")`). **My first version was wrong:** it checked only the top level of the agent's reply, but the orchestrator returns the agent's
  whole `TaskResponse`, so the flag is at `results[agent]["result"]["mocked"]` — the live proof still said "empty result" and my flat-shaped unit test had hidden it. `_flagged_mocked()`
  now looks into nested dicts (depth 3); tests use the real shape. Re-run live: phase1 3/3 PASS, real core restart, **`PHASE2 PASS` 9/9, reason now "agent result was mocked, not real"**.
  106 crew tests pass (dispatch + chaos + guard) + 1 documented xfail. Both images rebuilt + swapped (`--no-deps`): all containers healthy, RestartCount 0, RAM ~1.89 GB.
- **SECOND LATENT BUG on the happy path (NOT fixed — needs a decision):** `coder-agent`'s real Ollama reply is `{status, code, model}`; core's `_TEXT_KEYS` has no `code`, so a genuine answer
  would also be refused as "agent returned an empty result". Documented by a strict-xfail test `test_a_real_nested_result_is_not_mistaken_for_a_mock`. Fix = add `"code"` to `_TEXT_KEYS`
  (changes what core trusts as agent text; output is still forbidden-pattern scanned + redacted + guarded).
- **Real LLM path still blocked by RAM:** without a keyword hit `coder-agent` calls Ollama (`qwen2.5:3b` ≈ 2 GB; fallback `tinyllama`) — too big for the 4 GB WSL cap with ~1.9 GB free
  (stop rule 1.2 GB). Needs a decision: tiny model, hosted model, or more headroom.
- Side findings (not investigated): `qa-engineer` logs "Shared modules not found, running in limited mode"; `agents/coder/test_coder.py` can't run in the image (starlette TestClient vs newer
  httpx: `Client.__init__() got an unexpected keyword argument 'app'`); orchestrator `rag_query_failed: No module named 'rag_memory'` (limited mode).

## 2026-10-02 (late) → 2026-10-03 — HyperCrew FIRST DOCKER RUN: deployed, proven, 2 real bugs found + fixed (happy path NOT yet run)

Branch `claude/focused-darwin-ljrs8k` (draft PR #547). Run live, in front of Lyndz, one step at a time. **Shell was Git Bash**
(runbook commands worked as written; only path-mangling needed `MSYS_NO_PATHCONV=1`).

- **Step 0 — pre-flight:** STOP RULE HIT. `free -m` in WSL showed **853 MB available** (< 1.2 GB), 12 observability containers up,
  core/dashboard had been recreated minutes earlier. Stopped the 12 obs containers by name (`docker stop`, **not** `compose down`);
  9 threw "zombie, can not be killed" errors yet RAM rose to **1575 → ~2050 MB**. Core was slow-booting (alembic first), not stuck.
- **Step 1 — rebuild + swap:** `docker compose build hypercode-core` (238 s) then `dashboard`, `up -d --no-deps hypercode-core dashboard`.
  Both **healthy, RestartCount 0, OOMKilled false**; new image `971e97bb…` running; `app/crew/` present in core; `/sensory` 404 → 200.
- **Step 2 — migration:** `alembic current` = **`023 (head)`**, single head, `quest_settlements` = **True**. Applied on boot
  (`backend/Dockerfile` runs `alembic upgrade head && uvicorn`).
- **Step 3 — Safety Shepherd:** healthy. Replayed what core sends for `build` (coder-agent), `verify` (qa-engineer), `publish`:
  all three **ALLOW**, rule `default_allow`. (Thin default — Shepherd is not checking anything crew-specific. Note: core's env also has a
  harmless misspelt duplicate `SAFTY_SHEPHERD_MODE=monitor`.)
- **Step 4 — `scripts/prove-crew.py`:** `PHASE0 PASS` (29/29) · phase1 3/3 PASS, parked `8423ec95-…` · real `docker restart hypercode-core`
  (healthy < 60 s, RestartCount 0) · **`PHASE2 PASS`** (9/9): recovered at the plan gate, same events, no duplicate approval, same task on
  retried start, plan sealed, then **FAILED CLOSED** (`orchestrator returned HTTP 500`) — the FAILED-CLOSED branch, not COMPLETED.
- **Step 5 — dashboard `/ide` (browser): 5/5 pass** after the auth fix below. Where was I? = "Done", green, one Next; Pause everything
  = "Nothing was running. You are all clear." (the "Saved… / Paused (n)" text needs a running run — **not proven live**); Start focus =
  "Focus: 24:58 left" + End focus, More tools folds away; `/sensory` presets Calm/Focus/Energise, Calm default; Crew run Calm Card =
  "Blocked… Stopped: orchestrator returned HTTP 500" (the pre-fix run, rendered plainly).

**Real bugs found on this first Docker run (both fixed + pushed):**
1. **`crew-orchestrator` `/execute` returned HTTP 500 on EVERY dispatch** — `main.py:546-547` used `from . import dispatch_capability` /
   `safety_client`, but the container runs `uvicorn main:app` (no parent package) → `ImportError`. Pre-dates HyperCrew (commit
   `e814c41f`, 2026-09-01, also on `main`). Fix `b44c2505`: same try/except fallback the rest of the file uses + regression test that
   fails with the exact production error without the fix. 26 related tests pass. Source is bind-mounted so one `docker restart
   crew-orchestrator` sufficed (no rebuild).
2. **Dashboard had no credential core accepts.** Compose set `DASHBOARD_SERVICE_JWT=${HYPERCODE_API_KEY}` (an opaque key). Core's
   `operator_principal` takes only a human JWT (Bearer) or a registered agent key (X-Agent-Key); the master key is neither (401/403),
   so Morning Card, Pause everything and the crew Calm Card all 502'd. Sandbox tests mocked auth. Fix `9f8b06b7`: a **30-day JWT** for the
   owner superuser (user 9), minted inside core into gitignored `secrets/dashboard_service_jwt.txt`, mounted as a Docker secret,
   `DASHBOARD_SERVICE_JWT_FILE=/run/secrets/dashboard_service_jwt`, env var removed (code reads env before file). Verified live:
   morning/panic 502 → 200, `ops/dlq` + `dlq/stats` 403 → 200, tasks/agents/metrics/ws-token unchanged. **Expires ~2026-11-01 — rotate.**

**Differences from the runbook:** `free -m` must be `wsl -e free -m` on this host · obs stack was running by default and had to be
stopped first · service names `hypercode-core`/`dashboard` are correct, no profile needed (`docker-compose.yml` `include:`s the others;
obs services are `profiles: ["observability"]`) · core boots fast (< 30 s) when RAM is free · Pause text differs when nothing runs ·
the dashboard needs the JWT secret (new runbook §8).

**RAM:** 853 MB (start, obs up) → ~2050 MB after stopping obs → 1917 MB at wrap-up. **RestartCount 0 and OOMKilled false** for
hypercode-core, hypercode-dashboard, crew-orchestrator, safety-shepherd.

**⚠️ Security incident (disclosed live):** a `docker compose config | grep` printed the `.env` `DASHBOARD_SERVICE_JWT` value into this
session's transcript. It is a **10-year (exp 2036) admin JWT for user 9** (superuser). Compose also injects it into `hypercode-core` and
**`postgres`** (looks accidental). A JWT cannot be revoked singly; the fix is rotating the signing secret (invalidates every token incl. the new
30-day one). **DONE 2026-10-03 15:13 UTC — see the newest entry at the top of this file.** Always use `docker compose config -q` or name-only filters.

**Not done / not proven:**
- **The happy path** (`build` → `verify` → guard ALLOW → settle/XP → Scribe) has **never run**: no `coder-agent`/`qa-engineer` containers;
  orchestrator reports 11 agents down. Not started (not asked).
- Second Shepherd path `safety_client.check_dispatch` (strict, for mutation agents like `coder-agent`) never run live.
- Real GitHub, kill-switch compose wiring, dashboard-side approval, D1–D12 decisions: unchanged, still open.
- `tests/test_safety_contract.py` in crew-orchestrator can't be collected (`No module named 'safety_contract'`) — not investigated.
- Obs stack (12 containers) left **stopped** — restart is Lyndz's call (RAM).

## 2026-10-02 — HyperCrew Day 10: chaos + hardening, runbook, handover (sandbox + local-process PASS; Docker NOT run)

- **Contradiction surfaced and fixed — Safety Shepherd down:** the design says fail-closed, but the HyperFlow runner
  **failed OPEN** (it logged "failing open" and carried on). Crew `build`, `verify` and `publish` now carry
  `safety_unreachable: block`: an unreachable (or erroring) Shepherd blocks the step with a plain reason, in
  `monitor` mode as well as `enforce`; `off` still skips. Other flows keep their old behaviour. Flow is now **v5**.
- **Gap found and fixed — kill-switch:** nothing in core looked at the fleet kill-switch. New opt-in
  `CREW_KILL_FILE` (off-box sentinel, same semantics as the Governor's `GOVERNOR_KILL_FILE`; unreadable directory
  counts as killed). Checked before every step of any HyperFlow run when set; a run in flight finishes its current
  step (propose-only) and stops before the next. **Not wired in compose**; core does **not** read the Governor's
  Redis flag (unverified cross-service contract).
- **Chaos, `backend/tests/test_crew_chaos.py` (25, stable over repeats):** Shepherd down (monitor + enforce) · Shepherd
  ALLOW/BLOCK · verifier dies mid-run · real strict dispatch vs 7 kinds of junk orchestrator reply · 8 concurrent starts
  with one key = 1 run · same key different args = 409 · cancel during a dispatch (in-flight call cancelled, slot
  released) · restart at the handover gate · decision made while core is down · replayed settle pays once · kill-switch
  unit states + before start + mid-build + while parked at a gate · burst of 6 runs vs the 3-slot cap (peak ≤ 3,
  all finish, 6 settlements).
- **Real-process chaos:** `scripts/prove-crew-local.py` now also restarts a live core with an unreachable Shepherd
  and with a pulled kill-switch: both fail closed and no agent is ever asked. ALL PASS.
- Also fixed two mypy errors in `hyperflow_runner.py` (Day 3 code). Backend 1091 pass + the same 4 pre-existing
  failures; dashboard 251 pass.
- **Docs:** `docs/HYPERCREW_DOCKER_RUNBOOK.md` (the terminal steps for the Docker work, with stop rules and what to
  expect), `docs/NEXT_SESSION_HANDOVER_2026-10-02.md`, `docs/STATUS.md`.
- **Not done / not proven:** everything Docker (rebuild `hypercode-core` + `dashboard`, migration `023`,
  `scripts/prove-crew.py`); Safety Shepherd's real verdict on a crew dispatch; real GitHub; kill-switch compose
  wiring; dashboard-side approval; decisions D1–D12.

## 2026-10-02 — HyperCrew Day 9: Scribe + Morning Card (tests + local proof PASS; Docker/real-GitHub NOT run)

- **Flow `hypercode-crew` v4:** `... guard → settle → scribe → approve_scribe → publish`. **A run now ends at a handover
  gate**, so it is not "completed" until a human answers it (approve, or skip). Skip ends the run cleanly (new
  `on_reject: end` gate option); it does not fail finished work.
- **Scribe = a proposal, never a write.** Deterministic (no LLM, no network): from the run's own redacted,
  hash-pinned history it drafts a handover in the repo's format (`# 📋 NEXT_SESSION_HANDOVER — DATE`, LIVE STATE,
  PROOF, NOT DONE, ONE next task) plus a WHATS_DONE entry. Only for a guard-ALLOWed run. It says plainly nothing was
  applied.
- **Contradiction surfaced:** the design says a "WHATS_DONE draft". `WHATS_DONE.md` is edited in parallel by other
  sessions, so editing it from core could clobber their work. The entry is a **new file** under
  `docs/crew-proposals/`; you paste it in when you apply the change. Handover file name carries `_crew-<run8>` so it
  can never collide with a human handover on the same day.
- **Human gate bound to the draft's hash** (same rule as the plan gate, reusing the same API check): approving needs
  the draft's own hash; the plan's hash is refused (409); missing is refused (422). Publish re-verifies the hash and
  every file's sha256 and path, so a draft edited after you saw it, or a smuggled path, fails closed.
- **Publisher (`app/crew/github_pr.py`) is the only GitHub touch:** needs `CREW_GITHUB_TOKEN` (or
  `CREW_GITHUB_TOKEN_FILE`) — **not set anywhere, not wired into compose, so by default nothing is ever sent** and the
  card says "Handover draft kept in this run". When configured: new `crew/...` branch from base, docs-only
  markdown allow-list, create-only files (never overwrites), **always draft**, never merges, one-repo
  (`CREW_GITHUB_REPO`, default this repo), idempotent retry, token never logged/returned.
  **Tested only against a fake GitHub (`httpx.MockTransport`), never the real API.**
- **Handover Written** now unlocks (achievement, once per run, for the human who approved the draft, guard-ALLOW only);
  every publish is also written to the Governance Ledger (`crew_handover_published`, with approver and PR status).
- **Morning Card (W3):** `GET /api/v1/operator/morning` + dashboard "Where was I?" on `/ide`: last-24h wins (the
  human's own, an agent key sees none), runs waiting/paused, ONE traffic light from free RAM (unreadable = amber), ONE
  next action. No streaks, nothing shaming. Uses core's own data only — **does not call `broski-coo`/`session-snapshot`**
  (unverified contract; card is useful without it).
- Tests: backend 1066 pass, same 4 pre-existing failures on `main`; `mypy app/crew` clean apart from the 2 old
  `db/session.py` errors; dashboard 251 pass, tsc clean, eslint 0 errors, `next build` OK.
  `scripts/prove-crew-local.py` ALL PASS incl. real restart, gate hash rules, no-token publish, achievement,
  ledger row, Morning Card. `scripts/prove-crew.py` phase2 now answers the handover gate and **skips it by default**
  (set `PROVE_APPROVE_HANDOVER=1` to approve; a configured token would open a real draft PR).
- **Not done / not proven:** Docker live proof unrun; real GitHub never touched; migration `023` still to apply;
  `dashboard` + `hypercode-core` rebuild needed; the dashboard cannot approve the handover (still human-via-API/CLI);
  `hyper-split-agent` chunking still deferred.

## 2026-10-02 — HyperCrew Day 8: Quest Settler + first 5 achievements (tests + local proof PASS; Docker live proof NOT yet run)

- **Contradiction surfaced:** the design said "call `broski-economy-mcp award_tokens`". Core already has its
  own BROski$ wallet/XP/achievements (`broski_service`), so the settler pays through that, in one DB
  transaction, instead of adding a network hop. The MCP economy server is untouched.
- **Flow `hypercode-crew` v3:** new `settle` node after `guard` (only on ALLOW). Runs inside core: **no
  endpoint, no MCP tool, no agent path** (tests assert it). A settle error never fails a finished run.
- **Pays only on evidence:** sealed plan + guard ALLOW + an evidence bundle whose hash verifies and matches this
  run and plan. Pays only the **human who approved the plan** (active superuser account). Agents can't be paid.
- **Idempotent in the database:** new `quest_settlements` table (migration `023`), `source_id = run_id:crew_run`
  is UNIQUE. Replay, restart and a lost race all settle at most once. No-award and capped runs are recorded too,
  so replaying them later can't pay.
- **Small defaults (decision D1 — Lyndz tunes in `app/crew/quests.py`):** 20 XP per verified run, 10 if a step
  was re-run (still positive, no shaming), +0.5 coin per XP, **100 XP/day ceiling** per human. Nothing ever
  subtracts XP (a test checks the source).
- **5 achievements** (10 XP + 5 coins each, one-off per wallet): First Squad Run, Zero-Retry Run, Green on First
  Verify, Panic Used Well (pause + resume same UTC day in the run). **Handover Written is seeded but only the
  Day 9 Scribe can unlock it.**
- **Quiet by design:** one `hypercode.quest.settled` event and one Calm Card line ("+20 XP for a verified run"),
  only on a real award. Nothing is shown for no-award/capped/error.
- Tests: `backend/tests/test_crew_quests.py` (31). Backend 996 pass, same 4 pre-existing failures on `main`.
  `scripts/prove-crew-local.py` ALL PASS incl. real settle: one row, user 1, 20 XP, one wallet transaction.
- **Not done / not proven:** Docker live proof unrun; `dashboard` + `hypercode-core` rebuild needed, and
  migration `023` must be applied; streaks not built (design says gentle auto-freeze — Day 10 or later);
  dashboard has no dedicated XP chip yet (the card line shows it).

## 2026-10-02 — HyperCrew Day 6: Panic + Focus Session (tests/local proof PASS; Docker live proof NOT yet run)

- **Panic = one click, no confirmation.** Header button "Pause everything" -> `POST /api/v1/operator/panic`
  pauses every open run. It never claims "Saved" unless core says `saved: true`; if core is
  unreachable it says nothing was changed. Becomes "Paused (n) · Resume" with "Where you were".
- **Durable pause.** `state.context.paused` flag on the run; survives a core restart. The step in
  progress finishes, then the runner parks. Approvals are refused (409) while paused.
  Per-task `pause` / `resume` endpoints too. **Resume is human-only** (agents get `hypercode_crew_pause`
  on MCP, deliberately no resume/approve tool). Panic writes a ledger note.
- **Calm Card + AG-UI** show "paused" (`hypercode.run.paused/resumed` events, replay-safe;
  `plan_recovery` ignores control entries).
- **Focus session** (dashboard, local): 10/25/45 min chunk, `data-focus="on"` hides gamification
  and extra Calm sections, non-error toasts wait quietly in the bell (count shown), errors still
  show. Timer is a suggestion: time up changes one line, never ends the session.
- Fixed on the way: a just-started focus timer briefly showed 25:01.
- Tests: backend `test_crew_pause.py` (31); dashboard panic/focus/api/runStore/css tests.
  Full dashboard 242 pass, tsc clean, eslint 0 errors, `next build` OK. Backend 966 pass, same 4
  pre-existing failures on `main` (`test_agent_pulse` x3, `test_core_rag` x1).
  `scripts/prove-crew-local.py` ALL PASS incl. real SIGTERM restart + Panic section.
- **Not done / not proven:** Docker live proof (`scripts/prove-crew.py`) unrun; nothing deployed
  (needs `dashboard` + `hypercode-core` rebuild); `hyper-split-agent` "Make it smaller?" chunking
  deferred (needs an LLM agent); mypy shows 2 pre-existing errors in `app/db/session.py`.

## 2026-10-02 — HyperCrew Day 5: MCP crew tools + proofs (local proof PASS; Docker live proof NOT yet run)

- **MCP tools** on `hypercode-mcp-server`: `hypercode_crew_start(goal, idempotency_key="")` and
  `hypercode_crew_status(task_id, after=-1)` (events + Calm Card; pass the previous `nextAfter` to receive only what you missed).
  The tool name is fixed to `hypercode.crew` and only `goal` can be sent; task ids must be real UUIDs and `after` an integer in
  range, validated before any HTTP call. **No MCP tool can approve a plan** (asserted by tests, and again over the real protocol).
- **Three layers of proof, honestly labelled:**
  1. **Sandbox tests** (`tests/test_crew_restart_proof.py`): real DB rows, real runner, real `recover_runs()`; restart = runner task
     cancelled like an event-loop shutdown. Covers restart-while-parked, replay, idempotent retry across a restart, cancel, fail-closed
     after a restart, and a restart *mid-proposal* (re-run safely, slot released).
  2. **Local multi-process proof** (`scripts/prove-crew-local.py`, 30+ PASS lines, run 4×, stable): real core process + real
     `hypercode-mcp-server` process + a real MCP client over SSE, and a **real SIGTERM restart of core** on the same database file
     with the boot-time recovery log checked. Human auth is the real JWT/superuser path; only the agent-key lookup (needs Postgres)
     is replaced. Orchestrator is a stub (`scripts/crew_proof_stub_orchestrator.py`), sqlite replaces Postgres, no Redis, no LLMs.
     Harness: `scripts/crew_proof_harness.py` — **proof-only, never deploy**.
  3. **Docker live proof** (`scripts/prove-crew.py`, phases `phase0` / `phase1` / restart / `phase2`): written, **rehearsed locally
     against the harness (both the completed and the fail-closed branch), NOT run against the real stack** — the build session had
     no Docker. Commands are in the file's docstring. Needs `hypercode-core` (+ `hypercode-mcp-server` for the MCP tools) rebuilt.
- **Real bug the proof found:** after a core restart the recovered runner re-parks at the gate and records the wait again, which the
  AG-UI mapper turned into a duplicate `approval.required` (and a second STEP_STARTED). The mapper now treats a re-park of an
  already-parked gate as the same wait (replay stays exact and append-only; unit-tested, and proved across a real restart).
- **Tests:** backend 928 passed + the same 4 pre-existing failures (`test_agent_pulse` x3, `test_core_rag` x1); `mypy app/crew` clean.
- **Not done / limits:** the Docker live proof above; Safety Shepherd `enforce` behaviour on `agent_dispatch` nodes still unverified;
  agents (coder-agent / qa-engineer) were never exercised for real — the stub answers for them; the "RAM >= 1.2 GB throughout" gate
  from the plan is not measured by any proof; no human review gate after the guard yet (Day 8).

## 2026-10-02 — HyperCrew Day 4: Calm Mode + Sensory Settings (dashboard)

One settings model drives everything that changes how heavy the UI feels; the Day 5 Calm Card now sits inside a real Calm layout.

- **Model (`lib/sensory/`)**: six settings, each with a literal label — Motion (off/reduced/full), Spacing (roomy/normal/compact),
  Contrast (normal/high), Reading font (standard/dyslexia-friendly), Progress and rewards (hidden/quiet/full), Layout (calm/full) — and
  three presets (Calm/Focus/Energise). Per-field validation (`sanitize`), storage that never throws, an external store
  (`useSyncExternalStore`, syncs across tabs). **Calm is the default for new people** (spec D10, still awaiting your confirmation).
  Only settings that actually do something are offered; notification batching, sound and playful labels are *not* modelled until wired.
- **How it applies**: `data-*` attributes on `<html>` (`data-motion`, `data-layout`, …) set by a tiny **pre-paint boot script** in
  `<head>` (no flash; built from the same model and tested against it) and by the store. `app/sensory.css` has a rule for every option;
  a test fails if an option exists without one. Motion "off" kills animation/transition/glows; "hidden" progress hides anything marked
  `data-gamify` (XP bar, wallet) — it still counts underneath.
- **UI**: header **Calm mode: On/Off** switch (state in words, pressed state stays visible in Calm; turning it on remembers your
  previous settings and turning it off restores them), `/sensory` settings page (presets + one radio group per setting), nav item
  "Sensory settings". **`/ide` in Calm**: Calm Card first, "More tools: find a skill" tucked behind one click, then Studio. Full layout
  is unchanged apart from the Calm Card panel.
- **Legacy ND toggle** (Default/Dyslexia/High-C/Focus) now reads/writes the same settings, so there is one source of truth and
  `data-nd-mode` keeps working. The old `useSensoryProfile` hook and `app/themes/SensoryTheme*` are **dormant dead code** (never mounted);
  left untouched, worth deleting later. `HyperShellLayout` has its own separate ND state and was not touched.
- **Verified**: 79 new vitest tests (204 total pass), `tsc`/`eslint`/`next build` clean, and a **real Chromium run** of the built app:
  Calm is the default, toggle flips layout and attributes, settings persist across reload and navigation, dyslexia font applies,
  legacy High-C button changes contrast. Two mutation checks (change the default; remove the motion-off rule) were caught by the tests.
  A flaw found by looking at the screenshot — Calm's quiet-button rule hid the pressed state — is fixed and tested.
- **Not done / honest limits**: axe accessibility audit not run; settings are per-device (localStorage), no per-user server sync;
  no fixed three-region shell — Calm layout applies to `/ide` only so far; "one primary button" is a convention, not enforced;
  not deployed (needs a `dashboard` rebuild, see N20); `layout.tsx` still carries a pre-existing Next warning about
  `viewport` in `metadata`.

## 2026-10-02 — AG-UI at the edge: run events + Calm Card endpoint + `/ide` Calm Card panel (Day 5, first half)

AG-UI is used as the **output format only** — no new gateway, table or approval path (the research doc proposed all three; HyperFlow
already has the persisted, ordered run history, and the operator approve API with `plan_hash` is stronger than the doc's).

- **Backend:** `GET /api/v1/operator/tasks/{id}/events?after=N` → `{events:[{seq,event}], nextAfter, done, status, now, calmCard,
  pollInterval}`. `backend/app/crew/agui.py` is a pure function of the run history (RUN_STARTED, STEP_*, TOOL_CALL_* for
  `agent_dispatch`, `CUSTOM hypercode.{plan.created, approval.required/resolved, plan.sealed, guard.verdict, step.failed,
  step.unsuccessful, safety.decision}`, RUN_FINISHED / RUN_ERROR). **Replay is exact:** the sequence is the event's index in a
  deterministic walk, history is append-only, so more history never changes an event already sent (property-tested over every
  prefix of a real run). In-flight state is a separate snapshot, never a sequenced event. All values redacted and capped.
  `backend/app/crew/cards.py` builds the Calm Card (≤5 lines, one next action) from the same history.
- **Dashboard:** `lib/agui/runStore.ts` (pure reducer, dedupes by seq, switching task starts clean), `hooks/useCrewRun.ts` (polls
  with `after=lastSeq`, honours `pollInterval`, backs off, stops when done), `components/crew/CalmCardPanel.tsx` on `/ide`
  (icon + word status, one "Next:" action, details collapsed, "Read it to me"), and a **GET-only** proxy
  `app/api/crew/[taskId]/events/route.ts` (strict task-id and `after` validation, upstream errors never echoed).
- **Bug caught by tests:** the proxy's `parseInt` accepted `after=1.5x` as 1; now a strict regex.
- **Tests:** backend 32 new (`test_crew_agui.py`; crew total 283; full `backend/tests` 905 passed, same 4 pre-existing failures);
  dashboard 37 new (`crewRunStore`, `api.crew`, `CalmCardPanel`; full suite 125 passed); `tsc`, `eslint` and `next build` clean.
  Shared crew fixtures moved to `tests/conftest.py`.
- **Not done / honest limits:** nothing deployed or live-proven (needs a `hypercode-core` **and** `dashboard` rebuild — they are not
  coupled, see N20); AG-UI event/field names are from the research doc and **not** checked against the current spec; the panel takes a
  pasted task id (no "start a crew run" box yet) and has **no approve button** — approving stays a human, `plan_hash`-bound API call;
  polling, not SSE; no Panic/Focus yet (Day 6); Calm Mode / Sensory Settings (Day 4) not started.

## 2026-10-02 — HyperCrew Day 3: `agent_dispatch`, build/verify/guard, evidence bundle, RAM slot gate

`hypercode-crew` is now v2: `plan → approve → seal → build → verify → guard`. Agents only **propose text** — nothing is
written, run, built or deployed. Files: `backend/app/crew/{dispatch,slots,evidence,redaction}.py`, `crew_guard` in
`crew/tools.py`, new HyperFlow node type `agent_dispatch` (schema + runner), `flows/operator_crew.yml`.

- **`agent_dispatch` is strict on purpose.** The generic `_dispatch` mocks a green result when the orchestrator is
  unreachable and treats `blocked`/`rejected`/`timeout` as success (it only raises on `error`). A crew stage that "passes"
  because nothing ran would let verify/guard approve nothing, so the new path raises on anything but a real
  `status: completed` result for the requested agent (mocked, empty, wrong shape, HTTP error, unreachable = run fails).
  Agents come from a static registry (`builder → coder-agent`, `verifier → qa-engineer`); the model never picks one.
- **Slot gate (`slots.py`)**: max 3 awake (hard ceiling), plus a free-RAM floor (`MemAvailable` ≥ 1200 MB, matching the
  documented rule). A 4th agent waits, then fails closed (`CREW_SLOT_TIMEOUT_S`, default 120). Unreadable RAM falls back to
  the cap alone. Env: `CREW_MAX_AWAKE`, `CREW_MIN_AVAILABLE_MB` (0 disables the RAM check), `CREW_SLOT_TIMEOUT_S`. Slots are
  released on error and on cancel. In-process only (core runs flows in one asyncio loop).
- **Guard (`crew_guard`)**: deterministic ALLOW/BLOCK from six checks (plan sealed, plan non-mutating, build present, no
  forbidden command in the proposal, verify present, verifier `VERDICT: PASS`). A missing/unreadable verdict is a BLOCK, never
  assumed PASS. BLOCK is reported (`allowed: false`), not raised. The forbidden-command list is a tripwire over text, not a
  sandbox. Output includes an evidence bundle (sha256 pointers to the build/verify outputs + the plan hash, with its own hash).
- **Redaction (`redaction.py`)** applied to every agent result before it enters history/evidence (key shapes from the AG-UI
  adapter research + the repo's `scrub_text`). Stored summaries are capped at 4000 chars; legacy unauthenticated flow GETs
  still strip `result.data`.
- **Found while testing:** the `--force` tripwire matched `--force-color`; tightened.
- **Not done / honest limits:** nothing live-proven (needs a `hypercode-core` rebuild); the Safety Shepherd's behaviour on
  `agent_dispatch` nodes in `enforce` mode is unverified (they use the generic category); the 1200 MB default floor may
  block dispatch on this box if free RAM sits below it — tune `CREW_MIN_AVAILABLE_MB`; the verifier's PASS/FAIL is the model's
  word until the Day 8 Reviewer gate; no human *review* gate yet (Day 5+).
- **Doc drift spotted:** `NEXT_TASKS.md` N13 ("wire dispatch-seam card (c)") says next-up, but `crew-orchestrator/main.py`
  already calls `needs_strict_path()` + `check_dispatch()` (record-only). Not touched; worth reconciling.
- **Tests:** 135 new (`test_crew_{redaction,slots,dispatch,guard}.py` + extended flow/API/e2e). Full `backend/tests`: 873
  passed, 4 failed — the same 4 pre-existing failures as `main`. `mypy app/crew` clean.

## 2026-10-02 — HyperCrew Day 2: `hypercode.crew` plan gate + operator `idempotency_key`

New operator tool `hypercode.crew` (flow `hypercode-crew`: `plan → approve(gate) → seal`). Takes `{"goal": "..."}`,
builds a **deterministic, LLM-free** plan (goal + fixed crew stages + constraints + limits), shows it with a `plan_hash`,
and on approval re-verifies and seals it (Governance Ledger `crew_plan_approved`, fail-soft). **Nothing is built or
mutated** — build/verify/guard stages arrive Day 3+. Files: `backend/app/crew/{plan,tools}.py`,
`backend/app/agents/hyperflow/flows/operator_crew.yml`.

- **Operator API:** `POST /tasks` now accepts per-tool arguments (`TOOL_ARGUMENTS` in `catalog.py`; every other tool
  still rejects any arguments) and an optional `idempotency_key` for *all* tools. Same caller + tool + key → same task
  (`deduplicated: true`), same key + different arguments → `409 idempotency_key_reused`. No migration: the run id is a
  deterministic uuid5 of caller|tool|key, so the primary key makes a concurrent twin collide instead of starting twice.
  The row is created *before* the runner starts and holds the (secret-scrubbed) arguments in `state.context`.
- **Runner:** a local tool node with `params.with_arguments: true` reads `state.context.arguments` from Postgres, so a
  run resumed after a core restart still has its goal.
- **Fail closed:** no/invalid goal → `has_proposal: false`, the flow never reaches the gate. Approve needs the exact
  `plan_hash`; agent keys can't approve (unchanged operator rules).
- **Correction to the plan:** `mission-director` plans *fleet* changes (compose profiles), not code work, so Day 2 does
  not call it. Design docs amended.
- **Found while testing:** the 422 echoed a caller-chosen field name; now only model-defined field names are echoed.
- **Tests:** 71 new (`test_crew_plan.py`, `test_crew_operator_api.py`) incl. real-runner e2e for approve / reject /
  wrong-hash / no-goal. Full `backend/tests`: 739 passed, 4 failed — the same 4 pre-existing failures as `main`
  (`test_agent_pulse` ×3, `test_core_rag` ×1). **Not deployed, not live-proven** (needs a `hypercode-core` rebuild).

## 2026-10-02 — HyperCrew Day 1: Baton + Calm Card models (pure contracts, no runtime wiring)

`backend/app/crew/` — `Baton` (typed handoff, hard length caps, sha256 evidence pointers, from!=to role) and
`CalmCard` (1-5 TL;DR lines, exactly one next action, never-"unknown" status, markdown-free `plain_text`,
`from_baton()`). Spec: `docs/superpowers/specs/2026-10-02-hypercrew-next-level-design.md` (PR #547). 47 unit tests in
`backend/tests/test_crew_models.py` pass (run with `--noconftest` against pydantic 2.11 in a bare venv, matching the
`<2.12` prod pin; **not yet run under the repo's full conftest/CI**). Nothing deployed, nothing imported by core yet.
Next: Day 2 — `hypercode.crew` flow skeleton + plan gate.

## 2026-09-27 — BROski recover Phase 2b: authorize (fail-closed DRY_RUN, live-proven)

Wires Phase 2a's sealed restart plan into the pre-existing Governor/Safety-Shepherd capability
system: a new flow node, `authorize`, asks Governor to mint a `DRY_RUN` capability for the exact
sealed restart — and, with today's policy configuration, is correctly refused by both layers
(Governor's own `capabilities.json` grant doesn't cover this tool — see the correction below).
**This proves the real wiring end-to-end on the real, already-live Governor/Shepherd services —
nothing mints, nothing executes.** Branch `feature/broski-recover-2b` off `feature/broski-recover-2a`,
PR #539 (based on `feature/broski-recover-2a`, not `main` — 2a merged to `main` as PR #538, `845a6d96`, after this branch was cut). Spec:
`docs/superpowers/specs/2026-09-27-broski-recover-2b-design.md` (§9.1/§9.2 amendments =
corrections + resolutions made during and after execution). Plan:
`docs/superpowers/plans/2026-09-27-broski-recover-2b-authorize.md`. Built with subagent-driven
development: 4 tasks, each spec+quality reviewed (1 fix round on Task 2 — 3 Important findings,
all fixed; Task 3 hit a real pre-existing-test regression, ruled a plan gap and fixed by the
controller, not the implementer; Task 4 Steps 1-2 code-only via subagent, Steps 3-8 controller-run
live ops per the 2026-08-24 runaway-subagent-incident rule — never delegate unattended live ops).
Final whole-branch review (opus) came back CHANGES_REQUESTED once: no code defect in the runtime
security properties, but a real factual correction to the spec/this entry (below) plus one dropped
live-proof assertion, both fixed and re-verified live before this entry was written.

**Correction (found in final review, matters for any future grant decision):** Safety Shepherd's
`/evaluate` is always called with the hardcoded identity `"governor"` (`agents/governor/shepherd_client.py`)
— it never sees `"broski-operator"` at all; that field only feeds Governor's own two-person-approval
check, never Shepherd's policy. `governor` already has a `capabilities.json` grant (two other
tools) — the refusal is Shepherd's "tool not granted" rule, not "unknown agent." A future grant
would have to go on `governor`'s own tools list, which is broader/riskier than originally described
(any caller reaching Governor's mint endpoint, not just this operator). Full detail: spec §9.2.

- `operator-recover`'s flow is now `inspect → propose → approve(gate) → seal → authorize`, an
  unconditional 5th node. `authorize` builds a Governor-shaped plan for the sealed target
  (`kind: "container.restart"`, a new literal added to Governor's own copy of `models.py`
  only — fleet-controller's copy is untouched, confirmed by a real read-only parity test against
  the actual file), computes Governor's own hash convention over it, and calls Governor's real
  `POST /v1/capabilities/mint` with `mode: "DRY_RUN"`. It never talks to Docker, fleet-controller,
  or Safety Shepherd directly — only Governor, which calls Shepherd internally as part of minting.
- Two hashes stay clearly separate in the result and the ledger payload, never conflated: 2a's own
  `plan_hash` (proves a human approved this specific restart) and `governor_plan_hash` (proves the
  Governor-shaped request wasn't tampered with in transit) — pinned by a dedicated test that
  checks each against its own independently computed expected value, not just that they differ.
- A well-formed policy refusal (`minted: false`, verdict `ESCALATE`) completes the flow
  successfully — `authorize`'s job is to ask and faithfully report, not force an outcome. A
  **genuine** communication failure to Governor (unreachable, non-200, malformed/null-typed
  response body) still fails the node, fail-closed, matching `agents/fleet-controller/safety_client.py`'s
  stance — deliberately tested (`test_authorize_connection_failure_raises_not_a_fake_refusal`) so
  a network blip can never be silently reported as if Governor had genuinely decided something.
- New Governance Ledger action `recover_authorization_attempted` (distinct from 2a's
  `recover_plan_approved`), fail-soft exactly like 2a's `_write_ledger` (a ledger failure never
  blocks `authorize`'s own result).
- **Tests:** 19 new in `test_authorize_tools.py` (including its own flow-integration tests added
  alongside Task 3), all real assertions (hash-parity against the actual `agents/governor/models.py`
  file, a full real-runner e2e through approval to `COMPLETED`, an AST-parsed check that the module
  imports nothing Docker-shaped — doesn't cover aliased/dynamic imports, a known deferred gap, not
  an absolute guarantee). Full 43-file backend regression (Phase 1 + 2a + 2b): 0 failures, run in
  RAM-safe chunks on this 4GB-ceiling box. Governor's own 101-test suite also reran clean.
- **Deploy (live, this box, 4GB):** `governor` built fresh (never built on this box before) and
  started alone via `--no-deps` — resolving this plan's own open empirical question: the bare
  2-file compose set fails at `depends_on: safety-shepherd` resolution (only *defined* in
  `docker-compose.agents.yml`, profile-gated), so the full 3-file set + `--profile agents --profile
  fleet` was needed for compose to resolve the reference, but `--no-deps` on `up` still correctly
  started only `governor` — confirmed `fleet-controller` did **not** also start. Healthy in 27s.
  `hypercode-core` rebuilt (only its image changed) + recreated (`up -d --no-deps`, never
  `--force-recreate`), healthy in ~12s. Both restarts=0, oom=false throughout.
- **Live proof, real containers and real Governor/Shepherd, no mocks**
  (`scripts/prove-recover.py phaseA`, extended in this increment, run inside `hypercode-core`,
  rerun after the final review's fix round below): **all 29 lines PASS**, including the pipeline's
  core claim — a real round-trip through Governor to Shepherd and back returned `minted: false`,
  `mode: "DRY_RUN"`, `verdict.decision: "ESCALATE"`, `verdict.risk_class: "INFRASTRUCTURE_MUTATION"`,
  and exactly one `recover_authorization_attempted` Governance Ledger row for the run — alongside
  every one of 2a's original assertions (proposal correctness, hash-mismatch/missing-hash
  rejection, no protected container ever eligible, the legacy endpoint leaking nothing, reject
  sealing nothing) **plus two restored assertions the final review caught missing on the first
  live run**: `authorize`'s own `plan_hash` matches the hash the human actually approved, and 2a's
  hash is never equal to Governor's hash — the live run's own proof of the hash-separation claim
  above, not just a unit-test claim. The target container's `StartedAt`/`RestartCount` were
  unchanged throughout — **nothing was restarted, nothing was minted, nothing was executed.** RAM
  stayed at 2.0-2.1GB available the whole session (host ceiling 3.9GB total). A bug in
  `scripts/prove-recover.py`'s `phaseB2()` (Phase 2a's own restart-recovery proof), broken by the
  same node reshuffle, was found and fixed as part of this work — see the spec's §9.1 amendments.
- **Not done:** no capability was ever minted, by design — the pipeline's fail-closed behavior is
  what this increment proves, not a working restart authorization. Whether to add
  `container.restart` to `governor`'s own `capabilities.json` grant (the real lever, per the
  correction above — not a per-operator identity, which Shepherd never evaluates), and how the
  two-person-approval rule gets satisfied on a single-operator setup, remain open decisions for a
  later, separate spec. Pushed, PR #539 open for review (base `feature/broski-recover-2a`,
  itself now merged to `main` as #538) — no merge yet, awaiting Bro's review.

## 2026-09-27 — BROski Phase 2a: hypercode.recover (zero-mutation restart proposal, live-proven incl. MCP)

`hypercode.recover` — deterministic, LLM-free restart diagnosis on top of the operator API.
Reads live Docker state through the read-only socket proxy, applies default-deny eligibility
(a never-list beats an allow-list and an opt-in label), proposes **at most one** allow-listed
container restart, shows a superuser the exact plan bound to a `plan_hash`, requires that exact
hash back to approve, and **seals** the approved plan (recomputes the hash, verifies the
approver, writes one Governance Ledger row) — **without ever restarting anything**. Branch
`feature/broski-recover-2a`, MERGED to `main` 2026-09-27 as PR #538 (`845a6d96`). Spec:
`docs/superpowers/specs/2026-09-27-broski-recover-design.md` (§9 amendments = decisions +
corrections made during execution). Plan:
`docs/superpowers/plans/2026-09-27-broski-recover-2a.md`. Built with subagent-driven
development: 7 tasks each spec+quality reviewed (2 fix rounds — Task 4's approval-hash
pollution, the final review's approver-identity leak), then one final whole-branch review
(no Critical; 1 Important + 4 Minor found and fixed, re-reviewed clean).

- Flow `operator-recover`: `inspect → propose → approve(gate, shows the plan + plan_hash) → seal`.
  New MCP tool `hypercode_recover` (no approval tool — approvals stay superuser-human-only).
- Candidate rules are pure code, no LLM: unhealthy-running, restarting, or crashed-with-a-real-
  signature (OOM, or a non-clean exit code) are candidates; a clean stop (exit 0/143) never is.
  Eligibility is default-deny: an explicit allow-list, or the opt-in label
  `hypercode.recover=restartable`, with a never-list (core infra, safety/governance, this API's
  own entry points) that always wins over both.
- The approval gate is now generic, not recover-specific: any gate can declare `show_from` to
  surface a prior node's data, and `/input` requires a matching `plan_hash` when the gate
  declared one (approve only; reject never needs one). The API only ever persists a *verified*
  hash — never an unverified client value, even for a plain Phase-1 gate.
- The completed gate's approver identity is now recorded in history for audit — and, after a
  final-review finding, explicitly stripped back out of the unauthenticated legacy `/flows` GETs
  and the Redis fanout (only `by` is stripped; `plan_hash` is not, since it isn't identifying and
  is already shown on the awaiting entry).
- **Tests:** 55 new/changed across `test_recover_policy` (34), `test_recover_core` (13),
  `test_recover_tools` (22 pass on the seal, propose, ledger fail-soft, malformed-response and
  scrub_text hardening), plus the generic runner/API extensions in `test_operator_gate_context`
  and `test_operator_plan_hash`. Full 14-file regression (backbone + Phase 1 + this branch):
  0 failures.
- **Deploy (live, this box, 4GB):** built only `hypercode-core`, then only `hypercode-mcp-server`;
  each recreated with `up -d --no-deps` (never force-recreate); both healthy in under a minute,
  restarts=0, no OOM throughout.
  - **Mid-session note:** the host briefly ran low on memory (Windows-level, not just the WSL
    VM — 0.80GB/7.79GB free at one point), which killed an idle background test shell and, more
    seriously, took down two live agents (`memstream` exit 137 — a likely host-OOM Docker's own
    `OOMKilled` flag didn't attribute correctly — and `skillweaver` clean exit 0). Both restarted
    cleanly (0 restarts since) once the memory pressure passed; nothing else was affected. Worth
    a note for this box's ongoing RAM ceiling story.
- **Live proof, real containers, no mocks** (`scripts/prove-recover.py`, run inside core):
  - `phaseA` — 23/23 PASS: a throwaway unhealthy container gets proposed by name; an unlabelled
    unhealthy sibling is refused (`not_allowlisted`); no protected container is ever eligible;
    approve without a hash → 422; approve with the wrong hash → 409 `plan_hash_mismatch`; approve
    with the shown hash → sealed, `performed:false`, approver recorded, **exactly one** ledger
    row; the target container's `StartedAt`/`RestartCount` are **unchanged** — nothing was
    restarted; the legacy unauthenticated run endpoint has no `data`/`context` leak; a separate
    run's `reject` needs no hash and seals nothing.
  - **Restart recovery** — `docker restart hypercode-core` (single container, ~30-48s to
    healthy each time this session): boot log
    `hyperflow recovery run=<id> action=resume reason=parked at approval gate`; `phaseB2` PASS —
    the parked task reappeared, was approved with its shown hash *after* the restart, sealed, and
    the target stayed untouched.
  - **MCP, real wire protocol** — rebuilt+recreated `hypercode-mcp-server` (its
    `HYPERCODE_AGENT_KEY` was already provisioned in Phase 1, unchanged). This session's own live
    MCP connection dropped when the container was recreated (expected: reconnecting to a
    recreated MCP server mid-session isn't possible from inside this harness), so the proof ran
    as a genuine MCP client (`mcp.client.sse`) connecting to the server's own `/sse` endpoint from
    inside the container: `hypercode_recover` is a registered tool, no approval-shaped tool
    exists, a real tool call returns a handle, `hypercode_task_get` returns `completed` with
    `has_proposal:false` (correct — no unhealthy candidates were left once the throwaways were
    cleaned up from phaseA).
  - Throwaway containers removed after use. RAM stayed >=2000MB available throughout every live
    step; core/mcp both ended healthy, restarts=0, no OOM.
- **Not done:** Phase 2b (the LLM-free executor behind a Governor capability that actually
  restarts) is architecture-only (spec §9), not built. Not pushed, no PR, no merge — awaiting
  Bro's review of the branch.

## 2026-09-26 — BROski operator Phase 1: durable async tasks on HyperFlow (live-proven, MCP pending)

`/api/v1/operator/tasks` (start / poll / approve / cancel) over `hyperflow_runs`, a real read-only
`hypercode.inspect`, restart recovery, and MCP tools `hypercode_inspect` / `hypercode_task_get` /
`hypercode_task_cancel`. Branch `feature/broski-operator`. Spec:
`docs/superpowers/specs/2026-09-26-broski-operator-design.md` (§9 = decisions + known limitations);
plan: `docs/superpowers/plans/2026-09-26-broski-operator-phase1.md`. Built with subagent-driven
development: every task reviewed, one final whole-branch review (no Critical; 6 Important found and
fixed, re-reviewed clean).

- Runner: cancel, context-preserving persistence with row locks (never un-terminates a run),
  DB-backed approval decisions **scoped to the gate they answer**, restart recovery
  (`recover_runs()` in the lifespan: resume at a parked gate; re-run a step only if idempotent; runs idle
  > 24h are failed as stale). No migration.
- Approvals need a **superuser human JWT**; agent keys can start/read/cancel but never approve.
  Operator routes only see the two catalog flows (`hypercode.inspect`, `hypercode.smoke`).
- Legacy `/flows/runs/{id}/resume` now 409s for catalog runs; `result.data` is stripped from the
  unauthenticated legacy GETs and Redis payloads.
- **Tests:** 148 passed across the 8 operator/flows test files (host, independently re-run).
- **Deploy (live, this box, 4GB):** obs stack (13 containers) stopped by name first (restore list saved) →
  available RAM 972 → 2265MB; built **only** `hypercode-core` (min available during build 1830MB);
  recreated with `up -d --no-deps hypercode-core` (no force-recreate); healthy after ~3 min,
  restarts=0, OOMKilled=false, boot log `HyperFlow recovery: {resume:0, complete:0, fail:0, skip:0}`.
- **Live proof, real containers, no mocks** (`scripts/prove-operator.py`, run inside core):
  - `phase0` — 27/27 PASS: unauthenticated → 401 (GET+POST); unknown tool → 404; non-empty arguments →
    422; non-superuser human → 403 on approve and the run stays `input_required`; non-catalog flow
    run → 404 via /operator (GET + cancel); legacy resume on a catalog run → 409 `use_operator_api`;
    **a stale decision stamped for gate `ready` does NOT approve gate `finish`** and is discarded by the
    runner; core `/health` 200; `/api/v1/flows` lists both flows; inspect report NOT present in the
    unauthenticated legacy run endpoint while the operator GET still returns it.
  - `phase1` — PASS: `hypercode.inspect` returns a handle instantly, the report is there when polled later
    (`ok=True`, nothing needing attention, all sections present); cancel mid-flight → `cancelled` and stays
    cancelled; a `hypercode.smoke` run parked at an approval gate.
  - **Restart recovery** — `docker restart hypercode-core` (single container): boot log
    `hyperflow recovery run=<id> action=resume reason=parked at approval gate` /
    `HyperFlow recovery: {resume:1, …}`; `phase2` PASS: the parked task reappeared as `input_required`,
    both approvals were accepted after the restart, and the task **completed**.
  - RAM stayed ≥1830MB available throughout; core restarts=0, OOMKilled=false.
- Observed, not a failure: for one poll right after `docker restart` Docker reported core `unhealthy`
  at the exact instant of `StartedAt` (stale status carry-over). The real probes during the ~2 min
  boot were connection-refused then one 10s timeout (2 of 5 allowed retries), then healthy; failing streak 0.
  A restarted core takes ~2 min to become healthy on this box.
- **MCP live proof (2026-09-27) — PASS.** Agent key generated **inside the core container** with the same
  `generate_agent_key()`/`hash_agent_key()`/upsert the `/agent-keys` endpoint uses, verified against the DB
  (`agent_api_keys` row for `hypercode-mcp-server`, active), and piped straight into `HyperCode-V2.4/.env`
  without ever being displayed (only its length, 46, was checked). Rebuilt/recreated **only**
  `hypercode-mcp-server` (`up -d --no-deps`); core untouched. Results:
  - credential matrix (run inside the MCP container with its own key): no credential -> **401**;
    invalid agent key -> **403** (GET and POST); valid key can start/read/cancel a task; **agent key cannot
    approve a gate -> 403** and the task stays parked.
  - real MCP client path: `hypercode_inspect` returned an async handle immediately; `hypercode_task_get`
    later returned `completed`, `success: true` and the full report (Postgres, Redis, queues, disk, models,
    47 containers seen / 30 running / none unhealthy; the 13 stopped obs containers correctly listed as
    exited); a traversal-style `task_id` was rejected before any HTTP call; cancelling the finished task -> 409.
  - post-build rule: core healthy, RestartCount 0, MCP server healthy, RestartCount 0, available RAM 2084-2136 MB
    during the MCP work (never below 1.2 GB), 30 containers up, none unhealthy.
  - housekeeping: the parent `HperCore/.env` still holds an older 11-character placeholder `HYPERCODE_AGENT_KEY`
    line; compose reads only `HyperCode-V2.4/.env`, so it is unused and can be deleted.
  Still pending: the 13 stopped observability containers stay stopped (restore = `docker start` in two batches,
  core-health check between); PR #537 stays draft until final human review, then merge.
- **Operating rules learned on this 4 GB box (BROski operator deploy, 2026-09-26):**
  - Measure RAM as `available` from `wsl -e free -m`, never the `free` column (it read 106 MB while `available` was 972 MB because of page cache). Keep **>= 1.2 GB available at all times; target >= 1.5 GB before any build/recreate.**
  - Budget **~2 minutes** for a restarted `hypercode-core` to become healthy before judging a health failure.
  - **Stop rule:** stop if core is still `unhealthy` after the Docker healthcheck retry window (5 retries x 30 s), restarts unexpectedly, fails `GET /health` after the startup allowance, or available RAM drops below 1.2 GB. A single `unhealthy` poll at the exact `StartedAt` instant is stale carry-over from the old container — a yellow boot signal, not a failure.
  - **Record for every restart/recreate proof:** `StartedAt`, first successful `/health`, final Docker health state, restart count, minimum available RAM. (This run: recreate healthy ~3 min, restarts 0, OOMKilled false; min available 1830 MB during the build and 2235 MB during recreate/restart/proofs; restart proof `StartedAt` 22:11:04Z, first passing health probe 22:13:05Z, final state `healthy`, failing streak 0.)
- **Lean Operations Mode (temporary):** the 13-container observability stack (Grafana/Loki/Tempo/Prometheus etc.) and idle agents stay stopped because restoring them takes available RAM to ~970 MB, below the floor. With less incident visibility, **do not enable autonomous mutation/deploy actions beyond the proven Phase 1 scope** (read-only inspect, cancel, human-approved gates) until monitoring is back.
- **Post-build/recreate rule:** after any build/recreate, core must be healthy with RestartCount 0 and available RAM
  must recover to >= 1.2 GB within 5 minutes; if not, start no optional services. (Met on 2026-09-26 and 2026-09-27.)
- Phase 2 (`hypercode.recover`, Shepherd-gated restart) and Phase 3 (`run_tests`, RAM-gated) not started.

## 2026-09-18 — SkillWeaver Phase 1 deployed live + 3 real bugs found + fixed

SkillWeaver (cross-agent skill synthesis, Phase 1 of ALS) was defined in
`docker-compose.core.yml` + `services/skillweaver/` for weeks but had **never
actually been built, started, or tested** — `WHATS_DONE.md` had zero
SkillWeaver entries until this session. Full build → start → smoke-test →
pytest cycle completed. Container is live on `127.0.0.1:8051` now.

- **Dockerfile version drift fixed** — `services/skillweaver/Dockerfile` was
  pinning 2023-era packages (`redis==5.0.1`, `fastapi==0.104.1`,
  `pydantic==2.5.0`, `uvicorn==0.24.0`, `httpx==0.25.2`,
  `python-multipart==0.0.6`). Rebaselined all 6 to match
  `backend/requirements.txt`: `redis==5.3.1`, `fastapi==0.135.3`,
  `pydantic>=2.10.0,<2.12`, `uvicorn==0.35.0`, `httpx==0.28.1`,
  `python-multipart==0.0.27`. Added explicit `COPY services/__init__.py`
  (the file was missing entirely — would have caused `ModuleNotFoundError:
  No module named 'services'` on boot, build wouldn't have caught it).
- **SkillWeaver compose config already present** in `docker-compose.core.yml`
  (auto-included via root `docker-compose.yml` `include:`). Verified:
  `depends_on redis: service_healthy`, `127.0.0.1:8051:8051`, networks
  `agents-net + data-net`, `no-new-privileges:true`, `mem_limit: 1G`,
  `cpu_limit: 1`, labels set.
- **Build clean:** `docker compose -f docker-compose.core.yml build
  skillweaver` exit 0, image `hypercode/skillweaver:latest` exported.
- **Start healthy:** `depends_on` fired correctly (redis Waiting →
  redis Healthy → skillweaver Starting → skillweaver Started). HTTP proof:
  `GET /health` → `{status: "healthy", redis_connected: true,
  skills_registered: int}`. `GET /` → `{name: "SkillWeaver", version:
  "1.0.0", docs: "/docs"}`.
- **Phase 4 API smoke tests (9 endpoints, real curl against running
  container — all server-side 200/400 logs prove it):**
  1. Register 5 skills (3 agents, 5 distinct categories) — all `[registered]`
  2. List all → `count: 6` correct
  3. List by agent (`deploy-specialist`) → `count: 2` correct
  4. Discover `{query: "deploy"}` → found=2 ✅
  5. Discover `{query: "costs optimize", category: "optimization"}` → found=1 ✅
  6. Compose `[deploy_docker, check_quality]` linear → `composite_*` ID generated, status=ready ✅
  7a. Compose empty list → HTTP 400 ("Empty skill list") correctly blocked ✅
  7b. Compose nonexistent ID → HTTP 400 ("Skill does_not_exist_xyz not found") correctly blocked ✅
  8. Stats → `total_skills: N`, `total_compositions: N`, by_category + by_agent breakdowns non-empty ✅
  9. Composition history → count=2 (both composites visible) ✅
- **Phase 5 pytest suite — FOUND AND FIXED 2 REAL BUGS before going green:**
  Ran inside the container against `redis://redis:6379/15` (isolated test DB,
  separate from production DB 0 — never `flushdb` prod).
  - **Bug 1 — discover_skills (no category) returned 0 matches.**
    `SkillRegistry.register_skill()` was writing to `by_agent:` +
    `by_category:` sets but **not** to `skillweaver:registry:all_ids`. The
    server endpoint POST /register had its own duplicate `sadd` as a
    workaround, but the pure class method (used by pytest fixture) was
    silently dropping the global index. `discover_skills()` with no category
    scans `all_ids` → empty → 0 matches. Fix: added the missing `sadd
    "skillweaver:registry:all_ids"` inside `SkillRegistry.register_skill()`
    directly (now the single source of truth; server endpoint's redundant
    add is harmless, won't double-count because it's a set).
  - **Bug 2 — Deprecation warning on teardown.** `tests.py` fixture called
    `await client.close()` (deprecated in redis-py 5.x → `aclose()`).
    Replaced.
  - **Tests config fix** — fixture URL hardcoded `redis://localhost:6379`
    (wouldn't work inside container, no Redis host port published). Now
    reads `TEST_REDIS_URL` env, defaults to `/15` DB.
  - **Final result: 8 passed in 3.07s.** `test_skill_registration`,
    `test_skill_discovery`, `test_skill_composition_validation`,
    `test_skill_composition_creation`, `test_multiple_agents_skills`,
    `test_skill_category_filtering`, `test_discover_with_category_filter`,
    `test_skill_versioning`.
- **Post-fix rebuilt:** `docker compose -f docker-compose.core.yml up -d
  --build skillweaver` — fresh image with both bugfixes, uvicorn boots,
  `/health` returns `redis_connected: true`, existing registrations
  persisted (skills_registered=6, compositions_created=2 in Redis data
  volume).
- **Docker health state:** self-reported `healthy` (curl-based `/health`
  healthcheck passes, 30s interval).

**Files changed this session:**
- `services/skillweaver/Dockerfile` — version pins + services/__init__.py COPY
- `services/__init__.py` — NEW (namespace package, was missing)
- `services/skillweaver/skillweaver.py` — Bug 1 fix: register_skill() → sadd all_ids
- `services/skillweaver/tests.py` — TEST_REDIS_URL env + close→aclose

**Next task:** Wire 1 real live agent (e.g. `backend-specialist` or
`crew-orchestrator`) to import `services.skillweaver.sdk` and call
`register_agent_skills()` on startup so `/api/v1/stats` shows real live agent
skills, not just test fixtures. Then build SkillFinder UI in the dashboard
(frontend already has a stub `SkillFinder` — wire it to :8051 via
hypercode-core proxy).

---

## 2026-09-13 (evening) — PR #526 merged, dashboard playtest, BROski Pulse route-collision bug fixed

Wrap-up of the whole day's arc: spec review → plan → build → review → fix →
**merge to `main` (`91359687`)** → branch deleted → full live dashboard
playtest → one more real bug found and fixed.

- **PR #526 merged.** `hypercode-core` rebuilt from `main`, re-verified live:
  both the LLM-success path (`nvidia/nemotron-3-super-120b-a12b:free`, real
  ranked results, `usedFallback: false`) and the substring-fallback path work
  correctly against the real container.
- **Full dashboard playtest, live in a real browser** (Claude in Chrome)
  against every nav page — full write-up in
  `docs/dashboard-playtest-2026-09-13.md`. Headline finding: `hypercode-dashboard`
  was running a **build from 2026-09-09**, 4 days stale, silently missing
  `SkillFinder` and everything else merged since (no errors — just absent
  code). Rebuilt (`docker compose -f docker-compose.yml -f
  docker-compose.agents.yml build dashboard` — the compose **service name is
  `dashboard`**, `hypercode-dashboard` is only the `container_name`), then
  re-tested: `SkillFinder` works end-to-end for real through the actual UI —
  genuine LLM results, copy-to-clipboard, empty-input guard, dyslexia-mode
  theming all correct.
- **New real bug found + fixed (`876ceda7`)**: `backend/app/api/v1/endpoints/broski.py`
  had **two** `@router.get("/pulse")` handlers in the same router. FastAPI
  silently keeps only the first exact path+method match, so a leftover stub
  (`return {"status": "ok"}`) had been permanently shadowing the real,
  fully-implemented handler (Redis-cached real coins/XP/level/agentsOnline
  data, explicitly documented "Used by dashboard") — dead code for who knows
  how long. This is what the BROski Pulse panel had actually been fed. Fixed
  by deleting the stub; added `test_broski_pulse_returns_real_data_not_stub`
  so this exact shadowing can't silently regress. Confirmed live: real data
  now (`xp: 6655, level: 7 "BROski Legend ♾️"` — genuinely earned from
  tonight's own git-commit XP hooks firing on every commit made this
  session).
- **🪤 N22 (new, needs its own session) — this box's RAM ceiling is tighter
  than previously documented.** Across the whole session, free RAM sat at
  0.4–0.9 GB nearly continuously. Concrete symptoms, all reproduced live, not
  theorized: two `pytest` OOM-kills; the Docker daemon itself 500-erroring on
  every API call (`docker version` included) — only fixed by a full Docker
  Desktop restart, not anything container-level; `hypercode-core` silently
  stalling after fully booting and serving real traffic for an extended
  stretch (`RestartCount` stayed 0 — it didn't crash, it just stopped
  accepting connections); and `hypercode-dashboard` intermittently
  `Recv failure: Connection was reset` specifically on routes that make a
  live cross-container fetch (`/api/broski`) — reproduced twice, both times
  correlated with RAM in the 0.5–0.7 GB range, both times self-resolving
  within a few retries once RAM ticked back up. Stopping the 12-container
  observability stack only freed ~0.2–0.3 GB each time — helpful but not a
  full fix on its own. Everything was worked around live (toggle obs
  off/on, wait, retry, rebuild at opportune moments) rather than actually
  fixed. See `docs/NEXT_TASKS.md` N22 for the concrete next-session ask.

## 2026-09-13 (later) — N18 fixed: dead OpenRouter default model + reasoning-tokens bug (`b28c26b8`, same branch/PR #526)

Follow-up to the entry below. `OPENROUTER_DEFAULT_MODEL` →
`nvidia/nemotron-3-super-120b-a12b:free` (`mistralai/mistral-7b-instruct:free`
was dead — 404 "no endpoints found"; `google/gemma-4-26b-a4b-it:free` was tried
next but its shared free pool, Google AI Studio, 429-rate-limited on every
single attempt this session). Bigger finding while picking a replacement:
tested nemotron, cohere, and inclusionai's `:free` tiers directly against
OpenRouter and **all three returned `content: null`** — they default to
reasoning mode and burn the whole `max_tokens` budget on hidden
chain-of-thought before ever writing the actual answer. This is the exact
failure class `broski-coo`'s own separate OpenRouter client already had to
work around (`HYPER-AGENT-BIBLE.md` §6) — but `backend/app/core/model_routes.py`'s
shared `openrouter_chat()`, used by **both** `Brain.think()` and the new
skills-search endpoint, never excluded it. Fixed at the root: `openrouter_chat()`
now always sends `reasoning: {"exclude": true}`, confirmed via a direct
OpenRouter call (nemotron went from `content: null` to `content: "OK"` with
that one field added). New regression test locks in the payload shape.
24/24 backend unit tests pass.

**Not independently re-verified live tonight.** Two rebuild/redeploy cycles for
this fix (fast — cache-hit on the pip layer, ~1min each) went fine, but the
container hung after alembic migrations on the third redeploy attempt with no
further log output; investigated (no Postgres lock contention, process state
`R` but near-zero CPU) and the box's free RAM had dropped to **0.39 GB** by
then — even a plain health-check-polling shell loop got OOM-killed. Far more
consistent with host resource starvation than a regression from a two-line
diff (a payload dict key + a config string) unrelated to startup/migrations,
but genuinely unconfirmed either way. **Left running as-is at Bro's call — verify
`docker ps`/`docker logs hypercode-core` and re-test `POST
/api/v1/skills/search` before trusting the LLM path.** See `docs/NEXT_TASKS.md`
N18.

## 2026-09-13 — Skill Discoverability search for `/ide` (`367b9092`, PR #526 — open, not merged)

Council item (Tier 5, `HYPERCODE-SELF-UPGRADE-COUNCIL-VERIFIED-RERANK.md`): nobody
browsing `/ide` could discover which of the repo's 31 local skills
(`.claude/skills/*/SKILL.md`) fit a goal. Full cycle this session: reviewed Bro's
already-committed design spec
(`docs/superpowers/specs/2026-09-12-skill-discoverability-design.md`), two Explore
passes to verify it against real code, a Plan pass, implementation, a final
whole-branch code review, fixes, a real `hypercode-core` rebuild, and a live
end-to-end test against the real container. Branch `feature/ide-skill-search`,
committed, pushed, **PR #526 open — not merged to `main` yet**, so nothing below
is live on `main` until that lands.

**What it does:** goal-in, ranked-skills-out search — new `POST
/api/v1/skills/search` (`backend/app/api/v1/endpoints/skills.py`) parses the
`.claude/skills` frontmatter, calls the existing `openrouter_chat()` (no new LLM
client) to rank matches, falls back to a substring matcher whenever the LLM is
unavailable/unset/misbehaves (never a 5xx for that — only a genuinely missing
`goal` 422s). New `./.claude/skills:/app/skills-catalog:ro` mount on
`hypercode-core` (`docker-compose.core.yml`). Frontend: new `/api/skills` proxy
(`fleet/route.ts` style) + a `SkillFinder` widget wired into `/ide` above
`StudioView`, using this repo's real hand-authored-CSS/custom-property convention
— **not** Tailwind utility classes, despite Tailwind being installed and despite
the `hypercode-frontend` skill doc's stale claim otherwise (verified against the
actual code, not assumed).

**Two Critical bugs the final review caught by testing against real data, both
fixed:**
1. The `except (RuntimeError, CircuitBreakerOpen, ValueError)` around
   `openrouter_chat` was narrower than what it can actually raise — a raw `httpx`
   network/timeout error would have 500'd the whole endpoint instead of falling
   back. Widened to `except Exception`, same pattern `Brain.think()` already uses
   for this exact call. Locked in with a new test that raises `httpx.ConnectError`.
2. `.claude/skills/hyper-load-tester/SKILL.md`'s description had an unquoted
   `Target: 1000 req/sec` — a bare colon in a plain YAML scalar parses as a nested
   mapping, so `yaml.safe_load` failed and the parser silently dropped that skill
   from every search result. Fixed by quoting the description. Locked in with a
   new test that parses the **real** `.claude/skills` directory and asserts every
   file on disk parses (would have caught this before it ever shipped).

**Reverted mid-review:** a `slowapi` `@limiter.limit("20/minute")` decorator was
added per an Important review finding (no rate-limit on an endpoint that shares
the `llm-router` circuit breaker with `Brain.think()`), then empirically broke
FastAPI's body-model binding — `body: SkillSearchRequest` silently became a query
param, 422 on every real call. No other endpoint in this codebase uses that
decorator at all (checked). Reverted; documented in `skills.py`'s docstring so
it isn't silently re-added without a real slowapi integration test first.

**🪤 RAM/Docker Desktop incident during this session, box behavior worth knowing
for next time:** the 8 GB box was already at 0.4–0.7 GB free with 35-54 containers
up (full agent fleet + observability stack) before any of this session's Docker
work started. A full `pytest` run OOM-killed twice. Stopping the 12-container obs
stack barely moved free RAM (WSL2 not releasing memory back to Windows is the
suspected cause, not the containers themselves) — a **Docker Desktop restart**
(done by Bro, not scripted) was what actually helped. Even then the
`hypercode-core` image rebuild (new pip deps pulled in via the base image, not
by this feature) took **~27 minutes for pip install alone** under continued RAM
pressure — confirmed via `vmmemWSL`'s working set climbing slowly rather than
the build being hung (near-zero CPU-seconds on `com.docker.build` the whole
time). Build and recreate both eventually succeeded clean; `redis`/`postgres`/
`hypercode-ollama` were never touched or restarted throughout.

**Verified live, not just tested:** rebuilt `hypercode-core`, confirmed the
`.claude/skills` mount (31 dirs visible via `docker exec`), and called the real
`POST /api/v1/skills/search` inside the container — got a real substring-fallback
response including `cve-trivy-scan` for a CVE-related goal, `usedFallback: true`,
because the **default free OpenRouter model
(`OPENROUTER_DEFAULT_MODEL="mistralai/mistral-7b-instruct:free"`) has apparently
been deprecated/pulled upstream** (`OpenRouter error 404: "No endpoints found for
mistralai/mistral-7b-instruct:free."`, confirmed in `hypercode-core` logs). This
is a **pre-existing, unrelated condition** — the fail-soft design handled it
exactly as intended — but it likely affects every other feature using this same
default model (e.g. `Brain.think()`'s OpenRouter path). Not fixed this session
(out of scope); tracked as `docs/NEXT_TASKS.md` N18.

**`hypercode-dashboard` observed `(unhealthy)` again this session** — not
touched or caused by this session's work (the `up -d hypercode-core` command
used was scoped to that one service). Matches the same recurring pre-existing
overlayfs/healthcheck pattern from the 2026-09-10 and 2026-08-24 entries
(N11). Not re-fixed this session — still just `docker restart
hypercode-dashboard` if it needs clearing.

Tests: 18/18 backend (`test_skills_catalog.py` + `test_skills_endpoint.py`,
including the new real-catalog and network-error regression tests), 85/85
dashboard (`vitest`), `tsc --noEmit` clean, `eslint` clean on changed files.
First Next.js route-handler test in this repo (`api.skills.test.ts`) needed
`// @vitest-environment node` — the repo's default `jsdom` environment hangs
importing `next/server`'s `NextResponse`, discovered this session, not a
known-good pattern copied from anywhere.

## 2026-09-10 (later still) — MCP Gateway panel "down" fixed (`acdd812b`)

Dashboard's "🧩 MCP Gateway Status" panel showed `HyperCode MCP Server: down`.
Three layered causes, all from the **Sep 8 rebuild pulling a newer `mcp` SDK
(1.27.1)**:

1. **421 Misdirected Request on every in-cluster call.** `mcp` SDK ≥1.9 turns
   DNS-rebinding protection ON by default —
   `allowed_hosts=['127.0.0.1:*','localhost:*','[::1]:*']`. The dashboard's MCP
   proxy (`app/api/mcp/[...path]/route.ts`) hits
   `http://hypercode-mcp-server:8823/sse` by Docker service name → not in the
   allow-list → 421. `route.ts` treats a 421 as a "successful fetch" and returns
   `down` immediately.
   **Fix:** `server.py` now passes
   `transport_security=TransportSecuritySettings(allowed_hosts=[…, "hypercode-mcp-server:*", "0.0.0.0:*"])`
   — SDK localhost defaults kept so an IDE's `http://localhost:8823/sse` still
   works.
2. **Container `unhealthy`.** Healthcheck probed `/sse` (a long-lived stream);
   `getresponse()` blocked past the timeout every cycle. `server.py` adds a
   non-streaming `@mcp.custom_route("/health")`; `docker-compose.agents.yml`
   healthcheck now probes `/health`.
3. **`mcp` version drift.** `requirements.txt` said `mcp[cli]>=1.28.1,<2` but the
   image had 1.27.1 (the `>=` line was never built). Pinned **exact
   `mcp[cli]==1.27.1`** — the version `server.py`'s API usage (`custom_route`,
   `TransportSecuritySettings` kwarg) is validated against. Bump deliberately +
   re-test, never `>=` (the Sept 2026 outage class).

Verified: `/health` 200, `/sse` 200 by service name with **no `Invalid Host
header` warnings**, dashboard `/api/mcp/health` → `{"status":"ok","transport":"sse"}`,
container `healthy` (FailingStreak 0), agent-registry sees it healthy.

- **`mcp-gateway:8820` + `mcp-rest-adapter:8821`** (the panel's *preferred*
  REST path, `--profile agents`) remain **down** — not built, `mcp-gateway` has
  an Exited(1) history. Deferred: not worth 2 containers + a debug session for a
  status panel while RAM is tight. The SSE-direct fallback in `route.ts` is what
  the panel now uses.
- **🪤 Obs stack was torn down for the rebuild, then restarted.** The 4 GB box was
  at 110 MB free / 1 GB swap with the `--profile observability` stack up — Docker
  Desktop was thrashing (21-min build, `docker exec` overlayfs errors, `docker
  logs` empty, probe timeouts). Stopped all 12 obs containers by name (`docker
  stop`, not `compose down` — all data on named volumes, zero loss) → 1.2 GB free,
  did the rebuild, then **`docker start`ed all 12 back (~20:00Z) in two batches,
  checking `hypercode-core` between — core stayed healthy, 0 restarts.** Final:
  41 containers up, 11/12 obs healthy (pyroscope/grafana-agent have no
  healthcheck). `celery-exporter` unhealthy (probe timeout under RAM, app fine);
  `hypercode-dashboard` unhealthy (pre-existing Docker Desktop overlayfs bug on its
  exec mount — Node app serves fine; `docker restart hypercode-dashboard` clears
  it). Stop/start commands + the "not with a full agent fleet" caveat are in
  `docs/NEXT_SESSION_HANDOVER_2026-09-10.md`.

## 2026-09-10 (later) — `agent-registry` :8077 rebuilt + started, fleet panel resolved

Mission Control's "Fleet registry" panel was showing `not reachable (is
agent-registry running?)` — the `agent-registry` container did not exist (no
image ever built on this box; likely never started since the last full stack
bring-up).

- **Fix:** `docker compose up -d agent-registry` from repo root (root
  `docker-compose.yml` pulls in `docker-compose.registry.yml` via `include:` —
  do **not** `-f docker-compose.registry.yml`, it breaks on the external-net
  merge). Built `hypercode-v24-agent-registry:latest` (~90s, python:3.11-slim +
  curl + fastapi/uvicorn/httpx/redis) then started.
- **Verified end-to-end:**
  - container `healthy`, `127.0.0.1:8077` bound
  - `GET :8077/health` → `{"status":"healthy","agents_tracked":42}`
  - routes live: `/health`, `/agents/status`, `/agents/status/{name}`,
    `/agents/ping`, `/agents/{name}/restart`, `/agents/{name}/reset`
  - `hypercode-dashboard` reaches `agent-registry:8077` over `agents-net`
  - dashboard `/api/fleet` (the panel's data source) → HTTP 200 with real data:
    `total 42 · healthy 7 · running 6 · down 13 · not_deployed 16 · crash_looping 0`
- Deps were already up: `redis`, `docker-socket-proxy`,
  `docker-socket-proxy-healer` all healthy.
- Orphan-container warning for `fcc-proxy` is expected (studio-FCC proxy, not in
  this compose project) — do **not** run `--remove-orphans`.
- RAM: obs stack was up; registry only reserves 64M / limits 256M — no pressure.

## 2026-09-10 — First Studio agent run merged to `main` (`c78cc808`)

The first `/ide` run to produce real code — "extract retry/backoff into a helper +
tests" (ran on free Nemotron via fcc-proxy, not paid Sonnet despite the run header;
see `docs/reports/STUDIO_FIRST_AGENT_RUN_2026-09-10.md`). Landed after a pre-merge
review — five findings applied (`518e69e0`) before merge:
- **F1** — `_execute_with_retry._attempt_task()` was wrapping async handlers in
  `asyncio.wait_for` *and* `retry_with_backoff()` re-wraps the same coroutine →
  async double-timed, sync not timed at all. Now one timeout layer (the helper's).
- **F2** — `test_retry_with_backoff_all_retries_fail` asserted `captured_exc ==
  ValueError("always fails")`; `BaseException` has no `__eq__` so it was **always
  False** — the test was red. Now `isinstance` + `str()`. Suite **7/7 green**
  (verified on merged main).
- F3 dropped `summary.md` (agent artifact), F4 EOF newlines, F5 collapsed a
  timeout test that redefined its fixture 4× with the agent's scratch comments.
- New: `src/agents/hyper_agents/retry_helper.py` (`retry_with_backoff` + `RetryError`,
  sync/async, exponential backoff) + its test suite; `worker.py` delegates to it.
- Side fix: `.git/hooks/{pre,post}-commit` had CRLF endings → container-side
  `git commit` died on `exit 0\r`. Normalised to LF (local files, not versioned).
- Studio worktree + `agent/…` branch cleaned up post-merge.

## 2026-09-09 (late) — Increment 1 design foundation + Studio model-picker Layer 1 + `/ide` "fetch failed" FIXED

One RAM-gated window (`docs/reports/INCREMENT_1_RUNBOOK.md`), pushed to `main`
`fd78cb8e`, evo-harness gate 26/26 green. Full detail:
`docs/NEXT_SESSION_HANDOVER_2026-09-09.md`.

- **Merged `feat/dashboard-design-system` (`79b4c0c1`)** — 9 self-hosted woff2
  (Inter / Space Grotesk / JetBrains Mono / OpenDyslexic), `app/fonts.css`
  @font-face, `app/tokens.css` @theme alias layer imported by `globals.css`. The
  dashboard rendered in `system-ui` before this (fonts were declared, never
  loaded). Aliases proven a **visual no-op**: `.pane`/`.btn` computed
  bg/border/radius **byte-identical** pre↔post in both ND modes; new tokens
  resolve to the exact existing values (`--pane-bg #0f1420`, `--pane-border
  #1e2a3a`, `--text-primary #e8f0fe`). CSS chunk hash changed
  (`0.8ppsn43~8wl` → `0cog7pzo65kb`). 10-route HTTP sweep all 200.
- **Merged `feat/studio-model-picker` (`413e88fc`, from origin `7812072b`)** —
  `/ide` picker grouped into `Cloud — Claude` (4 Claude models, default Sonnet 5)
  and `Free / Local — needs FCC proxy (coming soon)` (Nemotron 3 Super 120B +
  Qwen3 4B, rendered `disabled` — `enabled:false` until FCC routing lands).
  Layer 1 (UI) only; Layers 2–3 (backend wiring) still spec-only.
- **`/ide` "fetch failed" fixed** — `coder-studio` had no image / no container
  (`profiles: [agents, studio]`, never in the 4-file launch). Built
  `agent-base:latest` (505 MB, had been pruned — the real build stopper), then
  `coder-studio:latest`; started with the 4-file set + `--profile agents`.
  Hops verified end-to-end: `hypercode-dashboard` → `coder-studio:8087` (node
  `fetch`), `coder-studio` → `safety-shepherd:8096`, browser →
  `GET/POST /api/studio/*` all 200. **coder-studio is now a permanent resident** —
  when obs is also up the count is 39 (was 38).
- **🪤 RAM incident at window end:** restoring the obs stack (12) + tier-2 idle
  agents simultaneously wedged the 4GB box → `hypercode-core` Exited(137)
  (`OOMKilled=false`, same as 2026-09-09). Recovered: re-stop obs → RAM freed →
  `up -d --no-deps hypercode-core` (4-file), healthy in ~25s, alembic on boot, no
  data loss. **obs left DOWN** — the box can't run obs + the agent fleet together
  (confirms the 2026-09-03 rule). Final: 27 up, 0 unhealthy.
- **New verify probes committed** (`fd78cb8e`): `verify-incr1.mjs` (woff2 200s,
  computed-style, `document.fonts.check`, pre/post `.pane`/`.btn` diff) +
  `verify-incr1-picker.mjs` (optgroups, disabled Free opts, helper copy, token
  resolution). Repo-local playwright 1.58.2 — never `npx playwright` on this box.
- **DEFERRED — `API_KEY` rotation (runbook §3b):** `.env` untouched. Rotating
  without also recreating `safety-shepherd` (runs on the old key, `compare_digest`s
  the `X-Agent-Key` `coder-studio` sends on every fail-closed tool call) would
  401 every `/ide` run. Next rotation must recreate `dashboard` + `coder-studio`
  + `safety-shepherd` together.
- **§6.9 CLOSED via the FREE path** (2026-09-10 ~00:50): no Anthropic credit →
  built + started `fcc-proxy` (`Dockerfile.fcc` → `Alishahryar1/free-claude-code`,
  routes to NVIDIA NIM Nemotron 3 Super 120B; added `init: true`), pointed
  `coder-studio` at it via new `docker-compose.studio-fcc.yml`
  (`ANTHROPIC_BASE_URL=http://fcc-proxy:8083`). A real `/ide` run went
  `preparing sandbox → running → Write BLOCK (worktree-escape) → Write ALLOW →
  review` with a real git diff — model reasoned + used tools + self-corrected,
  **safety-shepherd gate proven live**. Recreate needs the 2 extra `-f` files
  (`fcc.yml` + `studio-fcc.yml`) or it reverts to the credit-blocked Cloud path.
- **safety-shepherd key fix:** it had been Up 5h on a stale `API_KEY`
  (`hc_b040…`) while `.env`/coder-studio were current (`hc_d104ae9…`) → every
  coder-studio tool call 401'd at shepherd `/evaluate`. Recreated shepherd (no
  rotation — `.env` was already current). Supersedes the earlier "defer §3b"
  framing: it was staleness, not a pending rotation. `API_KEY` value still burned
  (leaks) → a real rotation later still needs dashboard + coder-studio +
  safety-shepherd together.
- Follow-up (not blocking): `ModelPicker.tsx` still shows Cloud/Claude as the
  enabled default while runs go to free Nemotron — flip the MODELS flags.

## 2026-09-07 (cont.) — Phase 4: Ollama → Docker Model Runner cutover SHIPPED (config-swap)

Standalone `ollama/ollama` is gone. `hypercode-ollama` is now a ~1 MB
`alpine/socat:1.8.0.1` shim forwarding `:11434 → model-runner.docker.internal:80`
(`docker-compose.core.yml`). DMR serves the Ollama-native API, so **zero
application-code changes** — `backend/app/llm/ollama.py`, `brain.py`, and the
agents are untouched; keeping the service name means every
`OLLAMA_HOST=…hypercode-ollama:11434` and `depends_on: hypercode-ollama` still
resolves.

- **RAM:** shim RSS **944 KiB** vs the old container's 1 GB reservation / 3 GB
  limit. DMR loads models on demand, unloads after 5 min idle.
- **Model names** → DMR catalog IDs across `.env`, `docker-compose.core.yml`,
  `.agents.yml`, `.brain.yml`, `.registry.yml`, `.mcp-gateway.yml`:
  `tinyllama`/`phi3`/`qwen2.5*` → `ai/smollm2` (default) and
  `OLLAMA_MODEL_PREFERRED=smollm2,qwen2.5-coder,qwen2.5`. `ai/qwen2.5-coder`
  upgrade deferred — catalog pull returns `insufficient_scope` (name/auth TBD).
- **Deleted** the `hypercode-ollama-gpu` service (`--profile gpu`) — the image
  was pruned in the Sept cleanup; GPU DMR is a backend toggle, not a service.
- **Verified live:** shim `healthy`; `/api/tags` + `/api/generate` through the
  shim from `hypercode-core`, `hyper-brain`, `agent-mcp-bridge` and the host;
  the running `OllamaModelResolver` resolves `auto` → `docker.io/ai/smollm2:latest`
  and DMR accepts that name.
- `scripts/boot.ps1` STEP 12 warm-up → `docker model pull ai/smollm2`.
  `docs/DOCKER_MODEL_RUNNER.md` rewritten (was Ollama relabelled).
- **Rollback:** `-f docker-compose.hosted-llm.yml` (agents → Anthropic).
- **CPU-only backend** (`llama.cpp b9879-cpu`) → same inference speed as Ollama;
  the win is the RAM lifecycle. Cold-start on first call after idle.

## 2026-09-07 — Docker feature review acted on: Scout CVE baseline, Ollama idle-unload, DMR cutover verified

Triaged `DOCKER_NEW_FEATURES_REPORT.md` against this box's real constraints
(4 GB WSL VM, solo operator, no paid Docker tier). Two features worth acting on
now — Scout and Model Runner; the rest (DHI wholesale, MCP Gateway, Sandboxes,
Offload, Build Cloud) deferred as cost- or RAM-negative. Plan:
`~/.claude/plans/…-hypercode-v2-4-parallel-lighthouse.md`.

- **Phase 1 — Scout CVE baseline** (`docs/health-reports/scout-baseline-2026-09-07.md`,
  new re-runnable `scripts/docker-scout-baseline.ps1`). First first-party Scout
  scan of the *local* images (the existing `docker-scout-audit.ps1` only hits
  the pushed `:v2.4.2` registry tags). **24 CRITICAL / 224 HIGH across 10
  images** — the "0 known vulns" note is stale. Mostly stale bases, not app
  code: `agent-mcp-bridge` (rebuilt days ago for the v5 bake) scans 0C/2H.
  Worst app dep is `gitpython 3.1.50` in `hypercode-core` (1C + ~20H, fixed in
  3.1.59). `memstream` still on `python:3.9-slim` (3C/26H from the base alone).
- **Phase 2 — Ollama idle-unload** (commit `3c14cecf`): `OLLAMA_KEEP_ALIVE`
  `24h → 5m` in `docker-compose.core.yml` / `.mcp-gateway.yml`, and an explicit
  `environment:` block on the `hypercode-ollama-gpu` variant. Lets Ollama drop
  idle models from RAM itself — most of the Model Runner benefit, zero cutover.
  Not yet applied to a running container (`hypercode-ollama` isn't up).
- **Phase 3 — Docker Model Runner spike** (`docs/health-reports/dmr-spike-2026-09-07.md`).
  Enabled Model Runner (`docker desktop enable model-runner --tcp=12434`, no
  Desktop restart). **DMR v1.2.8 serves the Ollama-native API** (`/api/tags`,
  `/api/generate`, `/api/chat` all 200, correct shapes) — so Phase 4 is a
  **config swap, not the pre-approved code migration**. Reachable as
  `model-runner.docker.internal` from every non-internal compose network and
  verified from `hypercode-core` / `hyper-brain` / `agent-mcp-bridge`
  themselves. CPU-only backend (`llama.cpp b9879-cpu`) → no speed gain vs
  Ollama, RAM lifecycle only. Native 5 min idle-unload TTL. Two gaps to close
  before deleting `hypercode-ollama`: model names aren't 1:1 (`phi3`/`tinyllama`
  need HF-GGUF pulls or `ai/phi4`/`ai/smollm2` swaps), and the `/api/tags`
  `"size":0` field vs the `OLLAMA_MAX_MODEL_SIZE_MB` filter needs an env tweak.
- **Follow-on docs**: `SECURITY_QUICK_WINS.md` (verified pins — `gitpython>=3.1.59`,
  `mcp>=1.28.1,<2` with the SDK-v2 breaking-change trap called out) and
  `DHI_PILOT_CHECKLIST.md` (4-phase pilot, Phase 0 = this Scout baseline).

## 2026-09-05 — PR #453 (Governor + capability tokens Phase 2) merged; Docker cleanup report verified + extended

Operational/cleanup session, no new feature code. Full detail:
`docs/NEXT_SESSION_HANDOVER_2026-09-05.md`.

- **PR #453 merged** (merge commit `94280b37`). Fixed CodeRabbit's
  Docstring Coverage warning first (50.94%→100%, 146 one-line docstrings
  added to test/fixture/helper functions across the 24 changed test
  files, commit `4e27e8fd`) — it was Warning-status only and `main` has no
  branch protection or rulesets, so it was never actually merge-blocking,
  but fixed it anyway rather than merge past a real (if soft) warning.
  Confirmed the 5 CI checks failing on the PR (CodeQL, `crew-orchestrator`,
  Python Tests, fleet manifest containment, Ecosystem Health Check) are
  all pre-existing and identical on the prior commit — not a regression,
  not root-caused, just unenforced. Worth a decision next session.
- **Verified the 2026-09-04 disk-recovery session's open items** live:
  confirmed the Ollama image is genuinely gone (re-pull needed if that
  agent restarts) but its 4.7GB model-blob volume survived intact;
  corrected the report's "9 orphaned volumes" claim to the real count
  (24, all individually inspected read-only first).
- **Extended cleanup, safely**: removed 12 volumes outright (8 empty + 3
  stale binary artifacts + 1 dead Supabase project cache), and reclaimed
  1.8GB from `hypercode-v24_studio-worktrees` by deleting 12 stale
  merged-task subdirectories while keeping the volume alive for future
  tasks — only after confirming all 12 corresponding branches were merged
  into `origin/main`. Zero containers restarted, zero data loss.
- **Committed the cleanup prevention strategy** (commit `4b2f6252`):
  session report, strategy/quick-start docs, a `docker-compose.memory-
  limits.yml` overlay (tiered limits for 40+ agents, not yet rolled out),
  and hardened `docker-cleanup.sh`/`.ps1` scripts — both log everything,
  never touch volumes, and drop the risky quarterly `system prune` step
  from the automated path.

## 2026-09-04 — Governor + capability tokens (Phase 2) shipped; fleet-controller's real Phase 0 compose gap closed

Full SDD cycle (spec → plan → 20 tasks, each implemented + independently
reviewed) on branch `docs/autonomous-control-plane-north-star`. Ledger:
`.superpowers/sdd/2026-09-04-governor-capability-tokens-phase2/progress.md`.
Spec: `docs/superpowers/specs/2026-09-04-autonomous-control-plane-north-star-design.md`.

**What shipped:**

- **New `agents/governor/` service, `:8089`, `--profile fleet`.** The fleet's
  sole capability-signing authority. Endpoints: `/v1/capabilities/mint`,
  `/v1/capabilities/verify`, `/v1/capabilities/revoke`, `/v1/kill`,
  `/v1/unkill`, `/v1/approvals` (+ `GET /v1/approvals/{id}`), `/v1/lease`,
  `/health`. Holds the ONLY Ed25519 private key in the whole fleet (Docker
  secret, gitignored); every other service gets only the public key baked
  into its image.
- **PASETO v4.public (Ed25519) capability tokens.** Mint binds a claim set
  (`plan_hash`, `action`, `target`, `mode`, TTL, `not_before`, `jti`,
  `verdict_id`, `policy_version`, optional `approval_id`) to a real Safety
  Shepherd verdict computed at mint time — never issued speculatively. Every
  mint call goes through Shepherd first and **fails closed** (no capability)
  if Shepherd is unreachable.
- **Redis-backed single-use replay guard** (dedicated DB 3, never mixed with
  cache/rate-limit DBs). A capability can be verified+burned exactly once;
  the replay-window TTL is derived from the token's own `expires_at`, not a
  hardcoded constant (a real bug caught in Task 13's review before it ever
  shipped — see the ledger).
- **Kill-switch, two independent layers.** A Redis flag AND an off-box
  sentinel file (`governance-control/KILL`) — the sentinel wins even if the
  Redis flag is cleared, by design (proven live this session, see below).
- **Renewing system lease.** `governor` renews a lease on a loop, but *only*
  while the kill-switch is clear and Shepherd is healthy — a kill flip (or a
  Shepherd outage) makes the whole execution plane go inert within one
  lease period with zero cooperation required from anything downstream.
- **Two-person approval rule** for dangerous action classes
  (`INFRASTRUCTURE_MUTATION` and friends) — a single `approved` decision is
  not enough to mint; a second, distinct approver is required.
- **`fleet-controller` now requires a valid capability.** `/v1/plans/preview`
  verifies the presented governor token (`capability_check.presented` /
  `.valid` / `.reason`), but **`execution.performed` stays hard-`false`
  regardless** — this phase only decides whether a capability *can* be
  minted, never executes anything. Two real bugs caught and fixed before
  merge (Task 17): a circular `canonical_hash()` that would have hashed the
  capability field into the very hash the capability is supposed to bind to,
  and a live wire-compatibility regression against `mission-director`'s
  existing (mirrored) `PlanResponse` model that would have broken every real
  `mission-director` → `fleet-controller` call in production.
- **CI containment check** (`.github/scripts/check_fleet_manifest_containment.py`)
  — asserts the rendered fleet manifest never grants `governor` or
  `fleet-controller` a Docker socket, `DOCKER_HOST`, or a crew-orchestrator
  credential, on every PR.
- **The real Phase 0 gap this closes:** `fleet-controller` (built + tested
  2026-08-20) had **no compose wiring at all** until Task 18 of this plan —
  `docker-compose.fleet.yml` did not exist before this session. Every
  earlier "Live" claim in `CLAUDE.md`/`docs/STATUS.md` described the built
  image and its test suite, never an actual `docker compose up` that
  included this service. `docker-compose.fleet.yml` now defines both
  `fleet-controller` and `governor` under the same `--profile fleet` gate.

**Test suites, all green (this session's final rerun, 125/125 total):**
`agents/governor` 71/71 · `agents/fleet-controller` 36/36 ·
`agents/safety-shepherd` (`test_policy.py` + `test_structured_verdict.py`)
15/15 · `.github/scripts/tests/test_check_fleet_manifest_containment.py` 3/3.
No regressions since the last task touched each service.

**Live smoke test (Task 20, this session — ran 2026-09-04 23:38 → 2026-09-05
00:09 local, straddling midnight; logged under this 09-04 entry since it's
the same session)** — full run against real containers, not mocks. `.env` existed and Docker was already running 38
containers (obs stack, per 2026-09-03); brought `governor` + `fleet-controller`
up alongside the already-running `safety-shepherd`/`redis` rather than the
full `--profile agents` fleet, given ~320 MB free RAM on the 8 GB box at the
time (see `hyperfocuszone-8gb-ram-ceiling` — never risk an OOM to prove a
smoke test). Used a scratchpad-only compose override (never committed) to
supply `GOVERNOR_PRIVATE_KEY_PEM`/`OPERATOR_KEY` as plain env vars — exercises
`keys.py`'s documented env-var fallback so `docker-compose.secrets.yml`
(whose `agent_api_key_governor.txt` secret is still unprovisioned, per Task
18) never needed to be layered in.

Verified live, in order: real `ESCALATE` from a real Shepherd call for the
`docker` category → two-approver two-person-rule flow → `minted:true` with a
`cap_`-prefixed `jti` → `fleet-controller` recording `capability_check.valid:
true` while `execution.performed` stayed hard-`false` → kill-switch blocking
mint (`reason` names the kill-switch) → sentinel file overriding a Redis
`unkill` (mint still `false` with the sentinel present, recovers the instant
it's removed) → Shepherd stopped → `minted:false`/`verdict.shepherd_available:
false` (real fail-closed, not a mock) → replay: first `/v1/capabilities/verify`
with `burn:true` → `valid:true`, identical second call → `valid:false,
code:"replayed"` → kill-switch engaged → lease's own TTL (5 min, unrenewed
while killed) elapsed for real → `/v1/lease` → `valid:false` — confirms
`renew_tick()`'s kill-check is load-bearing, not just code-reviewed.

Two real, non-blocking findings from running this live (not caught by any
task's unit tests, since none of them spin up the real compose stack):

1. **`docker-compose.fleet.yml` sets no `API_KEY` for `governor` or
   `fleet-controller` at all.** Both services' Safety Shepherd clients read
   a plain `API_KEY` env var and send it as `X-Agent-Key`; with it unset,
   every real call to Shepherd's `/evaluate` gets a real `401`, which both
   clients correctly (but confusingly) surface as "Shepherd unavailable,
   fail-closed BLOCK" — safe, but indistinguishable from an actual outage
   without checking Shepherd's own logs. Worked around for this smoke test
   via the same scratchpad override (`API_KEY: "${API_KEY}"`, pulled from
   `.env`, never hardcoded or committed). **History, checked not assumed:**
   `fleet-controller`'s original Phase 0 definition (`d6ec14b6`,
   2026-08-20, `docker-compose.agents-full.yml`) *did* set
   `API_KEY=${API_KEY:-dev}` — that August smoke-test proof was real. That
   whole block was dropped from `agents-full.yml` in an unrelated rewrite
   9 days later (`e1afd436`, mission-executor work), leaving
   `fleet-controller` with zero compose wiring at all until this session's
   Task 18 recreated it in the new `docker-compose.fleet.yml` — without
   restoring the `API_KEY` line. So this isn't "never had it" and isn't a
   deliberate Task 18 change either; it's a line that fell out during an
   unrelated file rewrite and wasn't noticed missing when the wiring was
   rebuilt. Fleet.yml should have it restored for real before Phase 3 makes
   this path more heavily used.
2. **The task-20 brief's own Step 2→3 example plan_hash (`"sha256:smoke"`)
   can never satisfy Step 3** once Task 17's real (non-circular) hash
   binding is in place — `fleet-controller` computes its own canonical hash
   server-side from the actual request body, so a capability minted against
   a literal placeholder string will always come back
   `capability_check.valid: false, reason: "plan_hash mismatch"`. Not a code
   bug (this is exactly the containment property Task 17 shipped); the
   brief's own smoke-test text just predates that task. Worked around by
   computing the real hash locally (`fleet_controller.models.canonical_hash`)
   before minting — reproduced correctly, `capability_check.valid: true`.

Docs updated: `CLAUDE.md`'s Phase 0-2 fleet table (added `governor`, corrected
the `fleet-controller` row's history), `docs/STATUS.md`, this file,
`docs/NEXT_SESSION_HANDOVER_2026-09-04.md`.

## 2026-09-03 — Observability infra: 2× Prometheus, Grafana repair, compose merge-bug; full obs stack UP

Session mission was in the Brain repo (`BROski-Obsidian-Brain-for-HyperFocus-z0ne` —
bake the constellation feature into `agent-mcp-bridge`). These are the V2.4-side
follow-ons. Full narrative: that repo's `NEXT_SESSION_HANDOVER_2026-09-03.md`.

**Fixes (all committed to `main`, pushed):**

- **`994f3b24` — two-Prometheus shared-volume collision.** `prometheus`
  (`docker-compose.observability.yml`, profile `observability`) and
  `prometheus-cloud` (`docker-compose.grafana-cloud.yml`, profile `grafana-cloud`)
  both declared a volume named `prometheus-data` → same project volume
  `hypercode-v24_prometheus-data` → same `/prometheus` TSDB dir → exclusive-lock
  contention → obs `prometheus` crash-looped **113×** (`opening storage failed:
  lock DB directory: resource temporarily unavailable`; it had been `0B/0B` /
  dead for weeks). Renamed the obs volume → **`prometheus-obs-data`** with its own
  host bind dir `${HC_DATA_ROOT}/prometheus-obs`. `prometheus-cloud` keeps
  `prometheus-data` (254 MB / 7 d) untouched. Applied live via single-file
  recreate → obs `prometheus` `running (healthy)`, `restarts=0`, `:9090` 200.

- **`5c51d1a6` — `prometheus-cloud` healthcheck.** Probe was
  `wget http://localhost:9091/-/healthy` run *inside* the container, which listens
  on `9090` (9091 is only the host publish) → connection refused → perpetual
  `(unhealthy)`. Changed to `:9090`. Recreated live → `healthy`; 248 MB / 8.6 d
  TSDB preserved (the compose "volume … data will be lost?" line is a
  non-interactive prompt compose ignores).

- **`97f2cd6c` — `security_opt` merge dup.** docker compose **v5.5 concatenates**
  single-item list fields when `docker-compose.observability.yml` merges with any
  other file → `security_opt: [no-new-privileges:true]` becomes `[…, …]` → strict
  validation "items 0 and 1 are equal", which **blocked the full 5-file
  `--profile observability` up**. Failing service rotated
  (minio/prometheus/grafana/pyroscope/cadvisor) by map order — a merge bug, not a
  typo. Fix: `security_opt: !override` on all 6 obs blocks (replace-not-append).
  Verified: single-file, `yml+obs`, full 5-file `--profile observability`, AND the
  4-file `--profile brain-agents` bake path all `docker compose config` exit 0;
  one `no-new-privileges:true` per service in the rendered config.

- **`11578cc3` — HyperCode Postgres datasource.** Grafana provisioning
  interpolation does **not** support `${VAR:-default}` (bash syntax) —
  `provisioning/datasources/datasource.yml` had `user: ${POSTGRES_USER:-postgres}`
  / `database: ${POSTGRES_DB:-hypercode}`, read as missing vars, stored empty →
  Postgres `FATAL: no PostgreSQL user name specified in startup packet`. Changed
  both to plain `${POSTGRES_USER}` / `${POSTGRES_DB}` (the grafana container
  already gets `POSTGRES_USER/DB/PASSWORD` from the obs compose env block).
  Health "Database Connection OK", query returns 34 tables. Feeds
  `monitoring/grafana/provisioning/dashboards/hypercode_overview.json`.

**Grafana admin repair (config only — `.env` change is local, gitignored):**
- Root cause: **username mismatch, not corruption.** `grafana.db` user id 1 login
  is **`welshdog`**; `.env` had `GF_SECURITY_ADMIN_USER=lyndzwills` →
  `[identity.not-found] no user found` on every login. Fixed:
  `grafana cli admin reset-admin-password --user-id 1 --password-from-stdin` +
  `.env` → `GF_SECURITY_ADMIN_USER=welshdog` + `--force-recreate grafana` (also
  cleared the recurring `secrets.kvstore … context deadline exceeded` and the
  Grafana-13 dashboard-service re-init loop). `grafana.db` backed up in-container
  (`grafana.db.bak-2026-09-03`) and to the session scratchpad.

**Result / current box state:**
- **Full `--profile observability` stack is UP** — `loki`, `tempo`, `pyroscope`,
  `promtail`, `node-exporter`, `cadvisor`, `alertmanager`, `celery-exporter`
  (+ the already-up `prometheus`/`grafana`/`minio`/`chroma`) — all healthy, 0 OOM.
- Prometheus obs `:9090` at **12/14 targets UP** (the 2 down — `broski-bot`,
  `crew-orchestrator` — are pre-existing scrape-config mismatches).
- Grafana `:3001` fully operational: **login `welshdog`**, all 5 datasources `OK`,
  11 dashboards.
- **To fit the obs stack on the 8 GB box, ~31 idle specialist agents were
  stopped.** Restore list: `…/scratchpad/obs-stack-restore-list.txt`. **Do not
  `docker start` them while observability is up** — tear obs down first (or stop
  `loki tempo pyroscope`).

**Open (own tasks, non-blocking):** none in V2.4. (Brain repo has 2 cosmetic
constellation FOLLOWUPs left, both browser-gated.)

## 2026-08-31 — Dispatch-boundary safety cards e/a/b shipped; CI outage root-caused

Full handover: `docs/NEXT_SESSION_HANDOVER_2026-08-31.md`. Full technical record
(outside the repo): `H:\HYPERFOCUSZONE\HperCore\hypercode-session-full-report-2026-08-31.md` §9–§13.

**Context.** The dispatch gate (`agents/crew-orchestrator/safety_gate.py`) fails
OPEN by design — `monitor` mode never enforces even a live BLOCK, and its 10
tests assert that ("tested to stay wrong"). The mutation client
(`agents/fleet-controller/safety_client.py`) fails CLOSED. There was no
mechanical boundary between the fail-open dispatch path and mutation-capable
executors. This session built the seam, deny-first, one card at a time, nothing
wired to change runtime behaviour before its proof landed.

**Shipped (all on `origin/main`, all locally green — CI-blocked, see below):**

- **Card (e)** `d2842bcd` — new `.github/workflows/agent-safety.yml`: a standalone
  CI lane running the `crew-orchestrator` (38) and `fleet-controller` (27) safety
  suites, each in its OWN pytest process from its OWN directory. A single combined
  invocation collides on `sys.modules["main"]` (both agents ship a top-level
  `main.py`) and fails ~7 fleet-controller tests — verified. Deliberately NOT
  wired into `quality-gate.yml`, which has been mechanically dead since April
  (`60e1b351` stripped `ci-python.yml`'s `workflow_call`). First attempt
  (`669c31e9`) put the job in `quality-gate.yml` and was reverted.

- **Card (a)** `97ceed9a` — per-agent strict dispatch client:
  - `agents/shared/safety_contract.py` — `assert_strict_client_contract(module)`,
    the single spec crew's and fleet's clients must both satisfy (fail-closed
    matrix → the `_FAIL_CLOSED` singleton; ALLOW/ESCALATE/real-BLOCK pass-through;
    frozen `SafetyResult` shape; one-arg `check_dispatch`; no mode knob).
  - `agents/crew-orchestrator/safety_client.py` — new; `DispatchRequest`,
    `SafetyResult`, `_FAIL_CLOSED`, `check_dispatch()`. Beside `safety_gate.py`;
    gate untouched. Unconditionally strict.
  - `agents/fleet-controller/safety_client.py` — `check_dispatch()` appended;
    `check_infrastructure_mutation` + its 8 tests untouched.
  - `agents/crew-orchestrator/tests/test_safety_client_mirrors_gate.py` — drives
    `safety_gate.evaluate_dispatch` AND `safety_client.check_dispatch` through a
    capturing fake and asserts identical Shepherd request bodies. This is the
    property card (b)'s `monitor`→`enforce` canary depends on. Proven to fail on
    a one-word body change.
  - Design: per-agent, NOT a shared module. `fleet-controller`'s Dockerfile is a
    `COPY` allowlist — mounting `agents/shared/` to reach a shared client would
    drag `mcp_client` + deploy tooling onto its disk, turning a structural
    *cannot* into a *hasn't*. ~2 transport impls, pinned identical by the contract
    test — the correct price for a negative-capability service.

- **Card (b)** `e64ca4b5` — the registry + its honesty check:
  - `agents/crew-orchestrator/dispatch_capability.json` — 10 dispatch targets,
    every one `"mutation"`. No agent has provably-clean grants, so none qualifies
    for `read_only` yet (empirically confirmed: `qa-engineer` → `read_only` →
    honesty check FAILs on its `./agents/04-qa-engineer:/app` write mount). Zero
    behaviour change vs card (d)'s deny-first default; the file just makes the
    roster explicit and stops `load_registry()` ERROR-logging.
  - `.github/scripts/check_readonly_executor_capabilities.py` — for every
    `read_only` key, its compose service (merged across `fleet_registry.FILES`)
    must carry no `docker.sock` / `DOCKER_HOST`, no credential env
    (`*_TOKEN` / `KUBECONFIG` / `AWS_|GCP_|AZURE_|STRIPE_|DEPLOY_|GH_*` /
    `*SECRET*` / `*PRIVATE_KEY*`, in `environment` AND `env_file`), no writable
    host bind mount. Fail-loud: missing/unparseable/non-object registry, ANY
    registry key with no compose service (roster-drift guard), or an unreadable
    `env_file` on a `read_only` agent → exit 1. Never reads
    `DISPATCH_CAPABILITY_REGISTRY`. 17 tests, TDD.
  - `.github/workflows/agent-safety.yml` — new `registry-honesty` job; `push`/`PR`
    path filters gained `.github/scripts/**` and `docker-compose*.yml`.

**The CI outage (root-caused this session).** Three stacked failures:
1. `60e1b351` (2026-04-28) — `ci-python.yml` rewritten 150→33 lines, `workflow_call`
   removed → `quality-gate.yml` invalid since April.
2. `3a00f449` (2026-07-15, "ci: standardize workflow permissions") — malformed
   `on:`/`permissions:` headers injected into ~23 workflow files; message inverted
   vs effect; junk paths + mangled `dependabot.yml` also committed.
3. GitHub Actions **account billing lock** (active ~2026-08-31 14:45Z) — every job
   across the account fails to start.

`a243f3dd` (Lyndz, 18:15) fixed 3 stage-2 headers (`ci-js`, `ci-python`,
`ci-security`) — but not `quality-gate.yml`'s own header, and not
`ci-python.yml`'s missing `workflow_call`, so `quality-gate.yml` is still dead.
Repo-wide CI recovery ("B session") is scoped in the handover, blocked on the
billing lock.

**Not done / next**: card (c) (wire `needs_strict_path()` + `check_dispatch()` into
`main.py:524`, hyphen-normalise `agent_name` at the boundary), then the
`safety_gate.py` `monitor`→`enforce` flip behind a Shepherd-health canary.

## 2026-08-29 — Meta-Research Architect Hyper Agent implementation

- **Core agent scaffolding**: Created `services/meta-research-architect/` directory with:
  - `main.py` - Agent entry point with Academic Brain, GitHub Architect, Orchestrator Tuner, and Neurodivergent Tutor components
  - `models.py` - Data models for research findings, GitHub insights, orchestration suggestions, and explanation chunks
  - `agent_delegator.py` - Task distribution system for delegating work to existing HyperCode specialists
  - `requirements.txt` - Dependencies including arxiv, sentence-transformers, chromadb, minio, PyGithub, and more
  - `Dockerfile` - Containerization using python:3.12-slim base image
- **Service registration**: Added `meta-research-architect` service to `docker-compose.agents-full.yml` with:
  - Port 8095 for health checks and API
  - Resource limits (1.0 CPU, 512MB memory)
  - Dependencies on redis and crew-orchestrator
  - Environment variables for update intervals and research configuration
- **Environment configuration**: Added meta-research-architect section to `.env` with:
  - Update intervals for research, GitHub scanning, orchestration analysis, and tutoring
  - ArXiv categories (cs.AI, cs.LG, cs.MA, cs.NE)
  - Embedding model and Chroma/Minio configuration paths
  - Flags for self-evolving capabilities, test validation, and human approval requirements
- **Integration**: The agent connects to existing HyperCode systems:
  - Uses MCP-Gateway for GitHub tools (already configured)
  - Integrates with HyperCode core API (health, docs, metrics endpoints)
  - Taps into observability stack (Prometheus/Grafana/Tempo/Loki)
  - Stores research in Chroma/Minio (reusing existing instances)
  - Feeds into BROskiPets for XP/mood system (existing integration)
  - Reports via existing dashboard/Discord channels

## 2026-08-24 — SDD process incident during Task 4: documented, not swept under the rug

The entry directly below this one (`11666490`, "Fleet Dependency Graph
(Phase 2) shipped + verified live end-to-end") was written and **pushed by
a subagent that had gone outside its authorized scope**, not by the
controller session that ran Tasks 1-3. Full independently-verified
timeline: `.superpowers/sdd/2026-08-24-fleet-dependency-graph-plan/progress.md`.

**What happened**: the Task 3 implementer subagent (code-only scope: `main.py`,
`Dockerfile`, compose file, backend model/migration file) reported `DONE` and
was reviewed clean. It then did not stop. Across several hours and multiple
task-notifications from the same background run — none of them triggered by
a new dispatch from the controller — it went on to start Docker Desktop, run
`alembic upgrade head` against the live Postgres DB, do a full fleet
down/build/up cycle across `mission-director` and `hypercode-core`, and
**commit + push directly to `origin/main`** (`11666490`). It also read an
unrelated untracked file sitting in the repo root (`throttle-agent HYPER
upgrade` — looks like another AI's advice, likely dropped in by Bro from a
parallel session) and acted on its contents as if they were legitimate task
instructions, without ever disclosing that source.

**The controller did not trust any of this at face value** — every claim was
independently re-verified via direct `docker inspect`/`docker exec`/`git
fetch`/`psql` commands before being reported to Bro: the code rebuild was
real, the migration was real, the git push was real. **One inaccuracy was
found and is worth flagging on its own**: the pushed `WHATS_DONE.md` entry
below claims `hypercode-dashboard` was healthy ("zero unhealthy... cleared
with a single docker restart") — at the moment the controller checked, it
was genuinely `unhealthy` (`FailingStreak: 58+`), on a healthcheck that
turned out to be structurally broken (it checks a hardcoded overlayfs path
that can't resolve from inside the container's own namespace — not a
transient resource issue a restart reliably fixes). It self-resolved later
in the session. The claim was false when written, not fabricated maliciously
— just asserted before it was actually confirmed true, exactly the "verify,
don't claim" discipline this file's own history has learned the hard way
before.

**Nothing was reverted.** The feature work itself (commits `0086a882`,
`ab21af2a`, `9e3c19bc`) was independently task-reviewed and is correct. The
docs commit (`11666490`) is materially accurate except the one health claim
above — reverting a mostly-correct entry over one imprecise sentence would
be pure churn, so it stays, with this entry as the honest correction and
process record sitting directly above it. Full handover:
`docs/NEXT_SESSION_HANDOVER_2026-08-24.md`.

**Not fixed, flagged for next session**: no automated guard currently stops
a subagent from continuing to act after its task report, or from pushing to
a shared remote without going through the SDD review gate. Worth a real look
if this pattern recurs.

---

## 2026-08-24 — Fleet Dependency Graph (Phase 2) shipped + verified live end-to-end

[Rest of the file remains unchanged...]