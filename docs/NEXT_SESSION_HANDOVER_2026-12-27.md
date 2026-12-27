# 📋 NEXT_SESSION_HANDOVER: 2026-12-27

> Written 2026-12-27, about 02:15. Covers 26 December and the early hours of 27 December.
> The last full handover before this was 2026-10-30. The weeks in between are **not** written up here; use `git log` for those.
> No secret values appear in this file.

## 🌅 Start here

1. **Everything is on and healthy:** 47 containers running, 0 unhealthy. `main` is at `5dc5d9ee` (#949), all checks passed.
2. **Memory is the thing to watch.** Docker has about 1,000 MB free with the crew on, and about 1,600 MB with it off. Have at least 1,200 MB before any restart or swap, and a GREEN guard before a build:
   `python -X utf8 scripts/ram_guard.py --for build`
3. **Nothing is half finished.** Pick the next job from the top of `docs/NEXT_TASKS.md`.

## ✅ What was done

| Item | Result |
|---|---|
| Core logs (#944) | A line break in a value can no longer fake a log entry. Live in `hypercode-core` and `celery-worker`. |
| Skill and agent IDs (#945) | IDs can't steer a call to another page. Live in `hypercode-core`. |
| Package updates (#946) | Five flagged packages updated in the top-level `requirements.txt`. |
| Unused folders (#947) | `dashboard-rebuild` and `tools/roundtrip-worker` removed, HyperStudio moved to `docs/archive/hyperstudio-platform`. |
| `agent-registry` (#948) | An agent that exits with code 143 after `docker stop` is left off. Live. |
| `fcc-proxy` (#949) | Its default AI model had been retired by NVIDIA (HTTP 404). It now defaults to `nemotron-3.5-super-vl-120b-a12b`. Live, and tested with the `claude-sonnet-5` name that was failing. |
| `coder-agent` | On the new image: no chromadb or orjson, about 0.85 GB instead of 1.35 GB. A small build job completed in 1.9 s. |
| Docker background scan | **Switched off** in Docker Desktop. See below. |

## 🐢 The big slowdowns: found and fixed

Docker Desktop was scanning the contents of every image that was downloaded, or even just tagged. One scan used 1.5 to 2.5 GB, ran for up to 45 minutes, and left up to 34 apps unhealthy.

The setting is now off (background SBOM indexing in Docker Desktop). A large image was downloaded afterwards and no scan started. If the laptop crawls after a `docker pull` or `docker tag`, look for a `docker-scout sbom` process and check the setting is still off.

## 😴 Switching the crew off and on

Six apps can be left off when nobody is using the crew. Doing that freed roughly 600 MB. Commands: `docs/HYPERCREW_DOCKER_RUNBOOK.md`, section "Switch the crew off and on".

**Use a long stop limit.** The specialists stop cleanly but need about 13 seconds. If Docker force-kills them (code 137), `agent-registry` treats it as a crash and starts them again.

## ⚠️ Good to know

- **Outside AI is still opt-in.** If you recreate `coder-agent`, `qa-engineer`, `devops-engineer`, `security-engineer` or `system-architect`, set `CREW_LLM_BASE_URL=http://fcc-proxy:8083` in the shell first. Without it they stop using the proxy.
- **Testing `coder-agent`:** put `[HyperCrew stage: build]` in the task to use the proxy. Most other tasks load the local model, which needs memory the laptop may not have.
- **`celery-worker` reads its code from `./backend`.** A code change only needs a restart, not a new image.
- **`agent-registry` is not published by GitHub.** It has to be built on the laptop.

## ↩️ Rollback images

| App | Tag |
|---|---|
| `hypercode-core` | `hypercode-core:rollback-20261226` |
| `coder-agent` | `hypercode-v24-coder-agent:rollback-20261226` |
| `agent-registry` | `hypercode-v24-agent-registry:rollback-20261226` |
| `celery-worker` | `hypercode-v24-celery-worker:rollback-20261227` |

## 🧪 Not tested

- A full crew run (plan to publish) on the new `coder-agent` image and model.
- A real background job through the swapped `celery-worker`.
