# 📋 NEXT_SESSION_HANDOVER: 2026-12-27

> Written 2026-12-27, about 02:15, updated the same day about 19:15. Covers 26 and 27 December.
> The last full handover before this was 2026-10-30. The weeks in between are **not** written up here; use `git log` for those.
> No secret values appear in this file.

## 🌅 Start here

1. **43 containers are running.** `main` is at `330f36bb` (#954), all checks passed. Four crew apps are **off on purpose** to give the laptop a rest: `brain-agent`, `security-engineer`, `system-architect` and `devops-engineer`. A basic crew job runs without them.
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
| Crew safety check (#951) | `hypercode-core` was sending `safety-shepherd` the wrong key, so crew jobs stopped at the first check. Fixed and live. |
| AI answer limit (#952) | Raised from 1,500 to 4,000 tokens for `coder-agent` and `qa-engineer`. Live. |
| Full crew job | **Passed** with the new image and model. See below. |
| Docker background scan | **Switched off** in Docker Desktop. See below. |

## 🏆 Full crew job: passed on the third try

Goal used each time: "add a version endpoint to the API".

| Run (27 Dec) | Result | Cause |
|---|---|---|
| 11:06 | Failed after 7 s | The log said `safety-shepherd` was unreachable. It was really refusing core's key. Fixed in #951. |
| 13:31 | Failed at the build | The model spent all 1,500 tokens thinking and wrote no answer. Fixed in #952. |
| 16:06 | **ALLOW in 113 s** | Build 38 s (2,024 tokens), review 7 s with a PASS. |

This is the first pass on the new image and model, not the first ever: earlier crew runs passed in October, about 60 % of the time. One pass is not a success rate. The test script always rejects the publish gate, so no PR was opened. Nobody has read the generated code; only the crew's own checks passed it.

The laptop's load climbed to about 48 around the run and up to 4 apps showed unhealthy for a while. They recovered without help.

## 🏆 Crew score: 9 of 10 passed

`scripts/measure-crew-rate.sh`, 18:49 to 19:05 on 27 December, after pausing some apps to free memory.

| Goal | Result | Seconds |
|---|---|---|
| Version endpoint | ALLOW | 44 |
| `/ping` endpoint | ALLOW | 80 |
| Celsius to fahrenheit | ALLOW | 36 |
| URL slug helper | ALLOW | 69 |
| README section | ALLOW | 41 |
| Count words in a string | ALLOW | 86 |
| Reverse a string | ALLOW | 43 |
| Bytes as a readable size | BLOCK: the reviewer said FAIL | 73 |
| Leap year check | ALLOW | 35 |
| Split a list into chunks | ALLOW | 36 |

- **The one BLOCK was a proper review verdict,** not a crash, timeout or cut-off answer. The review text is not kept, so we can't say whether the reviewer was right.
- **October scored 9 of 15 (60 %).** This looks better, but 10 jobs is a small sample (a rough 95 % range is 60 to 98 %), and the goals were not all the same.
- **These are small, simple goals.** The score says nothing about bigger jobs. ALLOW means the crew's own checks passed; nobody has read or run the code.
- **6 of the 10 jobs had a build or review over the old 1,500 token limit.** The highest was 2,523, so 4,000 leaves room.
- **Free memory made a big difference.** With about 1,440 MB free, jobs averaged 54 s and no app was seen unhealthy. The earlier test, at about 1,200 MB, averaged 186 s and was cut short.

**To free the memory:** `docker stop hyperhealth-api broski-pets-bridge prometheus docker-stats-exporter`, then `docker start` the same four afterwards. `hyperhealth-worker` was stopped too, but `agent-registry` took that for a crash and restarted it.

## 📏 Earlier the same day: 3 of 4 passed, test cut short

`scripts/measure-crew-rate.sh` with its 5 default goals, 17:44 to 18:00 on 27 December.

| Goal | Result | Seconds |
|---|---|---|
| Version endpoint | FAILED: "no crew slot: free RAM is below the safety floor". The AI was never asked. | 224 |
| `/ping` endpoint | ALLOW | 108 |
| Celsius to fahrenheit | ALLOW | 120 |
| URL slug helper | ALLOW | 290 |
| README section | Not run: the RAM guard was RED, so the script stopped | |

- **All 3 jobs that reached the AI passed.** In October these 5 goals scored 3 of 5, and 9 of 15 overall.
- **This does not prove the crew is better.** 3 is a very small sample, and one goal never ran.
- **The laptop was the limit in this test, not the AI.** Core will not start a crew step with less than 1,200 MB free inside Docker, and the laptop was close to that line all afternoon. The one failure and the early stop were both safety limits doing their job. The script does not record why the guard was RED: low memory is likely, but a slow Docker also counts.
- **The 4,000 token limit is needed.** All 3 builds and one review used more than the old 1,500 (1,728 to 2,093 tokens). None reached 4,000.
- The load inside Docker reached 87 during the test. Afterwards 43 apps were running and none were unhealthy.

## 🐢 The big slowdowns: found and fixed

Docker Desktop was scanning the contents of every image that was downloaded, or even just tagged. One scan used 1.5 to 2.5 GB, ran for up to 45 minutes, and left up to 34 apps unhealthy.

The setting is now off (background SBOM indexing in Docker Desktop). A large image was downloaded afterwards and no scan started. If the laptop crawls after a `docker pull` or `docker tag`, look for a `docker-scout sbom` process and check the setting is still off.

## 😴 Switching the crew off and on

Six apps can be left off when nobody is using the crew. Doing that freed roughly 600 MB. Commands: `docs/HYPERCREW_DOCKER_RUNBOOK.md`, section "Switch the crew off and on".

**Use a long stop limit.** The specialists stop cleanly but need about 13 seconds. If Docker force-kills them (code 137), `agent-registry` treats it as a crash and starts them again.

## ⚠️ Good to know

- **Outside AI is still opt-in.** If you recreate `coder-agent`, `qa-engineer`, `devops-engineer`, `security-engineer` or `system-architect`, set `CREW_LLM_BASE_URL=http://fcc-proxy:8083` in the shell first. Without it they stop using the proxy. The 4,000 token limit is the default and needs no setting; `CREW_LLM_MAX_TOKENS` overrides it.
- **Testing `coder-agent`:** put `[HyperCrew stage: build]` in the task to use the proxy. Most other tasks load the local model, which needs memory the laptop may not have.
- **`celery-worker` reads its code from `./backend`.** A code change only needs a restart, not a new image.
- **`agent-registry` is not published by GitHub.** It has to be built on the laptop.

## ↩️ Rollback images

| App | Tag |
|---|---|
| `hypercode-core` | `hypercode-core:rollback-20261227` (before #951), `hypercode-core:rollback-20261226` |
| `coder-agent` | `hypercode-v24-coder-agent:rollback-20261226` |
| `agent-registry` | `hypercode-v24-agent-registry:rollback-20261226` |
| `celery-worker` | `hypercode-v24-celery-worker:rollback-20261227` |

## 🧪 Not tested

- The publish step of a crew job. The test always stops at that gate.
- Bigger or harder crew goals. Everything measured so far is one small change.
- A real background job through the swapped `celery-worker`.
