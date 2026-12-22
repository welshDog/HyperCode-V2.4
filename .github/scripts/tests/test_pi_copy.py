"""Tests for scripts/lib/pi_copy.ps1 - the encrypted backup copy on the Brain Box Pi.

ssh/scp are replaced by PowerShell functions that run the REAL remote commands with bash in a temp folder, so upload,
checksum, rename and prune are exercised without a Pi. Needs PowerShell and bash; skipped otherwise.
Run: python -m pytest .github/scripts/tests/test_pi_copy.py
"""
import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[3]
LIB = REPO / "scripts" / "lib" / "pi_copy.ps1"
# Windows PowerShell 5.1 first: it is what the scheduled task runs. CI (Linux) uses pwsh.
PS = shutil.which("powershell") or shutil.which("pwsh")
# On Windows a bare "bash" can be the WSL launcher, so use Git's.
BASH = next((b for b in (r"C:\Program Files\Git\bin\bash.exe",) if os.path.exists(b)), None) if os.name == "nt" else shutil.which("bash")
pytestmark = pytest.mark.skipif(PS is None or BASH is None, reason="PowerShell or bash not available")

FAKES = r"""
function FakeSsh { $c = $args[-1]; $t = $args[-2]
  if ($t -like '*@down*') { $global:LASTEXITCODE = 255; return }
  if ($env:FAKE_DF -and $c -like '*df -Pm*') { $global:LASTEXITCODE = 0; return "/dev/x 100 90 $($env:FAKE_DF) 9% /" }
  Push-Location $env:FAKE_PI; try { & $env:FAKE_BASH -c $c } finally { Pop-Location } }
function FakeScp { $src = $args[-2]; $dst = Join-Path $env:FAKE_PI (($args[-1] -split ':', 2)[1])
  Copy-Item -LiteralPath $src -Destination $dst; if ($env:FAKE_CORRUPT) { Add-Content -LiteralPath $dst 'x' }; $global:LASTEXITCODE = 0 }
"""


def name(day):
    return f"hypercode_202612{day:02d}_110000_202612{day:02d}_111500.7z"


def ps(body, **env):
    cmd = f"$ErrorActionPreference = 'Stop'; . '{LIB}'; {FAKES}\n$r = @({body}); ConvertTo-Json -InputObject $r -Compress"
    full = dict(os.environ, FAKE_BASH=BASH, **{k: str(v) for k, v in env.items()})
    if os.name == "nt":  # a PowerShell 7 parent leaks its module path, which breaks 5.1's own cmdlets (Get-FileHash)
        full.pop("PSModulePath", None)
        full.pop("PSMODULEPATH", None)
    out = subprocess.run([PS, "-NoProfile", "-Command", cmd], capture_output=True, text=True, timeout=120, env=full)
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout.strip() or "[]")


@pytest.fixture
def pi(tmp_path):
    (tmp_path / "pi" / "hypercode-backups").mkdir(parents=True)
    (tmp_path / "src").mkdir()
    return tmp_path


def copy(root, day, hosts="'up'", keep=7, **env):
    arc = root / "src" / name(day)
    arc.write_bytes(b"cipher" * 1000 + bytes([day]))
    return ps(f"Copy-ArchiveToPi -Archive '{arc}' -Keep {keep} -Hosts {hosts} -MinFreeMB 1 -Ssh FakeSsh -Scp FakeScp",
              FAKE_PI=root / "pi", **env)[0]


def on_pi(root):
    return sorted(p.name for p in (root / "pi" / "hypercode-backups").iterdir())


def test_copy_lands_intact_with_no_partial_file(pi):
    r = copy(pi, 22)
    assert r["Ok"] and r["Host"] == "up"
    assert on_pi(pi) == [name(22)]
    assert (pi / "pi/hypercode-backups" / name(22)).read_bytes() == (pi / "src" / name(22)).read_bytes()


def test_falls_back_to_the_next_host(pi):
    assert copy(pi, 22, hosts="'down1','up'")["Host"] == "up"


def test_all_hosts_down_is_a_failure(pi):
    r = copy(pi, 22, hosts="'down1','down2'")
    assert not r["Ok"] and "not reachable" in r["Detail"]


def test_corrupt_upload_is_rejected_and_older_copies_survive(pi):
    for d in (19, 20):
        (pi / "pi/hypercode-backups" / name(d)).write_bytes(b"old")
    r = copy(pi, 22, keep=1, FAKE_CORRUPT=1)
    assert not r["Ok"] and "checksum" in r["Detail"]
    assert on_pi(pi) == [name(19), name(20)]


def test_low_space_copies_nothing(pi):
    r = copy(pi, 22, FAKE_DF=0)
    assert not r["Ok"] and "free" in r["Detail"]
    assert on_pi(pi) == []


def test_prunes_to_the_newest_and_never_touches_other_files(pi):
    for d in (17, 18, 19):
        (pi / "pi/hypercode-backups" / name(d)).write_bytes(b"old")
    (pi / "pi/hypercode-backups/family-photos.7z").write_bytes(b"keep me")
    assert copy(pi, 22, keep=2)["Ok"]
    assert on_pi(pi) == ["family-photos.7z", name(19), name(22)]


def test_keep_zero_is_refused():
    assert ps(f"$(try {{ Select-PiPrune @('{name(1)}') 0; 'deleted' }} catch {{ 'refused' }})") == ["refused"]


@pytest.mark.parametrize("bad", ["../etc", "a b", "x;rm", "/", ""])
def test_unsafe_folder_names_are_refused(bad):
    assert ps(f"$(try {{ Get-PiArchives -Dir '{bad}' -Ssh FakeSsh; 'ran' }} catch {{ 'refused' }})") == ["refused"]


@pytest.mark.parametrize("days, expect", [([20, 22], None), ([19, 20], "stale"), ([], "no HyperCode archive")])
def test_watchdog_verdict(days, expect):
    names = "@(" + ",".join(f"'{name(d)}'" for d in days) + ")"
    got = ps(f"Get-PiCopyProblem -Names {names} -MaxAgeHours 26 -Now ([datetime]'2026-12-23T12:00:00')")
    assert (got in ([], [None])) if expect is None else (expect in got[0])


def test_listing_reports_unreachable_and_ignores_partials(pi):
    d = pi / "pi/hypercode-backups"
    (d / name(22)).write_bytes(b"x")
    (d / (name(23) + ".part")).write_bytes(b"x")
    assert ps("Get-PiArchives -Hosts 'up' -Ssh FakeSsh", FAKE_PI=pi / "pi")[0]["Names"] == [name(22)]
    assert ps("Get-PiArchives -Hosts 'down' -Ssh FakeSsh")[0]["Host"] is None
