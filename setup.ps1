# Cortex setup for Windows: Git and uv if missing, the Python environment, your settings file.
# Run in the Cortex folder:  powershell -ExecutionPolicy Bypass -File setup.ps1
# Safe to run again. It installs only what is missing, and never touches cortex.local.toml if it exists.
param([switch]$DryRun)   # -DryRun: say what it would do, change nothing

$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot

function Test-Tool($name) { [bool](Get-Command $name -ErrorAction SilentlyContinue) }
function Step($text) { Write-Host "`n== $text" -ForegroundColor Cyan }
function Install-WithWinget($id, $label) {
    if ($DryRun) { Write-Host "[dry run] winget install $id"; return }
    if (-not (Test-Tool winget)) { throw "winget is missing: install $label by hand, then run this again." }
    winget install --id $id -e --accept-package-agreements --accept-source-agreements
    # winget changes PATH for new shells only: refresh this one
    $env:Path = [Environment]::GetEnvironmentVariable('Path', 'Machine') + ';' + [Environment]::GetEnvironmentVariable('Path', 'User')
}

Step 'Git'
if (Test-Tool git) { Write-Host (git --version) } else { Install-WithWinget 'Git.Git' 'Git' }

Step 'uv'
if (Test-Tool uv) { Write-Host (uv --version) } else { Install-WithWinget 'astral-sh.uv' 'uv (https://docs.astral.sh/uv/)' }

Step 'Python environment'
if ($DryRun) { Write-Host '[dry run] uv sync --extra concept' }
elseif (Test-Tool uv) { uv sync --extra concept }
else { Write-Host 'uv is not on PATH yet: open a new PowerShell window and run this script again.' -ForegroundColor Yellow }

Step 'Your settings'
if (Test-Path 'cortex.local.toml') { Write-Host 'cortex.local.toml already exists; left alone.' }
elseif ($DryRun) { Write-Host '[dry run] copy cortex.example.toml to cortex.local.toml' }
else { Copy-Item 'cortex.example.toml' 'cortex.local.toml'; Write-Host 'Made cortex.local.toml. /cortex:setup asks for your team number and Onshape document.' }

Write-Host "`nNext: install Google Chrome and the Claude in Chrome extension if you have not, open this folder in the Claude desktop app's Code tab, add the Cortex plugin (README, 'Try it'), and type /cortex:setup." -ForegroundColor Green
