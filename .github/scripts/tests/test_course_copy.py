"""Tests for scripts/lib/course_copy.ps1 - the coding course's locked backups, fetched from the Pi and passed on to Google Drive.

Same approach as test_pi_copy.py: fake ssh/scp run the REAL remote commands with bash in a temp folder. No Pi needed.
Run: python -m pytest .github/scripts/tests/test_course_copy.py
"""
import datetime as dt
import hashlib
import json
import os
import subprocess

import pytest

from test_pi_copy import BASH, PS, REPO, pytestmark  # noqa: F401

LIBS = [REPO / "scripts" / "lib" / n for n in ("pi_copy.ps1", "course_copy.ps1")]
FAKES = r"""
function FakeSsh { $c = $args[-1]; $t = $args[-2]
  if ($t -like '*@down*') { $global:LASTEXITCODE = 255; return }
  Push-Location $env:FAKE_PI; try { & $env:FAKE_BASH -c $c } finally { Pop-Location } }
function FakeScp { $global:LASTEXITCODE = 0; $dir = $args[-1]
  Add-Content -LiteralPath (Join-Path $env:FAKE_PI 'fetched.log') ($args[-2] -split '/')[-1]
  $src = Join-Path $env:FAKE_PI (($args[-2] -split ':', 2)[1])
  if (-not (Test-Path -LiteralPath $src)) { $global:LASTEXITCODE = 1; return }
  Copy-Item -LiteralPath $src -Destination $dir
  if ($env:FAKE_CORRUPT) { Add-Content -LiteralPath (Join-Path $dir (Split-Path -Leaf $src)) 'x' } }
"""
NOW = dt.datetime(2026, 12, 28, 11, 30)


def stem(when):
    return f"course_{when:%Y%m%d_%H%M%S}"


def add(folder, when, finished=True):
    folder.mkdir(parents=True, exist_ok=True)
    s, lines = stem(when), []
    for ext in ("dump.gpg", "accounts.gpg"):
        data = f"locked {s} {ext}".encode()
        (folder / f"{s}.{ext}").write_bytes(data)
        lines.append(f"{hashlib.sha256(data).hexdigest()}  {s}.{ext}\n")
    if finished:
        (folder / f"{s}.sha256").write_bytes("".join(lines).encode())
    return s


def stems(folder):
    return sorted(p.name[:-7] for p in folder.glob("*.sha256")) if folder.exists() else []


def ps(body, **env):
    load = "; ".join(f". '{p}'" for p in LIBS)
    cmd = f"$ErrorActionPreference = 'Stop'; {load}; {FAKES}\n$r = @({body}); ConvertTo-Json -InputObject $r -Compress"
    full = dict(os.environ, FAKE_BASH=BASH, **{k: str(v) for k, v in env.items()})
    if os.name == "nt":
        full.pop("PSModulePath", None)
        full.pop("PSMODULEPATH", None)
    out = subprocess.run([PS, "-NoProfile", "-Command", cmd], capture_output=True, text=True, timeout=120, env=full)
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout.strip() or "[]")


@pytest.fixture
def box(tmp_path):
    (tmp_path / "pi" / "course-backups").mkdir(parents=True)
    return tmp_path


def fetch(root, hosts="'up'", now=NOW, **env):
    return ps(f"Copy-CourseFromPi -LocalDir '{root / 'local'}' -Hosts {hosts} -Now ([datetime]'{now:%Y-%m-%dT%H:%M:%S}') -Ssh FakeSsh -Scp FakeScp",
              FAKE_PI=root / "pi", **env)[0]


def deliver(root, now=NOW):
    return ps(f"Copy-CourseToDrive -LocalDir '{root / 'local'}' -DriveDir '{root / 'drive'}' -Now ([datetime]'{now:%Y-%m-%dT%H:%M:%S}')")[0]


def test_a_new_set_reaches_the_laptop_then_drive_intact(box):
    s = add(box / "pi/course-backups", NOW)
    r = fetch(box)
    assert r["Ok"], r
    assert deliver(box)["Ok"]
    for place in ("local", "drive"):
        for ext in ("dump.gpg", "accounts.gpg", "sha256"):
            assert (box / place / f"{s}.{ext}").read_bytes() == (box / "pi/course-backups" / f"{s}.{ext}").read_bytes()
        assert len(list((box / place).iterdir())) == 3


def test_a_set_already_here_is_not_fetched_again(box):
    add(box / "pi/course-backups", NOW)
    fetch(box)
    (box / "pi/fetched.log").unlink()
    assert fetch(box)["Ok"]
    assert not (box / "pi/fetched.log").exists()


def test_missed_nights_are_caught_up(box):
    want = [add(box / "pi/course-backups", NOW - dt.timedelta(days=d)) for d in (3, 2, 1)]
    fetch(box)
    deliver(box)
    assert stems(box / "drive") == want


def test_a_half_written_set_on_the_pi_is_ignored(box):
    good = add(box / "pi/course-backups", NOW - dt.timedelta(days=1))
    add(box / "pi/course-backups", NOW, finished=False)
    fetch(box)
    assert stems(box / "local") == [good]


def test_a_damaged_fetch_is_refused_and_older_copies_survive(box):
    old = add(box / "local", NOW - dt.timedelta(days=1))
    add(box / "pi/course-backups", NOW)
    r = fetch(box, FAKE_CORRUPT=1)
    assert not r["Ok"] and "checksum" in r["Detail"]
    assert stems(box / "local") == [old] and len(list((box / "local").iterdir())) == 3


def test_pi_down_and_fallback(box):
    add(box / "pi/course-backups", NOW)
    r = fetch(box, hosts="'down1','down2'")
    assert not r["Ok"] and "not reachable" in r["Detail"]
    assert fetch(box, hosts="'down1','up'")["Ok"]


def test_no_backups_on_the_pi_is_a_failure(box):
    assert "no finished" in fetch(box)["Detail"]


def test_a_wiped_pi_never_wipes_the_laptop_or_drive(box):
    s = add(box / "local", NOW - dt.timedelta(days=1))
    fetch(box)
    deliver(box)
    assert stems(box / "local") == [s] and stems(box / "drive") == [s]


def test_old_copies_follow_the_same_rule_as_the_pi(box):
    now = dt.datetime(2027, 6, 20, 3, 0)
    made = {i: add(box / "local", now - dt.timedelta(days=i)) for i in range(150)}
    (box / "local" / "notes.txt").write_text("mine")
    deliver(box, now=now)
    want = sorted([made[i] for i in range(14)] + ["course_20270320_030000", "course_20270401_030000", "course_20270501_030000",
                                                  "course_20270601_030000"])
    assert stems(box / "local") == want and stems(box / "drive") == want
    assert (box / "local" / "notes.txt").exists()
    assert len(list((box / "drive").iterdir())) == 3 * len(want)


def test_a_copy_damaged_on_the_laptop_is_not_sent_to_drive(box):
    s = add(box / "local", NOW)
    (box / "local" / f"{s}.dump.gpg").write_bytes(b"rot")
    r = deliver(box)
    assert not r["Ok"] and stems(box / "drive") == []


@pytest.mark.parametrize("hours,expect", [([9], None), ([47, 200], None), ([49], "stale"), ([], "no course backup")])
def test_watchdog_verdict(hours, expect):
    names = ",".join(f"'{stem(NOW - dt.timedelta(hours=h))}.sha256'" for h in hours) or "'notes.txt'"
    got = ps(f"Get-CourseCopyProblem -Where 'Course backup on the Pi' -Names @({names}) -Now ([datetime]'{NOW:%Y-%m-%dT%H:%M:%S}')")
    text = got[0] if got else None
    assert text is None if expect is None else expect in text


def test_the_scripts_use_it():
    main = (REPO / "scripts/offsite_copy.ps1").read_text(encoding="utf-8")
    dog = (REPO / "scripts/backup_watchdog.ps1").read_text(encoding="utf-8")
    assert main.index("Copy-CourseFromPi") < main.index("no COMPLETED source backups")   # an unrelated failure must not skip the course
    assert main.index("Copy-CourseToDrive") < main.index("no COMPLETED source backups")
    assert "Get-CourseCopyProblem" in dog
