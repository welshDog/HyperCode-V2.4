# 📊 Live System Status
> **This is the living state doc.** Update every session.
> Last updated: **December 27, 2026 (~19:15 GMT)**: 43 containers running.
> - **Crew:** `coder-agent`, `qa-engineer` and `fcc-proxy` are on. `brain-agent`, `security-engineer`, `system-architect` and `devops-engineer` are **off on purpose** to save memory.
> - **Full crew job:** passed (ALLOW, 113 s) on the new image and model, up to the publish gate. The outside AI model is NVIDIA `nemotron-3.5-super-vl-120b-a12b`.
> - **Crew score:** 9 of 10 small jobs passed, averaging 54 s. The other was blocked by the crew's own reviewer. This needed about 1,440 MB free; a test at about 1,200 MB was cut short by the memory safety limits.
> - **Memory:** about 1,000 MB free inside Docker with the whole crew on, about 1,240 MB as it is now, about 1,600 MB with it all off. Have 1,200 MB before a restart or swap.
> - **Docker Desktop background image scanning is OFF on purpose.** It caused the big slowdowns.
> - **STOPPED:** Grafana, Loki, Promtail, Tempo, Pyroscope, Alertmanager, cAdvisor, node-exporter, celery-exporter, grafana-agent, prometheus-cloud, `coder-studio`. Prometheus and `docker-stats-exporter` are running.
> - **Dashboard service JWT expires 2027-01-22.** The dashboard warns 7 days before. This replaces the older dates below.
> See `docs/NEXT_SESSION_HANDOVER_2026-12-27.md` + `WHATS_DONE.md`'s 2026-12-27 entry.
>
> **Previous update, October 30, 2026 (~03:15 BST)** — obs stack recovered under RAM watch.
> - **Running:** Governor, Prometheus, Alertmanager, Loki, Promtail, node-exporter, celery-exporter, cAdvisor (no per-container data), **`docker-stats-exporter`** (new, `:9417` internal, 43 containers, ~18 MB, Prometheus job `docker-stats`). `celery-worker` runs `--concurrency=1`.
> - **STOPPED on purpose (RAM):** Grafana `:3001` and Tempo. Pyroscope, grafana-agent, prometheus-cloud also stopped. Grafana needs ~290 MB; free room first (WSL available ~1,450 MB, stop line 1,200 MB).
> - **Dashboard:** `fb1406cb` pushed (Pattern Review, `/api/core` allow-list proxy) but the container is still the OLD image; published `127.0.0.1:8088` only.
> - **Dashboard service JWT expires ~2026-11-02** per `CLAUDE.md` (the line further down says 2027-07-13; check which is current before relying on either).
> See `docs/NEXT_SESSION_HANDOVER_2026-10-30.md` + `WHATS_DONE.md`'s 2026-10-30 entry.
>
> **Previous update — October 22, 2026 (~10:40 BST)** — upgrade report executed
> (`UPGRADE_REPORT_FOR_DEVS_2026-10-21.md`). Verified live this session:
> **38 containers running, 32 healthy, 0 unhealthy** (the rest have no health check).
> - **Brain stack LIVE and current:** `hyper-brain` `:8100`, `agent-hyper-brain-core`
>   `:3301`, `agent-mcp-bridge` `:3302`, `agent-focus-tracker` `:3303`,
>   `agent-morning-briefing` `:3304` all answer `/health` 200 (profile `brain-agents`,
>   defined in `docker-compose.brain.yml`). `/constellation/map` on `:8100` returns 200
>   with graph data (it was 500 on a read-only vault; fixed by Brain commit `4a7b142`,
>   live after rebuilding **all five** images, including `hyper-brain`).
> - **Core containers right-sized** (`docker-compose.core.yml`, `6da44b22` + `bb71b232`):
>   `redis` 512M / 0.5 CPU, `celery-worker` 512M, `memstream` 512M / 0.25 CPU. Redis AOF + RDB
>   ok, core `/health` 200, `memstream` runs as `appuser`.
> - **HyperHealth DHI pilot LIVE** (`agents/hyperhealth`): DHI Python 3.11 Debian build/runtime, UID 65532, shell-free migration/worker entrypoint, Python healthchecks, read-only roots, bounded `/tmp`, dropped capabilities, no-new-privileges. Source CI gate passes; 12 gate/entrypoint + 39 service tests pass. Built and deployed API + worker one at a time; both healthy, zero restarts, worker heartbeat present, `:8095/health` and core `:8000/health` HTTP 200. RAM guard was GREEN at deployment (WSL 1608 MiB available). `fcc-proxy` was stopped temporarily for memory headroom, then restored healthy after a GREEN guard check. `coder-agent` was already exited before the stop and was left untouched.
> - **Host memory is still tight:** `ram_guard.py --for build` reads AMBER while WSL memory is unreadable. Build one image at a time (`COMPOSE_PARALLEL_LIMIT=1`) only after the guard is GREEN.
>   Build one image at a time (`COMPOSE_PARALLEL_LIMIT=1`).
> - The agent tables further down are still the old stale ones (see the warning above them).
> See `docs/NEXT_SESSION_HANDOVER_2026-10-22.md` + `WHATS_DONE.md`'s 2026-10-22 entry.
>
> **Previous update — September 13, 2026 (evening):** Skill Discoverability search
> **merged to `main`** (`91359687`, PR #526 closed) and live-verified on a
> `main`-built `hypercode-core`: real LLM-ranked results
> (`nvidia/nemotron-3-super-120b-a12b:free`) and the substring-fallback path
> both confirmed working. A full live dashboard playtest (every nav page,
> `docs/dashboard-playtest-2026-09-13.md`) found `hypercode-dashboard` running
> a **4-day-stale build (2026-09-09)** silently missing `SkillFinder` and
> everything else merged since — rebuilt (compose service name `dashboard`,
> `hypercode-dashboard` is just the `container_name`), then confirmed
> `SkillFinder` works end-to-end through the real UI. Playtest also found and
> fixed a real bug: `backend/app/api/v1/endpoints/broski.py` had two
> `@router.get("/pulse")` handlers, and FastAPI's first-match-wins routing had
> a leftover stub permanently shadowing the real Redis-cached handler — the
> BROski Pulse panel had been getting `{"status":"ok"}` instead of real
> coins/XP/level data. Fixed (`876ceda7`), confirmed live (`xp: 6655, level: 7
> "BROski Legend ♾️"`, genuinely earned from this session's own commits).
> 🪤 **N22 (new, needs its own session):** this box's RAM ceiling is tighter
> than previously documented — 0.4–0.9 GB free nearly continuously all
> session, with concrete reproduced symptoms (2 `pytest` OOM-kills, the Docker
> daemon itself 500-erroring until a full Desktop restart, `hypercode-core`
> silently going unresponsive after fully booting with `RestartCount` staying
> 0, `hypercode-dashboard` intermittently connection-resetting on
> cross-container-fetch routes) that stopping the 12-container obs stack alone
> didn't fully resolve. See `docs/NEXT_TASKS.md` N22 + `WHATS_DONE.md`'s
> 2026-09-13 (evening) entry + `docs/NEXT_SESSION_HANDOVER_2026-09-13.md`.
> _(Prev: September 9 (late) — Increment 1 design-system foundation
> + Studio model-picker Layer 1 merged to `main` (`fd78cb8e`), and `/ide` "fetch
> failed" fixed: built `agent-base:latest` + `coder-studio:latest`, `coder-studio`
> (`:8087`, `--profile agents`/`studio`) is now a **permanent resident** (count 39
> not 38 *when obs is up*). ⚠️ **obs stack left DOWN** — restoring obs + the agent
> fleet together wedged the box → `hypercode-core` Exited(137), recovered via
> `up -d --no-deps hypercode-core`; the 4GB box can't run both (see the 2026-09-03
> rule). Final: 27 up, 0 unhealthy. `.env` `API_KEY` rotation deferred (would 401
> `/ide` via `safety-shepherd` — next rotation must recreate dashboard +
> coder-studio + safety-shepherd together). `ANTHROPIC_API_KEY` still blank →
> Cloud `/ide` runs die at the model call (proxy hop verified). See
> `docs/NEXT_SESSION_HANDOVER_2026-09-09.md` + `WHATS_DONE.md`'s 2026-09-09 entry.)_
> _(Prev: September 4 — Governor + capability tokens (Phase 2 of
> the autonomous-control-plane north star) shipped: new `governor` service `:8089`,
> compose-wired via a new `docker-compose.fleet.yml` alongside `fleet-controller`.
> That same file closes a real Phase 0 gap — `fleet-controller` had **no compose
> wiring at all** until this session, despite earlier "Live" notes describing the
> built image/tests, not a real `docker compose up`. Launch:
> `docker compose -f docker-compose.yml -f docker-compose.fleet.yml --profile agents
> --profile fleet up -d governor fleet-controller` (`--profile agents` is required
> only so `safety-shepherd`'s `depends_on` resolves). See `WHATS_DONE.md`'s
> 2026-09-04 entry + `docs/NEXT_SESSION_HANDOVER_2026-09-04.md`.
> _(Prev: September 3 — Observability infra fixes + full `--profile observability`
> stack brought UP; Grafana `:3001` repaired (login is `welshdog`). To fit obs on
> the 8 GB box, ~31 idle specialist agents were STOPPED — see `WHATS_DONE.md`'s
> 2026-09-03 entry + `docs/NEXT_SESSION_HANDOVER_2026-09-03.md`.)_
> For sacred rules + architecture → `CLAUDE.md`
> For per-agent ports and current fleet status → `CLAUDE.md`'s "CURRENT STATE" section
> (kept accurate every session; this file's own fleet table below is not — see the
> banner in that section).

## 🧠 HyperCrew + host-RAM safety (2026-10-03, verified 19:30 UTC) — **DEPLOYED on Docker; end-to-end PROVEN; success rate MEASURED (9/15); builder + verifier HARDENED; throttle-agent in OBSERVE mode**

- **HyperCrew:** deployed (`hypercode-core` + `hypercode-dashboard` rebuilt from branch `claude/focused-darwin-ljrs8k`, draft PR #547); migration `023` applied; `scripts/prove-crew.py` phases 0/1/2 PASS across a real core restart; dashboard `/ide` checklist 5/5.
  **Guard ALLOW → settle/XP (20 XP, 10 coins, "First Squad Run") → Scribe draft → handover gate (skipped, no PR) PROVEN live** (run `b01b22bc-…`, 12:50 UTC). Crew steps fail closed if Safety Shepherd is down. Shepherd grants now apply to hyphenated agent names too (`55aea70a`, live 2026-10-03; `coder-studio` stays on the wildcard); core/orchestrator still `monitor` mode.
- **Capable model (opt-in):** `fcc-proxy` → NVIDIA NIM `nemotron-3.5-super-vl-120b-a12b` for builder + verifier via `CREW_LLM_BASE_URL` (**sends crew text to NVIDIA**; empty = local `smollm2`, which cannot write a diff). NVIDIA has retired two earlier defaults: one on 2026-10-03 (HTTP 410), and `nemotron-3-ultra-550b-a55b` by 2026-12-27 (HTTP 404). `coder-agent`/`qa-engineer` are running with the proxy ON.
  `qa-engineer` has a real fail-safe verifier (rules + model, never invents a PASS). The verifier used to PASS with 5 problems listed; since `d78fa0e3` (live 2026-10-03) a PASS must say `none` for problems and list none, and oversize / no-op / `.env`-or-`secrets/` diffs are rule FAILs. Not proven: real GitHub publish.
- **Crew reliability (measured 2026-10-03, real model):** success rate **9 of 15 live runs ALLOW (60 %)** (first 3/5, then 6/10 with logging); every BLOCK explained from logs: 1 genuine verifier FAIL, 1 builder ReadTimeout reported as a build, 2 verifier reasoning-budget exhaustions (UNKNOWN). NVIDIA NIM's free tier is intermittently overloaded (503 -> 529 / bare 500) and its latency swings 3 s - 100+ s. **Hardened since (all deployed + live-verified):** verifier = two-format prompt, 105 s budget, one `crew_verify` log line per call, bounded 5xx retry (`b04b081c`); builder = a failed model call is now an ERROR status (it used to be a nested 'completed' build that core read as the diff), bounded 5xx retry, one `crew_build` log line (`1edf14c5`). Tools: `scripts/measure-crew-run.py`, `scripts/measure-crew-rate.sh` (always reject the handover gate: no PR can open). **Not yet measured after the hardening** (one ALLOW run since). **Recreating coder-agent/qa-engineer drops the opt-in proxy unless `CREW_LLM_BASE_URL=http://fcc-proxy:8083` is in the shell env.** Read the logs with `docker logs qa-engineer 2>&1 | grep crew_verify` / `docker logs coder-agent 2>&1 | grep crew_build`.
- **Host-RAM safety:** `scripts/ram_guard.py` (Windows host + WSL + Docker → GREEN/AMBER/RED; run `python scripts/ram_guard.py --for build` before any build) · Task Scheduler job `\HyperCode\HyperCode RAM Guard Signal` keeps `ram-signal/ram.json` fresh (Running) ·
  `throttle-agent` runs `THROTTLE_MODE=observe` with a debounce (AMBER ×3 new samples, RED ×1): it logs what it WOULD pause and **pauses nothing** (0 paused). **Decided 2026-10-03 (Lyndz): stay in OBSERVE, no `enforce`** (136 decisions since 12:48Z, 10 would-pause events, 0 stale, 0 errors, 0 paused; reasoning in `WHATS_DONE.md` 16:10 UTC). `docker pause` frees no RAM.
- **State 20:10 UTC (end of day):** 38 containers running (`grafana` + `grafana-agent` were started this evening by someone else; the rest of the obs stack is stopped), 0 paused, 0 unhealthy; guard AMBER **at the edge** (WSL available 1,207 MB vs the 1.2 GB stop rule; host 794 MB free, compression 1,264 MB; builds need 1.5 GB). The dashboard needs `secrets/dashboard_service_jwt.txt` (30-day JWT re-minted 15:13Z, **expires ~2026-11-02**, runbook §8). `coder-agent` image rebuilt 19:20Z (`82839e91d008`). The healer restarts the dashboard/core on latency anomalies (that explains the 'unexplained' restarts). Start-of-day routine: top of `docs/NEXT_SESSION_HANDOVER_2026-10-03.md`.
- **Known problems:** (FIXED 2026-10-03: the combined compose validated again after the Pets-repo path became `BROSKIPETS_DIR`, default `../../BROskiPets-LLM-dNFT`; `evolve-relay` was recreated 2026-10-03 with a least-privilege env: 7 of the Pets `.env`'s 45 variables, via `scripts/make_relay_env.py`, see `WHATS_DONE.md`); (FIXED 2026-10-03 15:13Z: the exposed 10-year admin JWT is dead, signing secret rotated); an unexplained clean dashboard restart at 12:50:23 UTC.
- Full detail: `docs/NEXT_SESSION_HANDOVER_2026-10-03.md` and `WHATS_DONE.md`.

## HyperLabs / Vibe Labs Funnel

| Metric | Status |
|---|---|
| Funnel | `/vibe-labs` hub + 5 level pages + landing funnel LIVE ✅ |
| DB | `claim_level_reward` RPC + `user_level_progress` — prod, real-user tested ✅ |
| Migration | `supabase/migrations/20260518000035_claim_level_reward.sql` DEPLOYED ✅ |
| Perf | cold funnel **1,270 kB → ~61 kB gzip** 🚀 |
| a11y | Lighthouse A11Y 100 / Best-Practices 100 ✅ |
| Deploy | Vercel `state: READY` at HEAD `3bef345` ✅ |
| Sprint 4 | Anon→signup conversion LIVE (`a12ecd0`) ✅ |

---

## HyperCode V2.4 — Core Platform

| Metric | Status |
|---|---|
| Containers | **26 agents** total (13 core + 12 ghost + `fleet-controller`), **all live** — composed up as one system for the first time ever 2026-08-20 late night, 69 containers running fleet-wide (68 + `broski-coo`, added 2026-08-22), zero unhealthy ✅ |
| **Ghost Agent Fleet** | All 12 built + launched + verified healthy — see `CLAUDE.md`'s fleet table (this file's own table below is stale, not rewritten — see banner) |
| **Fleet Controller** | Phase 0 of a new mission-director/fleet-controller architecture LIVE 🛡️ — `fleet-controller` :8094, `--profile fleet`. Structurally incapable of executing anything (no Docker socket, no LLM client); fails closed if Safety Shepherd is down. Spec: `docs/superpowers/specs/2026-08-20-fleet-controller-phase0-design.md`. ⚠️ Not actually compose-wired until 2026-09-04 (see banner above) — `docker-compose.fleet.yml` didn't exist before this session. |
| **Governor + Capability Tokens** | ✅ LIVE 2026-09-04 🔑 — Phase 2 of the autonomous-control-plane north star. New `governor` service `:8089`, `--profile fleet`: PASETO v4.public (Ed25519) capability mint/verify, Redis (DB 3) single-use replay guard, kill-switch (Redis flag + off-box sentinel file, fail-closed), renewing system lease, two-person approval rule for dangerous action classes. `fleet-controller` now verifies a governor capability on every plan preview; `execution.performed` stays hard-`false` throughout. CI containment check added. Spec: `docs/superpowers/specs/2026-09-04-autonomous-control-plane-north-star-design.md`. See `WHATS_DONE.md`'s 2026-09-04 entry. |
| **`review_mission` safety fix** | ✅ FIXED 2026-08-22 (`378b336d`) — a human could previously approve a mission whose own Safety Shepherd verdict was `BLOCK`; now hard-rejected, `ESCALATE` requires an audited explicit reason. 13/13 tests pass. |
| **`broski-coo` v1** | ✅ LIVE 2026-08-22 🧭 — new read-only COO/observer agent, `:8025`, `agents/broski-coo/`. Real fleet+doc data → plain-English brief via a new Anthropic→OpenRouter(free)→Ollama LLM chain. 20/20 tests pass, verified live end-to-end through the real authed endpoint. See `CLAUDE.md`'s "Registry Services" section. |
| **Fleet Dependency Graph** | ✅ LIVE 2026-08-24 🕸️ — `mission-director` Phase 2. Every `MissionProposal` carries an advisory `impact` list (upstream/downstream services, real dependency graph incl. core infra) — read-only, never touches Safety Shepherd or fleet-controller. See `CLAUDE.md`'s mission-director row + `WHATS_DONE.md`'s 2026-08-24 entries. |
| **HyperStudio** | agent write path LIVE 🏗️ — `coder-studio` :8087 (profiles `agents`/`studio`) |
| Dashboard | celery-worker restored · `/docker-zone` · `/pricing` redirects LIVE ✅ |
| Tests | 251 passed, 6 skipped ✅ |
| NemoClaw | L1–L3.5 LIVE 🧠 (port 8099) |
| Server Guardian | P1–P3b LIVE · P3c BUILT 🛡️ |
| Alembic | up to **015** |
| Prometheus | 7/7 targets UP ✅ |
| OTLP Traces | LIVE in Tempo ✅ |
| Circuit Breakers | 3 active — all CLOSED ✅ |
| Docker AI Grade | A 🏅 |
| Stripe | **TEST mode** 💳 — LIVE wiring pending |
| Gamification | HUD, XP, Quests, Leaderboard LIVE ✅ |
| BROskiPets Web3 | LIVE on Base Sepolia 🔥 |
| broski-bot | OPTION A LIVE 🤖 |
| Shop Fulfillment v2 | BUILT 🛒 — deploy + E2E pending |
| Mission Control `/control` | ✅ LIVE — `localhost:8088/control` |
| Governance Ledger | ✅ LIVE + PROVEN |
| Safety Loop | ✅ HyperFlow ✅ Studio ✅ Crew-orchestrator ✅ Ledger |

---

## 🤖 Agent Fleet — 26 Total (25 canonical + `hypercode-mcp-server`)

> 🔴 **STALE — this section's ports do not match reality, and it now also
> understates fleet status: every agent below is actually LIVE, not "building."**
> It predates the 2026-08-19/08-20 fleet reconciliation, the 2026-08-20 late-night
> real fleet launch (item #0 resolved for real, all 25 agents composed up as one
> system, zero unhealthy across 68 containers), and the addition of a 26th agent,
> `fleet-controller` (:8094, Phase 0 of a new mission-director architecture, behind
> `--profile fleet`). Example: this table says `crew-orchestrator :8010` and
> `safety-shepherd :8012`; the real, live values are `:8081` and `:8096`. Don't
> trust the port numbers OR the "building" status below — read `CLAUDE.md`'s
> "CURRENT STATE" section instead, kept accurate every session. Left as-is rather
> than silently rewritten, per "surface contradictions visibly" — needs a real
> pass, not a drive-by fix. See `docs/NEXT_TASKS.md` item #5.

### ✅ Existing Agents (13)
> Core stack — live and stable

| Agent | Port | Status |
|---|---|---|
| crew-orchestrator | :8010 | ✅ Live |
| hyperflow | :8011 | ✅ Live |
| safety-shepherd | :8012 | ✅ Live |
| coder-studio | :8087 | ✅ Live |
| nemo-claw | :8099 | ✅ Live |
| server-guardian | :8013 | ✅ Live |
| mission-control | :8088 | ✅ Live |
| broski-identity | :8020 | ✅ Live |
| brain-constellation | :8021 | ✅ Live |
| hyper-skills | :8022 | ✅ Live |
| evo-harness | :8023 | ✅ Live |
| governance-ledger | :8024 | ✅ Live |
| specialist-bibles | :8025 | ✅ Live |

### 🔨 Ghost Agents — Now Building (12)
> Committed: `296e3a36`, `22089803`, `61bc5ca5`

| Agent | Port | Status |
|---|---|---|
| security-engineer | :8007 | ✅ Built |
| system-architect | :8008 | 🔨 Building |
| test-agent | :8080 | 🔨 Building — ⚠️ check port clash |
| throttle-agent | :8014 | 🔨 Building |
| tips-tricks-writer | :8009 | 🔨 Building |
| super-hyper-broski | :8015 | 🔨 Building |
| hyper-architect | :8091 | 🔨 Building |
| hyper-observer | :8092 | 🔨 Building |
| hyper-worker | :8093 | 🔨 Building |
| hyper-split-agent | :8096 | 🔨 Building |
| session-snapshot | :8097 | 🔨 Building |
| agent-x | custom | 🔨 Building |

---

## ⚠️ Known Risks

| Risk | Status |
|---|---|
| Port :8080 collision (container-internal) | ✅ Resolved 2026-08-20 — uniform `AGENT_PORT=8080` convention enforced across all 24 pre-existing agents (item #9) + `fleet-controller`. |
| Memory pressure at 25+ agents | ⚠️ **Contradicted, 2026-08-22 night.** The 2026-08-20 "proven, zero unhealthy" claim below held for that session, but recreating ~12 containers on top of an already-running 69-container fleet (during the N2 DB-password-rotation session) drove the host to `0.40 GB` free / WSL2's 4GB cap and took the whole WSL2 VM unresponsive (`wsl -e free -m` timed out, `WSL/Service/0x8007274c`, Docker Desktop's own API returning `500`s) — required a full Docker Desktop restart to recover, not just a container restart. Recovered cleanly (staged relaunch: core infra → agents-full.yml → registry/hyperhealth/discord/brain profiles, watching memory between each stage) with zero data loss and zero unhealthy after — but the underlying ceiling is real, not hypothetical. `deploy.resources.limits` are present on all new agents; they don't prevent host-level WSL2 OOM. Original claim: 68 containers live 2026-08-20 late night, zero unhealthy — still true for *that* session's launch pattern (one clean `up -d`, not a live churn of already-running containers). |
| crew-orchestrator SPOF | ✅ Confirmed live — `restart: unless-stopped` + `/health` verified during the 2026-08-20 launch. Still the SPOF architecturally; `fleet-controller` was deliberately built with **no** dependency on it (see `CLAUDE.md`'s Sacred Rules footnote) so it doesn't become a second one. |
| `throttle-agent`'s `MemStream` dependency | ✅ **Resolved — contradicted 2026-10-22:** a `memstream` service now exists in `docker-compose.core.yml` and runs healthy (`appuser`, 512M / 0.25 CPU). _Original note:_ a real, planned component (also depended on by `broski-bot`) that was never actually built anywhere in the compose stack. Not fatal (background polling loop). See `docs/NEXT_TASKS.md` item #2b. |
| Service JWT expiry | `DASHBOARD_SERVICE_JWT` expires 2027-07-13 — re-mint before then |
