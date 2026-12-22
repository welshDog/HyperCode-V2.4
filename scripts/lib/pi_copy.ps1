# Copies the encrypted off-site archive to the Brain Box Pi, a different machine with its own storage.
# Why: C: and H: turned out to be partitions of ONE SSD, and Google Drive had not synced since 2026-11-27, so a single
# disk failure would have lost every backup newer than that. The Pi only ever receives the AES-256 .7z, never the passphrase.
# Used by offsite_copy.ps1 (copy) and backup_watchdog.ps1 (freshness). Tests: .github/scripts/tests/test_pi_copy.py
# Remote commands must not contain double quotes: Windows PowerShell 5.1 mangles them when calling native programs.

$script:PiDefaultHosts = @('brainbox.local', '192.168.137.111', '192.168.50.95')   # same list as brainbox/brain/backup.py
$script:PiArchiveRegex = '^hypercode_(\d{8}_\d{6})_\d{8}_\d{6}\.7z$'
$script:PiSshOptions   = @('-o', 'BatchMode=yes', '-o', 'ConnectTimeout=12', '-o', 'ServerAliveInterval=15', '-o', 'ServerAliveCountMax=3')

function Assert-PiDir([string]$Dir) {
    if ($Dir -notmatch '^[A-Za-z0-9][A-Za-z0-9_-]*$') { throw "unsafe Pi folder name '$Dir'" }
}

# Runs one command on the Pi. stderr is folded into Text and must not trip a caller's $ErrorActionPreference='Stop'.
function Invoke-PiSsh([string]$Target, [string]$Command, [string]$Ssh = 'ssh') {
    $ErrorActionPreference = 'Continue'
    $out = & $Ssh -n @script:PiSshOptions $Target $Command 2>&1
    [pscustomobject]@{ Code = $LASTEXITCODE; Lines = @($out | ForEach-Object { "$_".Trim() } | Where-Object { $_ }) }
}

# PURE: which file names to delete so only the newest $Keep archives stay. Names that are not ours are never returned.
function Select-PiPrune([string[]]$Names, [int]$Keep) {
    if ($Keep -lt 1) { throw 'Keep must be at least 1' }
    @($Names | Where-Object { $_ -match $script:PiArchiveRegex } | Sort-Object -Descending | Select-Object -Skip $Keep)
}

# PURE: the watchdog's verdict on the archives found on the Pi. $null = healthy. No ages in the text, so alerts de-duplicate.
function Get-PiCopyProblem([string[]]$Names, [double]$MaxAgeHours, [datetime]$Now = (Get-Date)) {
    $newest = @($Names | Where-Object { $_ -match $script:PiArchiveRegex } | Sort-Object -Descending | Select-Object -First 1)
    if (-not $newest) { return 'Brain Box Pi copy: no HyperCode archive found on the Pi' }
    [void]($newest[0] -match $script:PiArchiveRegex)
    $made = [datetime]::ParseExact($Matches[1], 'yyyyMMdd_HHmmss', [Globalization.CultureInfo]::InvariantCulture)
    if (($Now - $made).TotalHours -gt $MaxAgeHours) { return "Brain Box Pi copy is stale: newest is $($newest[0]) (limit $MaxAgeHours h)" }
    return $null
}

# Lists the archives on the first host that answers. Host is $null when none did.
function Get-PiArchives([string[]]$Hosts = $script:PiDefaultHosts, [string]$User = 'lyndz', [string]$Dir = 'hypercode-backups', [string]$Ssh = 'ssh') {
    Assert-PiDir $Dir
    foreach ($h in $Hosts) {
        $r = Invoke-PiSsh "$User@$h" "mkdir -p -m 700 $Dir && ls -1 $Dir" $Ssh
        if ($r.Code -eq 0) { return [pscustomobject]@{ Host = $h; Names = @($r.Lines | Where-Object { $_ -match $script:PiArchiveRegex }) } }
    }
    [pscustomobject]@{ Host = $null; Names = @() }
}

# Upload to <name>.part, compare SHA-256 on the Pi, only then rename into place and prune. Returns Ok / Host / Detail.
function Copy-ArchiveToPi([string]$Archive, [int]$Keep = 7, [string[]]$Hosts = $script:PiDefaultHosts, [string]$User = 'lyndz',
                          [string]$Dir = 'hypercode-backups', [int]$MinFreeMB = 5120, [string]$Ssh = 'ssh', [string]$Scp = 'scp') {
    function Result($ok, $h, $detail) { [pscustomobject]@{ Ok = $ok; Host = $h; Detail = $detail } }
    Assert-PiDir $Dir
    $name = Split-Path -Leaf $Archive
    if ($name -notmatch $script:PiArchiveRegex) { return Result $false $null "unexpected archive name '$name'" }
    $want = (Get-FileHash -LiteralPath $Archive -Algorithm SHA256).Hash.ToLower()

    $target = $null; $piHost = $null
    foreach ($h in $Hosts) {
        $r = Invoke-PiSsh "$User@$h" "mkdir -p -m 700 $Dir && df -Pm $Dir | tail -n 1" $Ssh
        if ($r.Code -eq 0) { $target = "$User@$h"; $piHost = $h; break }
    }
    if (-not $target) { return Result $false $null ('Pi not reachable (tried ' + ($Hosts -join ', ') + ')') }
    # df -P line: filesystem, size, used, available, capacity, mount
    $free = 0
    if (-not $r.Lines -or -not [int]::TryParse((($r.Lines[-1] -split '\s+')[3]), [ref]$free)) { return Result $false $piHost 'could not read free space on the Pi' }
    if ($free -lt $MinFreeMB) { return Result $false $piHost "only $free MB free on the Pi (min $MinFreeMB MB); nothing copied" }

    # Relative source name on purpose: Git's scp reads "C:\..." as a host called C.
    Push-Location -LiteralPath (Split-Path -Parent $Archive)
    try {
        $ErrorActionPreference = 'Continue'
        & $Scp -q @script:PiSshOptions "./$name" "${target}:$Dir/$name.part" 2>&1 | Out-Null
        $sent = $LASTEXITCODE
    } finally { Pop-Location }
    if ($sent -ne 0) { return Result $false $piHost "scp exit $sent" }

    $r = Invoke-PiSsh $target "sha256sum $Dir/$name.part" $Ssh
    $got = if ($r.Code -eq 0 -and $r.Lines) { ($r.Lines[-1] -split '\s+')[0].ToLower() } else { '' }
    if ($got -ne $want) {
        [void](Invoke-PiSsh $target "rm -f $Dir/$name.part" $Ssh)
        return Result $false $piHost 'checksum on the Pi does not match; the bad copy was removed, older copies kept'
    }
    $r = Invoke-PiSsh $target "chmod 600 $Dir/$name.part && mv -f $Dir/$name.part $Dir/$name && ls -1 $Dir" $Ssh
    if ($r.Code -ne 0) { return Result $false $piHost "could not finish the copy on the Pi (exit $($r.Code))" }

    $old = @(Select-PiPrune $r.Lines $Keep)
    $note = ''
    if ($old.Count) {
        $d = Invoke-PiSsh $target ('rm -f ' + (($old | ForEach-Object { "$Dir/$_" }) -join ' ')) $Ssh
        if ($d.Code -ne 0) { $note = ' (old archives could not be pruned)' }
    }
    Result $true $piHost "$name (checksum verified on the Pi)$note"
}

# $true / $false when Windows can tell whether two drive letters share a physical disk, $null when it cannot.
function Test-SamePhysicalDisk([string]$PathA, [string]$PathB) {
    try {
        $n = foreach ($p in $PathA, $PathB) { (Get-Partition -DriveLetter ([IO.Path]::GetPathRoot($p).Substring(0, 1)) -ErrorAction Stop).DiskNumber }
        return ($n[0] -eq $n[1])
    } catch { return $null }
}
