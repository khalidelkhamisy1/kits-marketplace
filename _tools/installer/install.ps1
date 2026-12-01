# Kits plugins installer for Claude Code. Made and Developed by Dr. Refaat and Dr. Khaled.
# Double-click install.bat, or run: powershell -ExecutionPolicy Bypass -File install.ps1 [-Uninstall]
# Copies the plugins to a fixed folder on this computer and adds them to Claude Code. Nothing is downloaded
# from the internet except Claude Code's own command-line tool, and only when it is not installed already.
param(
    [switch]$Uninstall,
    [string]$Target = (Join-Path $env:LOCALAPPDATA "kits-marketplace"),
    [switch]$NoPause
)
$ErrorActionPreference = "Stop"
try { [Console]::OutputEncoding = [System.Text.Encoding]::UTF8 } catch {}
$Market = "kits"
$Source = Join-Path $PSScriptRoot "marketplace"

function Say([string]$ar, [string]$en, [string]$color = "Gray") {
    Write-Host $ar -ForegroundColor $color
    Write-Host "  $en" -ForegroundColor DarkGray
}

function Stop-Here([int]$code) {
    if (-not $NoPause) { Write-Host ""; Read-Host "Enter = close / اضغط Enter للإغلاق" | Out-Null }
    exit $code
}

# Claude Code's command-line tool: the installed one, else a temporary copy through npx (needs Node.js).
$Runner = $null
if (Get-Command claude -ErrorAction SilentlyContinue) { $Runner = @("claude") }
elseif (Get-Command npx -ErrorAction SilentlyContinue) { $Runner = @("npx", "-y", "@anthropic-ai/claude-code@latest") }

function Invoke-Claude([string[]]$Arguments) {
    $exe = $Runner[0]
    $rest = @()
    if ($Runner.Count -gt 1) { $rest = $Runner[1..($Runner.Count - 1)] }
    $out = & $exe @($rest + $Arguments) 2>&1 | Out-String
    return @{ Code = $LASTEXITCODE; Text = $out }
}

if (-not (Test-Path (Join-Path $Source ".claude-plugin\marketplace.json"))) {
    Say "الملفات ناقصة: فك الضغط عن الـ zip كله الأول، وبعدين شغّل install.bat من جوه الفولدر." `
        "Files missing: extract the whole zip first, then run install.bat from inside the folder." "Red"
    Stop-Here 1
}
$Plugins = (Get-Content (Join-Path $Source ".claude-plugin\marketplace.json") -Raw -Encoding UTF8 | ConvertFrom-Json).plugins |
    ForEach-Object { $_.name }

if ($null -eq $Runner) {
    Say "Claude Code مش متسطّب على الجهاز ده (ولا Node.js)." "Claude Code (or Node.js) is not installed on this computer." "Yellow"
    Say "سطّبه من هنا: https://claude.com/claude-code ثم شغّل install.bat تاني." `
        "Install it from https://claude.com/claude-code, then run install.bat again." "Yellow"
    Say "أو افتح Claude Code واكتب الأمرين دول:" "Or open Claude Code and type these two commands:" "Yellow"
    Write-Host "  /plugin marketplace add $Target"
    Write-Host "  /plugin install harness-kit@$Market"
    if (-not $Uninstall) {
        if (Test-Path $Target) { Remove-Item -Recurse -Force $Target }
        Copy-Item -Recurse $Source $Target
        Say "نسخت الـ plugins لـ $Target عشان الأمرين يشتغلوا." "Copied the plugins to $Target for those commands." "Gray"
    }
    Stop-Here 1
}

# Is a marketplace named "kits" already registered from somewhere else (for example the authors' own folder)?
$list = (Invoke-Claude @("plugin", "marketplace", "list")).Text
$existing = $null
$m = [regex]::Match($list, "(?ms)^\s*\W*\s*$Market\s*$\s*Source:\s*([^\r\n]+)")
if ($m.Success) { $existing = $m.Groups[1].Value.Trim() }
$ours = $existing -and ($existing -like "*$Target*")
if ($existing -and -not $ours) {
    Say "فيه متجر اسمه $Market متسجّل من مكان تاني ($existing). مش هلمسه." `
        "A marketplace named $Market is already registered from another source ($existing). Leaving it alone." "Yellow"
    Stop-Here 1
}

if ($Uninstall) {
    Say "بشيل الـ plugins..." "Removing the plugins..." "Cyan"
    foreach ($p in $Plugins) { Invoke-Claude @("plugin", "uninstall", "$p@$Market") | Out-Null }
    if ($ours) { Invoke-Claude @("plugin", "marketplace", "remove", $Market) | Out-Null }
    if (Test-Path $Target) { Remove-Item -Recurse -Force $Target }
    Say "اتشالوا. افتح جلسة جديدة في Claude Code." "Removed. Start a new Claude Code session." "Green"
    Stop-Here 0
}

Say "بنسخ الـ plugins لـ $Target ..." "Copying the plugins to $Target ..." "Cyan"
if (Test-Path $Target) { Remove-Item -Recurse -Force $Target }
Copy-Item -Recurse $Source $Target

if ($ours) { $r = Invoke-Claude @("plugin", "marketplace", "update", $Market) }
else { $r = Invoke-Claude @("plugin", "marketplace", "add", $Target) }
if ($r.Code -ne 0) {
    Say "ما قدرتش أضيف المتجر:" "Could not add the marketplace:" "Red"
    Write-Host $r.Text
    Stop-Here 1
}

$ok = 0
$failed = @()
foreach ($p in $Plugins) {
    Write-Host "  - $p"
    $r = Invoke-Claude @("plugin", "install", "$p@$Market")
    if ($r.Code -eq 0) { $ok++ } else { $failed += $p }
}

Write-Host ""
Say "اتسطّب $ok من $($Plugins.Count) plugin." "Installed $ok of $($Plugins.Count) plugins." "Green"
if ($failed.Count -gt 0) {
    Say "ما اتسطّبش: $($failed -join ', ')" "Not installed: $($failed -join ', ')" "Red"
}
Say "افتح جلسة جديدة في Claude Code، وجرّب مثلاً: /harness-kit:install" `
    "Start a new Claude Code session and try, for example: /harness-kit:install" "Green"
Say "عشان تشيلهم: uninstall.bat" "To remove them: uninstall.bat" "Gray"
if ($failed.Count -gt 0) { Stop-Here 1 } else { Stop-Here 0 }
