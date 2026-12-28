# The coding course's nightly backups: fetched from the Brain Box Pi to this PC, then passed on to Google Drive.
# They are locked on the Pi (brainbox/brain/coursebackup.py) with a key it cannot open, so only ciphertext is ever handled here.
# A set is three files; it counts only once its .sha256 exists, which is therefore always written last and deleted first.
# Used by offsite_copy.ps1 (copy) and backup_watchdog.ps1 (freshness). Needs pi_copy.ps1. Tests: .github/scripts/tests/test_course_copy.py

$script:CourseRegex = '^(course_(\d{8}_\d{6}))\.sha256$'
$script:CourseParts = @('dump.gpg', 'accounts.gpg')

function Get-CourseTime([string]$Stem) {
    [datetime]::ParseExact($Stem.Substring(7), 'yyyyMMdd_HHmmss', [Globalization.CultureInfo]::InvariantCulture)
}

# PURE: finished sets among some file names, oldest first.
function Get-CourseStems([string[]]$Names) {
    @($Names | ForEach-Object { if ($_ -match $script:CourseRegex) { $Matches[1] } } | Sort-Object -Unique)
}

# PURE: the Pi's own rule. The newest set of each of the last 14 backed-up days, plus the first of each month for about 3 months.
function Select-CourseKeep([string[]]$Stems, [datetime]$Now = (Get-Date), [int]$Nights = 14, [int]$MonthlyDays = 92) {
    $byDay = @{}; $byMonth = @{}
    foreach ($s in @($Stems | Sort-Object)) { $byDay[$s.Substring(7, 8)] = $s }
    $days = @($byDay.Keys | Sort-Object)
    foreach ($d in $days) {
        $m = $d.Substring(0, 6)
        if (-not $byMonth.ContainsKey($m) -and ($Now - (Get-CourseTime $byDay[$d])).TotalDays -le $MonthlyDays) { $byMonth[$m] = $byDay[$d] }
    }
    @(@($days | Select-Object -Last $Nights | ForEach-Object { $byDay[$_] }) + @($byMonth.Values) | Sort-Object -Unique)
}

function Get-CourseFolderStems([string]$Dir) {
    if (-not (Test-Path -LiteralPath $Dir)) { return @() }
    @(Get-CourseStems @(Get-ChildItem -LiteralPath $Dir -File | ForEach-Object { $_.Name }))
}

function Remove-OldCourseSets([string]$Dir, [datetime]$Now) {
    $have = @(Get-CourseFolderStems $Dir); $keep = @(Select-CourseKeep $have $Now)
    foreach ($s in $have) {
        if ($keep -contains $s) { continue }
        foreach ($ext in @('sha256') + $script:CourseParts) { Remove-Item -LiteralPath (Join-Path $Dir "$s.$ext") -Force -ErrorAction SilentlyContinue }
    }
}

# $true when both locked files are there and match the set's checksums.
function Test-CourseSet([string]$Dir, [string]$Stem) {
    $lines = @(Get-Content -LiteralPath (Join-Path $Dir "$Stem.sha256") -ErrorAction SilentlyContinue)
    foreach ($ext in $script:CourseParts) {
        $file = Join-Path $Dir "$Stem.$ext"
        $want = $lines | Where-Object { $_ -match "^([0-9a-f]{64})  $([regex]::Escape("$Stem.$ext"))$" } | ForEach-Object { $_.Substring(0, 64) }
        if (-not $want -or -not (Test-Path -LiteralPath $file)) { return $false }
        if ((Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash -ne $want) { return $false }
    }
    return $true
}

# Moves a checked set from one folder to another on the same disk, checksum file last.
function Move-CourseSet([string]$From, [string]$To, [string]$Stem) {
    foreach ($ext in $script:CourseParts + @('sha256')) {
        Move-Item -LiteralPath (Join-Path $From "$Stem.$ext") -Destination (Join-Path $To "$Stem.$ext") -Force -ErrorAction Stop
    }
}

# Lists the course backup files on the first host that answers. Host is $null when none did.
function Get-PiCourseNames([string[]]$Hosts = $script:PiDefaultHosts, [string]$User = 'lyndz', [string]$Dir = 'course-backups', [string]$Ssh = 'ssh') {
    Assert-PiDir $Dir
    foreach ($h in $Hosts) {
        $r = Invoke-PiSsh "$User@$h" "mkdir -p -m 700 $Dir && ls -1 $Dir" $Ssh
        if ($r.Code -eq 0) { return [pscustomobject]@{ Host = $h; Names = @($r.Lines) } }
    }
    [pscustomobject]@{ Host = $null; Names = @() }
}

# Fetches every set this PC should have and does not. Nothing is accepted until its checksums match. Returns Ok / Detail.
function Copy-CourseFromPi([string]$LocalDir, [string[]]$Hosts = $script:PiDefaultHosts, [string]$User = 'lyndz', [string]$Dir = 'course-backups',
                           [datetime]$Now = (Get-Date), [string]$Ssh = 'ssh', [string]$Scp = 'scp') {
    function Result($ok, $detail) { [pscustomobject]@{ Ok = $ok; Detail = $detail } }
    $pi = Get-PiCourseNames $Hosts $User $Dir $Ssh
    if (-not $pi.Host) { return Result $false ('Pi not reachable (tried ' + ($Hosts -join ', ') + ')') }
    $there = @(Get-CourseStems $pi.Names)
    if (-not $there.Count) { return Result $false 'no finished course backup on the Pi' }

    New-Item -ItemType Directory -Force -Path $LocalDir | Out-Null
    $here = @(Get-CourseFolderStems $LocalDir)
    $wanted = @(Select-CourseKeep @($there + $here) $Now | Where-Object { $here -notcontains $_ })
    $incoming = Join-Path $LocalDir '.incoming'
    try {
        foreach ($s in $wanted) {
            Remove-Item -LiteralPath $incoming -Recurse -Force -ErrorAction SilentlyContinue
            New-Item -ItemType Directory -Force -Path $incoming | Out-Null
            # Relative destination on purpose: Git's scp reads "C:\..." as a host called C.
            Push-Location -LiteralPath $incoming
            try {
                foreach ($ext in $script:CourseParts + @('sha256')) {
                    & { $ErrorActionPreference = 'Continue'; & $Scp -q @script:PiSshOptions "$User@$($pi.Host):$Dir/$s.$ext" '.' 2>&1 | Out-Null }
                    if ($LASTEXITCODE -ne 0) { return Result $false "could not fetch $s (scp exit $LASTEXITCODE)" }
                }
            } finally { Pop-Location }
            if (-not (Test-CourseSet $incoming $s)) { return Result $false "$s did not match its checksum; it was thrown away, older copies kept" }
            Move-CourseSet $incoming $LocalDir $s
        }
    } finally { Remove-Item -LiteralPath $incoming -Recurse -Force -ErrorAction SilentlyContinue }
    Result $true "$($wanted.Count) new, newest is $(@($there | Sort-Object)[-1]) (checksums verified)"
}

# Puts every kept set into the Drive folder, then tidies old ones in both places. Returns Ok / Detail.
# Ok means written to the Drive folder: uploading it is Drive for Desktop's job.
function Copy-CourseToDrive([string]$LocalDir, [string]$DriveDir, [datetime]$Now = (Get-Date)) {
    function Result($ok, $detail) { [pscustomobject]@{ Ok = $ok; Detail = $detail } }
    New-Item -ItemType Directory -Force -Path $DriveDir | Out-Null
    $done = @(Get-CourseFolderStems $DriveDir); $sent = 0; $bad = @()
    foreach ($s in @(Select-CourseKeep @(Get-CourseFolderStems $LocalDir) $Now)) {
        if ($done -contains $s) { continue }
        if (-not (Test-CourseSet $LocalDir $s)) { $bad += $s; continue }
        foreach ($ext in $script:CourseParts + @('sha256')) {
            Copy-Item -LiteralPath (Join-Path $LocalDir "$s.$ext") -Destination (Join-Path $DriveDir "$s.$ext") -Force -ErrorAction Stop
        }
        if (Test-CourseSet $DriveDir $s) { $sent++ } else { Remove-Item -LiteralPath (Join-Path $DriveDir "$s.sha256") -Force -ErrorAction SilentlyContinue; $bad += $s }
    }
    if ($bad.Count) { return Result $false "checksum mismatch for $($bad -join ', '); nothing old was deleted" }
    foreach ($d in $LocalDir, $DriveDir) { if (Test-Path -LiteralPath $d) { Remove-OldCourseSets $d $Now } }
    Result $true "$sent new"
}

# PURE: the watchdog's verdict. $null = healthy. No ages in the text, so alerts de-duplicate.
function Get-CourseCopyProblem([string]$Where, [string[]]$Names, [double]$MaxAgeHours = 48, [datetime]$Now = (Get-Date)) {
    $stems = @(Get-CourseStems $Names)
    if (-not $stems.Count) { return "${Where}: no course backup found" }
    if (($Now - (Get-CourseTime $stems[-1])).TotalHours -gt $MaxAgeHours) { return "$Where is stale: newest is $($stems[-1]) (limit $MaxAgeHours h)" }
    return $null
}
