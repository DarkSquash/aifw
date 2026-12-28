# Keeps the installed aifw and the main folder in sync with origin/main (ADR-0081).
# Scheduled task: powershell -File update-local.ps1 -Root <main folder>   (made by -Install)
# Windows PowerShell 5.1 compatible; keep this file ASCII.
param([switch]$Install, [string]$Root)

# Continue, not Stop: in 5.1 the stderr of a native command is an error record; success is decided by $LASTEXITCODE.
$ErrorActionPreference = 'Continue'
if (-not $Root) { $Root = Split-Path -Parent $PSScriptRoot }
$Root = [System.IO.Path]::GetFullPath($Root).TrimEnd('\')
$State = Join-Path $env:LOCALAPPDATA 'aifw'
$Log = Join-Path $State 'update.log'
$Applied = Join-Path $State 'applied'
$Notified = Join-Path $State 'notified'
$Copy = Join-Path $State 'update-local.ps1'
$Source = 'git+https://github.com/DarkSquash/aifw@main'
New-Item -ItemType Directory -Force $State | Out-Null

function Write-Log($Text) { Add-Content -LiteralPath $Log -Value ('{0} {1}' -f (Get-Date -Format s), $Text) }

# Runs a native command, logs its output and returns the exit code.
function Invoke-Native {
    # A command missing from PATH does not set $LASTEXITCODE; without this the code of an earlier command would stay.
    $global:LASTEXITCODE = 127
    $out = & $args[0] @($args | Select-Object -Skip 1) 2>&1 | ForEach-Object { "$_" }
    $code = $LASTEXITCODE
    foreach ($line in $out) { Write-Log "  $line" }
    Write-Log ('{0} {1} -> {2}' -f $args[0], (($args | Select-Object -Skip 1) -join ' '), $code)
    return $code
}

function Read-State($Path) { if (Test-Path -LiteralPath $Path) { (Get-Content -LiteralPath $Path -Raw).Trim() } }

if ($Install) {
    # A worktree has a .git file; its folder can disappear and it follows another branch.
    if (-not (Test-Path -LiteralPath (Join-Path $Root '.git') -PathType Container)) {
        Write-Error "Install from the main folder of the aifw repository (-Root $Root has no .git folder)."
        exit 1
    }
    # No --force: it deletes the environment and breaks the install when a process still uses it.
    if ((Invoke-Native uv tool install $Source) -ne 0) { Write-Error "uv tool install failed; see $Log"; exit 1 }
    try {
        $ErrorActionPreference = 'Stop'
        Copy-Item -LiteralPath $PSCommandPath -Destination $Copy -Force -ErrorAction Stop
        $arguments = '--headless powershell.exe -NoProfile -ExecutionPolicy Bypass -File "{0}" -Root "{1}"' -f $Copy, $Root
        $action = New-ScheduledTaskAction -Execute 'conhost.exe' -Argument $arguments
        $trigger = New-ScheduledTaskTrigger -Once -At (Get-Date) -RepetitionInterval (New-TimeSpan -Minutes 10)
        $settings = New-ScheduledTaskSettingsSet -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Minutes 30) -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
        Register-ScheduledTask -TaskName 'aifw-update' -Action $action -Trigger $trigger -Settings $settings -Force -ErrorAction Stop | Out-Null
    } catch {
        Write-Log "install failed: $_"
        Write-Error "Install failed: $_"
        exit 1
    }
    Write-Host "Task aifw-update registered (every 10 min). Log: $Log"
    exit 0
}

# 1. Nothing new: stop. No network is only a log line.
if ((Invoke-Native git -C $Root fetch origin main) -ne 0) { exit 0 }
$target = (& git -C $Root rev-parse origin/main).Trim()
if ($target -eq (Read-State $Applied)) { exit 0 }

# 2. A session wrote a record in the last 5 minutes: try again next round.
$folders = @($Root) + @(Get-ChildItem -LiteralPath (Join-Path $Root '.claude\worktrees') -Directory -ErrorAction SilentlyContinue | ForEach-Object FullName)
$busy = $folders | ForEach-Object { Get-ChildItem -LiteralPath (Join-Path $_ '.aifw\runs') -Filter *.jsonl -ErrorAction SilentlyContinue } |
    Where-Object { $_.LastWriteTime -gt (Get-Date).AddMinutes(-5) }
if ($busy) { Write-Log "active session ($($busy[0].FullName)); postponed $target"; exit 0 }
# A long aifw validate writes no record; match by path, this repo's own tests run under an aifw from another one.
$installed = (Get-Command aifw -ErrorAction SilentlyContinue).Source
if ($installed -and (Get-Process -Name aifw -ErrorAction SilentlyContinue | Where-Object { $_.Path -eq $installed })) {
    Write-Log "aifw is running ($installed); postponed $target"; exit 0
}

# 3 and 4. Upgrade the install; fast-forward the folder and refresh .claude/ only when it is on main.
$step = $null
# Not "uv tool upgrade": it follows the recorded source and does nothing after a reinstall from the local folder.
if ((Invoke-Native uv tool install --upgrade $Source) -ne 0) { $step = 'uv tool install --upgrade' }
$onMain = (& git -C $Root branch --show-current) -eq 'main'
if (-not $step -and $onMain) {
    if ((Invoke-Native git -C $Root merge --ff-only --no-overwrite-ignore origin/main) -ne 0) { $step = 'git merge --ff-only' }
    else {
        Push-Location -LiteralPath $Root
        if ((Invoke-Native aifw claude enable) -ne 0) { $step = 'aifw claude enable' }
        elseif ((Invoke-Native aifw claude install) -ne 0) { $step = 'aifw claude install' }
        Pop-Location
    }
}

if ($step) {
    Write-Log "FAILED at $step for $target; retry next round"
    if ((Read-State $Notified) -ne $target) {
        Set-Content -LiteralPath $Notified -Value $target
        if (Get-Command msg -ErrorAction SilentlyContinue) {
            & msg * /TIME:600 "aifw: update failed at $step. Log: $Log" 2>&1 | Out-Null
            # msg.exe is the only channel for failures; not every Windows edition has it.
        }
    }
    exit 1
}

# 5. Folder on another branch stays pending until it is back on main.
if (-not $onMain) { Write-Log "folder not on main; install updated, folder pending for $target"; exit 0 }
Set-Content -LiteralPath $Applied -Value $target
$fresh = Join-Path $Root 'scripts\update-local.ps1'
if (-not (Test-Path -LiteralPath $fresh)) { Write-Log "no scripts/update-local.ps1 in the folder; copy kept" }
elseif ((Invoke-Native git -C $Root diff --quiet origin/main -- scripts/update-local.ps1) -eq 0) { Copy-Item -LiteralPath $fresh -Destination $Copy -Force }
else { Write-Log "scripts/update-local.ps1 differs from origin/main; old copy kept" }
Write-Log "applied $target"
# Child process: a toast failure cannot reach this run; the AppId is PowerShell's own, so no app has to be registered.
$toast = "`$m = [Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime]; `$x = `$m::GetTemplateContent('ToastText02'); `$t = `$x.GetElementsByTagName('text'); `$t.Item(0).InnerText = 'aifw atualizado'; `$t.Item(1).InnerText = 'Commit $($target.Substring(0, 7)) instalado.'; `$m::CreateToastNotifier('{1AC14E77-02E7-4E5D-B744-2EB1AE5198B7}\WindowsPowerShell\v1.0\powershell.exe').Show(`$x)"
Invoke-Native powershell -NoProfile -Command $toast | Out-Null
exit 0
