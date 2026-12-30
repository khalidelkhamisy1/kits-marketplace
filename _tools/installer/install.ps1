param(
    [ValidateSet("claude", "codex", "antigravity")][string]$Tool = "claude",
    [switch]$Uninstall,
    [string]$Target = "",
    [switch]$NoPause
)
# Kits plugins installer for Claude Code, Codex and Antigravity. Made and Developed by Dr. Refaat and Dr. Khaled.
# Double-click install.bat (Claude Code), install-codex.bat (Codex) or install-antigravity.bat (Antigravity), or run:
#   powershell -ExecutionPolicy Bypass -File install.ps1 [-Tool claude|codex|antigravity] [-Uninstall]
# Copies the plugins to a fixed folder on this computer and adds them to the chosen tool through its own
# command line. Antigravity has no such step: it loads every plugin in its own plugins folder. Nothing is downloaded except Claude Code's CLI through npx, and only when it is not installed.
$ErrorActionPreference = "Stop"
try { [Console]::OutputEncoding = [System.Text.Encoding]::UTF8 } catch {}
$Market = "kits"
$Source = Join-Path $PSScriptRoot "marketplace"
# Each tool gets its own folder: Claude Code loads plugins in place, so removing one tool never breaks the other.
if (-not $Target) {
    if ($Tool -eq "codex") { $Target = Join-Path $env:LOCALAPPDATA "kits-marketplace-codex" }
    else { $Target = Join-Path $env:LOCALAPPDATA "kits-marketplace" }
}
$Name = @{ claude = "Claude Code"; codex = "Codex" }[$Tool]

function Say([string]$ar, [string]$en, [string]$color = "Gray") {
    Write-Host $ar -ForegroundColor $color
    Write-Host "  $en" -ForegroundColor DarkGray
}

function Stop-Here([int]$code) {
    if (-not $NoPause) { Write-Host ""; Read-Host "Enter = close / اضغط Enter للإغلاق" | Out-Null }
    exit $code
}

# Antigravity: one folder per kit in its plugins folder. Only folders whose mark holds
# their own name are replaced or removed: a renamed copy or a link is the user's.
if ($Tool -eq "antigravity") {
  try {
    $Source = Join-Path $PSScriptRoot "antigravity"
    $Mark = ".kits-marketplace"
    $config = Join-Path $env:USERPROFILE ".gemini\config"
    if (-not $PSBoundParameters.ContainsKey("Target")) {
        $Target = Join-Path $config "plugins"
        if (-not $Uninstall -and -not (Test-Path -LiteralPath $config)) {
            Say "Antigravity مش متسطّب على الجهاز ده، أو لسه ما اتفتحش ولا مرة." `
                "Antigravity is not installed on this computer, or was never opened." "Yellow"
            Say "سطّبه من هنا وافتحه مرة: https://antigravity.google ثم شغّل install-antigravity.bat تاني." `
                "Install it from https://antigravity.google, open it once, then run install-antigravity.bat again." "Yellow"
            Stop-Here 1
        }
    }
    if (-not $Uninstall -and -not (Test-Path -LiteralPath $Source)) {
        Say "الملفات ناقصة: فك الضغط عن الـ zip كله الأول، وبعدين شغّل الملف من جوه الفولدر." `
            "Files missing: extract the whole zip first, then run the installer from inside the folder." "Red"
        Stop-Here 1
    }
    $old = @()
    if (Test-Path -LiteralPath $Target) {
        $old = @(Get-ChildItem -LiteralPath $Target -Directory | Where-Object {
            $m = Join-Path $_.FullName $Mark
            -not ($_.Attributes -band [IO.FileAttributes]::ReparsePoint) -and (Test-Path -LiteralPath $m) -and
                "$(Get-Content -LiteralPath $m -Raw)".Trim() -eq $_.Name })
    }
    foreach ($d in $old) {
        # The mark goes last, so a removal that stops halfway can be run again.
        Get-ChildItem -LiteralPath $d.FullName -Force | Where-Object { $_.Name -ne $Mark } |
            ForEach-Object { Remove-Item -LiteralPath $_.FullName -Recurse -Force }
        Remove-Item -LiteralPath $d.FullName -Recurse -Force
    }
    if ($Uninstall) {
        Say "اتشال $($old.Count) plugin. اقفل Antigravity وافتحه تاني." "Removed $($old.Count) plugins. Close Antigravity and open it again." "Green"
        Stop-Here 0
    }
    New-Item -ItemType Directory -Force -Path $Target | Out-Null
    $kits = @(Get-ChildItem -LiteralPath $Source -Directory)
    $kept = @()
    foreach ($k in $kits) {
        $dest = Join-Path $Target $k.Name
        if (Test-Path -LiteralPath $dest) { $kept += $k.Name; continue }
        Write-Host "  - $($k.Name)"
        New-Item -ItemType Directory -Path $dest | Out-Null
        Copy-Item -LiteralPath (Join-Path $k.FullName $Mark) -Destination $dest
        Get-ChildItem -LiteralPath $k.FullName -Force | Where-Object { $_.Name -ne $Mark } |
            ForEach-Object { Copy-Item -LiteralPath $_.FullName -Destination $dest -Recurse }
    }
    Write-Host ""
    Say "اتسطّب $($kits.Count - $kept.Count) من $($kits.Count) plugin في Antigravity." `
        "Installed $($kits.Count - $kept.Count) of $($kits.Count) plugins in Antigravity." "Green"
    if ($kept.Count -gt 0) {
        Say "عندك plugin تاني بنفس الاسم، فما لمستوش: $($kept -join ', ')" `
            "You have another plugin with the same name, left alone: $($kept -join ', ')" "Yellow"
    }
    Say "اقفل Antigravity وافتحه تاني، وقول مثلاً: سطّبلي الـ harness kit في المشروع ده" `
        "Close Antigravity, open it again and say, for example: set up the harness kit in this project" "Green"
    Say "عشان تشيلهم: uninstall-antigravity.bat" "To remove them: uninstall-antigravity.bat" "Gray"
    if ($kept.Count -gt 0) { Stop-Here 1 } else { Stop-Here 0 }
  } catch {
    Say "وقف في النص: $($_.Exception.Message)" "It stopped halfway: $($_.Exception.Message)" "Red"
    Say "اقفل Antigravity وشغّل نفس الملف تاني." "Close Antigravity and run the same file again." "Yellow"
    Stop-Here 1
  }
}

# The tool's command line: Claude Code (installed, else a temporary copy through npx) or Codex (installed).
$Runner = $null
if ($Tool -eq "codex") {
    if (Get-Command codex -ErrorAction SilentlyContinue) { $Runner = @("codex") }
} elseif (Get-Command claude -ErrorAction SilentlyContinue) { $Runner = @("claude") }
elseif (Get-Command npx -ErrorAction SilentlyContinue) { $Runner = @("npx", "-y", "@anthropic-ai/claude-code@latest") }

function Invoke-Tool([string[]]$Arguments) {
    $exe = $Runner[0]
    $rest = @()
    if ($Runner.Count -gt 1) { $rest = $Runner[1..($Runner.Count - 1)] }
    # Windows PowerShell 5.1 turns a program's stderr lines into errors; with "Stop" one warning would end the
    # installer, so stderr is collected as plain text and only the exit code decides.
    $saved = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    try { $out = & $exe @($rest + $Arguments) 2>&1 | ForEach-Object { "$_" } | Out-String }
    finally { $ErrorActionPreference = $saved }
    return @{ Code = $LASTEXITCODE; Text = $out }
}

if (-not (Test-Path (Join-Path $Source ".claude-plugin\marketplace.json"))) {
    Say "الملفات ناقصة: فك الضغط عن الـ zip كله الأول، وبعدين شغّل الملف من جوه الفولدر." `
        "Files missing: extract the whole zip first, then run the installer from inside the folder." "Red"
    Stop-Here 1
}
$Plugins = (Get-Content (Join-Path $Source ".claude-plugin\marketplace.json") -Raw -Encoding UTF8 | ConvertFrom-Json).plugins |
    ForEach-Object { $_.name }
# A kit without a Codex manifest is built on Claude Code hooks.
if ($Tool -eq "codex") {
    $Plugins = @($Plugins | Where-Object { Test-Path -LiteralPath (Join-Path $Source "plugins\$_\.codex-plugin") })
}

if ($null -eq $Runner) {
    Say "$Name مش متسطّب على الجهاز ده." "$Name is not installed on this computer." "Yellow"
    if ($Tool -eq "codex") {
        Say "سطّبه من هنا: https://developers.openai.com/codex ثم شغّل install-codex.bat تاني." `
            "Install it from https://developers.openai.com/codex, then run install-codex.bat again." "Yellow"
    } else {
        Say "سطّبه من هنا: https://claude.com/claude-code ثم شغّل install.bat تاني، أو اكتب جوه Claude Code:" `
            "Install it from https://claude.com/claude-code and run install.bat again, or type in Claude Code:" "Yellow"
        Write-Host "  /plugin marketplace add $Target"
        Write-Host "  /plugin install harness-kit@$Market"
        if (-not $Uninstall) {
            if (Test-Path $Target) { Remove-Item -Recurse -Force $Target }
            Copy-Item -Recurse $Source $Target
        }
    }
    Stop-Here 1
}

# Is a marketplace named "kits" already registered from somewhere else (for example the authors' own folder)?
$list = (Invoke-Tool @("plugin", "marketplace", "list")).Text
$existing = $null
if ($Tool -eq "codex") { $m = [regex]::Match($list, "(?m)^\s*$Market[ \t]+(\S[^\r\n]*?)[ \t]*\r?$") }
else { $m = [regex]::Match($list, "(?ms)^\s*\W*\s*$Market\s*$\s*Source:\s*([^\r\n]+)") }
if ($m.Success) { $existing = $m.Groups[1].Value.Trim() }
$ours = $existing -and ($existing -like "*$Target*")
if ($existing -and -not $ours) {
    Say "فيه متجر اسمه $Market متسجّل في $Name من مكان تاني ($existing). مش هلمسه." `
        "A marketplace named $Market is already registered in $Name from another source ($existing). Leaving it alone." "Yellow"
    Stop-Here 1
}

$removeCmd = @{ claude = "uninstall"; codex = "remove" }[$Tool]
$addCmd = @{ claude = "install"; codex = "add" }[$Tool]

if ($Uninstall) {
    Say "بشيل الـ plugins من $Name ..." "Removing the plugins from $Name ..." "Cyan"
    foreach ($p in $Plugins) { Invoke-Tool @("plugin", $removeCmd, "$p@$Market") | Out-Null }
    if ($ours) { Invoke-Tool @("plugin", "marketplace", "remove", $Market) | Out-Null }
    if (Test-Path $Target) { Remove-Item -Recurse -Force $Target }
    Say "اتشالوا. افتح جلسة جديدة في $Name." "Removed. Start a new $Name session." "Green"
    Stop-Here 0
}

Say "بنسخ الـ plugins لـ $Target ..." "Copying the plugins to $Target ..." "Cyan"
if (Test-Path $Target) { Remove-Item -Recurse -Force $Target }
Copy-Item -Recurse $Source $Target

if ($ours -and $Tool -eq "claude") { $r = Invoke-Tool @("plugin", "marketplace", "update", $Market) }
elseif ($ours) { $r = @{ Code = 0; Text = "" } }
else { $r = Invoke-Tool @("plugin", "marketplace", "add", $Target) }
if ($r.Code -ne 0) {
    Say "ما قدرتش أضيف المتجر:" "Could not add the marketplace:" "Red"
    Write-Host $r.Text
    Stop-Here 1
}

$ok = 0
$failed = @()
foreach ($p in $Plugins) {
    Write-Host "  - $p"
    # Codex keeps its own copy of each plugin: remove the old copy first so a newer version replaces it.
    if ($Tool -eq "codex" -and $ours) { Invoke-Tool @("plugin", "remove", "$p@$Market") | Out-Null }
    $r = Invoke-Tool @("plugin", $addCmd, "$p@$Market")
    if ($r.Code -eq 0) { $ok++ } else { $failed += $p }
}

Write-Host ""
Say "اتسطّب $ok من $($Plugins.Count) plugin في $Name." "Installed $ok of $($Plugins.Count) plugins in $Name." "Green"
if ($failed.Count -gt 0) {
    Say "ما اتسطّبش: $($failed -join ', ')" "Not installed: $($failed -join ', ')" "Red"
}
if ($Tool -eq "codex") {
    Say "افتح جلسة جديدة في Codex، وقول مثلاً: سطّبلي الـ harness kit في المشروع ده" `
        "Start a new Codex session and say, for example: set up the harness kit in this project" "Green"
    Say "عشان تشيلهم: uninstall-codex.bat" "To remove them: uninstall-codex.bat" "Gray"
} else {
    Say "افتح جلسة جديدة في Claude Code، وجرّب مثلاً: /harness-kit:install" `
        "Start a new Claude Code session and try, for example: /harness-kit:install" "Green"
    Say "عشان تشيلهم: uninstall.bat" "To remove them: uninstall.bat" "Gray"
}
if ($failed.Count -gt 0) { Stop-Here 1 } else { Stop-Here 0 }
