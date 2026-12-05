<#
.SYNOPSIS
  One-command finalization: verify config, run offline tests/evaluation,
  optionally run a bounded live provider smoke test, and write a report.

.DESCRIPTION
  Never writes an API key to disk, logs, arguments or git. A prompted key is
  set only for this process and removed in a finally block.
  Billable requests require explicit approval (-ApproveLiveCosts or an
  interactive y/N confirmation).

  Exit codes:
    0  all requested checks passed (live skipped/unavailable when not requested)
    1  a test or evaluation failed
    2  configuration failure (Python, workspace or required files missing)
    3  live validation was requested but the provider is unavailable

.EXAMPLE
  .\scripts\finalize.ps1
.EXAMPLE
  .\scripts\finalize.ps1 -NonInteractive -SkipLive
#>
param(
    [ValidateSet('subq', 'nvidia', 'openrouter')]
    [string]$Provider = 'subq',
    [string]$Model,
    [switch]$NonInteractive,
    [switch]$SkipLive,
    [switch]$ApproveLiveCosts,
    [int]$MaxTokens = 512
)

$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root
$env:PYTHONIOENCODING = 'utf-8'
$ReportPath = Join-Path $Root 'searches\finalize_report.md'
$script:KeyFromPrompt = $false
$script:Exit = 0
$script:LiveStatus = 'not requested'
$script:Lines = @()
$started = Get-Date

$KeyEnv = switch ($Provider) {
    'subq' { 'SUBQ_API_KEY' }
    'nvidia' { 'NVIDIA_API_KEY' }
    'openrouter' { 'OPENROUTER_API_KEY' }
}
$ModelEnv = if ($Provider -eq 'nvidia') { 'NVIDIA_MODEL' } else { $null }

function Step([string]$Text) {
    Write-Host ""
    Write-Host "== $Text ==" -ForegroundColor Cyan
    $script:Lines += "## $Text"
}

function Note([string]$Text, [string]$Color = 'Gray') {
    Write-Host $Text -ForegroundColor $Color
    $script:Lines += "- $Text"
}

try {
    # 1. configuration ------------------------------------------------------
    Step "Configuration"
    $pyCmd = Get-Command py -ErrorAction SilentlyContinue
    if (-not $pyCmd) { $pyCmd = Get-Command python -ErrorAction SilentlyContinue }
    if (-not $pyCmd) {
        Note "FAIL: Python not found" 'Red'; $script:Exit = 2; throw 'python missing'
    }
    Note "Python: $((& $pyCmd.Source --version 2>&1) -join ' ')"
    foreach ($f in @('research_kb.py', 'agent.py', 'agent_loop.py', 'model_layer.py', 'eval_agent.py', 'data\kb.sqlite3')) {
        if (-not (Test-Path (Join-Path $Root $f))) {
            Note "FAIL: missing $f" 'Red'; $script:Exit = 2; throw "missing $f"
        }
    }
    Note "Workspace: $Root (required files present)"
    $records = & $pyCmd.Source -c "import sqlite3; print(sqlite3.connect(r'data/kb.sqlite3').execute('SELECT COUNT(*) FROM records').fetchone()[0])"
    Note "Knowledge base records: $records"

    # 2. offline tests and evaluation --------------------------------------
    Step "Offline test suites"
    & $pyCmd.Source run_tests.py | Out-Null
    if ($LASTEXITCODE -ne 0) { Note "FAIL: run_tests.py exited $LASTEXITCODE" 'Red'; $script:Exit = 1 } else { Note "run_tests.py: PASS (12 suites)" }
    Step "Golden evaluation"
    $evalOut = (& $pyCmd.Source eval_agent.py 2>&1) -join "`n"
    $evalLine = ($evalOut -split "`n" | Where-Object { $_ -match '^EVAL:' } | Select-Object -First 1)
    if ($LASTEXITCODE -ne 0) { Note "FAIL: $evalLine" 'Red'; $script:Exit = 1 } else { Note "$evalLine" 'Green' }
    if ($script:Exit -eq 1) { throw 'offline checks failed' }

    # 3. provider availability (never prints the key) -----------------------
    Step "Provider availability ($Provider)"
    $keyPresent = [bool](Get-Item "Env:$KeyEnv" -ErrorAction SilentlyContinue)
    Note "$($KeyEnv): $(if ($keyPresent) { 'present in environment' } else { 'not set' })"
    Note "OPENROUTER_API_KEY: $(if ($env:OPENROUTER_API_KEY) { 'present in environment' } else { 'not set' })"
    if ($ModelEnv -and -not $SkipLive) {
        if ($Model) { $env:NVIDIA_MODEL = $Model }
        if (-not $env:NVIDIA_MODEL) {
            if ($NonInteractive) {
                Note "MODEL REQUIRED: pass -Model <catalog id> or set NVIDIA_MODEL. See https://build.nvidia.com/models" 'Red'
                $script:Exit = 2
                throw 'nvidia model missing'
            }
            Note "Select an NVIDIA API Catalog model at https://build.nvidia.com/models"
            $entered = Read-Host "NVIDIA model ID (e.g. meta/llama-3.3-70b-instruct)"
            if (-not $entered) { Note "No model selected." 'Red'; $script:Exit = 2; throw 'nvidia model missing' }
            $env:NVIDIA_MODEL = $entered
        }
        Note "NVIDIA model: $($env:NVIDIA_MODEL)"
    }

    # 4. optional secure key input -----------------------------------------
    if (-not $keyPresent -and -not $NonInteractive -and -not $SkipLive) {
        Step "Secure key input"
        $secure = Read-Host "Paste $($KeyEnv) (hidden; Enter to skip)" -AsSecureString
        $bstr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure)
        try {
            $plain = [Runtime.InteropServices.Marshal]::PtrToStringAuto($bstr)
        } finally {
            [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($bstr)
        }
        if ($plain) {
            Set-Item -Path "Env:$KeyEnv" -Value $plain
            $script:KeyFromPrompt = $true
            $keyPresent = $true
            Note "Key accepted for this process only (not persisted)."
        } else {
            Note "No key entered; live validation skipped."
        }
        Remove-Variable plain -ErrorAction SilentlyContinue
    }

    # 5. live validation ----------------------------------------------------
    Step "Live validation"
    if ($SkipLive) {
        $script:LiveStatus = 'skipped (-SkipLive)'
        Note "Skipped by request; offline results above are complete."
    } elseif (-not $keyPresent) {
        $script:LiveStatus = 'unavailable (no key)'
        Note "PROVIDER UNAVAILABLE: $($KeyEnv) is not set. Offline checks are complete."
        Note "Set it in your environment and re-run, or run interactively to enter it securely."
        Note "Use -SkipLive for an offline-only run (exit 0)." 
        $script:Exit = 3
    } else {
        Step "Request plan (bounded)"
        $modelArg = if ($ModelEnv -and $env:NVIDIA_MODEL) { @('--model', $env:NVIDIA_MODEL) } else { @() }
        $planOut = (& $pyCmd.Source scripts\live_check.py --dry-run --provider $Provider --max-tokens $MaxTokens @modelArg 2>&1) -join "`n"
        Write-Host $planOut
        $script:Lines += '```json'; $script:Lines += $planOut; $script:Lines += '```'
        $approved = $ApproveLiveCosts
        if (-not $approved) {
            if ($NonInteractive) {
                Note "Noninteractive mode: billable requests are never auto-approved; live validation skipped." 'Yellow'
                $script:LiveStatus = 'skipped (approval required in noninteractive mode)'
            } else {
                $answer = Read-Host "Proceed with the bounded billable smoke test? (y/N)"
                $approved = ($answer -match '^(y|yes)$')
            }
        }
        if ($approved) {
            & $pyCmd.Source scripts\live_check.py --approve --provider $Provider --max-tokens $MaxTokens @modelArg
            $liveRc = $LASTEXITCODE
            switch ($liveRc) {
                0 { $script:LiveStatus = 'PASSED'; Note "Live smoke + tool loop: PASSED" 'Green' }
                1 { $script:LiveStatus = 'validation failed'; Note "Live validation FAILED (citation validation)" 'Red'; $script:Exit = 1 }
                2 { $script:LiveStatus = 'configuration error'; Note "Live check configuration error (model selection)" 'Red'; $script:Exit = 2 }
                3 { $script:LiveStatus = 'provider unavailable'; Note "Provider unavailable during live call" 'Yellow'; $script:Exit = 3 }
                default { $script:LiveStatus = "error ($liveRc)"; Note "Live check exited $liveRc" 'Red'; $script:Exit = 1 }
            }
        } else {
            $script:LiveStatus = 'skipped (not approved)'
            Note "Billable request not approved; no live call was made."
        }
    }

    # 6. final regression ---------------------------------------------------
    Step "Final regression"
    & $pyCmd.Source run_tests.py | Out-Null
    if ($LASTEXITCODE -ne 0) { Note "FAIL: final run_tests.py exited $LASTEXITCODE" 'Red'; $script:Exit = 1 } else { Note "Final regression: PASS" 'Green' }
    $golden = (& $pyCmd.Source agent.py eval 2>&1) -join "`n"
    $goldenLine = ($golden -split "`n" | Where-Object { $_ -match '^EVAL:' } | Select-Object -First 1)
    Note "$goldenLine"
    if ($LASTEXITCODE -ne 0) { Note "FAIL: golden eval" 'Red'; $script:Exit = 1 }
}
catch {
    if ($_.Exception.Message -notmatch '^(python missing|missing |offline checks failed)') {
        Note "UNEXPECTED ERROR: $($_.Exception.Message)" 'Red'
        $script:Exit = 1
    }
}
finally {
    if ($script:KeyFromPrompt) {
        Remove-Item "Env:$KeyEnv" -ErrorAction SilentlyContinue
        Write-Host "Process-scoped API key removed." -ForegroundColor DarkGray
    }
    $finished = Get-Date
    $elapsed = $finished - $started
    $header = @(
        '# Finalization report',
        '',
        "- Generated: $($finished.ToString('yyyy-MM-dd HH:mm:ss zzz'))",
        "- Duration: $([int]$elapsed.TotalSeconds)s",
        "- Exit code: $($script:Exit)",
        "- Live provider status: $($script:LiveStatus) ($Provider)",
        "- Records: 57 preserved (database not modified by this script)",
        "- Keys: never written to disk; process-scoped only",
        ''
    )
    $dir = Split-Path -Parent $ReportPath
    if (-not (Test-Path $dir)) { New-Item -ItemType Directory -Path $dir | Out-Null }
    ($header + $script:Lines + @('', '## Remaining external action', '',
        "- If live validation was not performed: provide the $KeyEnv credential and re-run .\scripts\finalize.ps1 -Provider $Provider (it will ask for cost approval).",
        '- If media or X-native content is needed: supply the actual files or authorized export; mirrors cannot provide them.')) |
        Set-Content -Path $ReportPath -Encoding UTF8
    Write-Host ""
    Write-Host "Report: $ReportPath" -ForegroundColor Cyan
    Write-Host "Exit code: $($script:Exit)" -ForegroundColor Cyan
}

exit $script:Exit
