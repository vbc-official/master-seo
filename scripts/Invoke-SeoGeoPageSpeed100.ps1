<#
.SYNOPSIS
    Runs the complete 6/6 SEO & GEO Google PageSpeed 100/100 audit, auto-fix, artifact generation, and CWV budget pipeline.
.DESCRIPTION
    Zero-dependency PowerShell 5.1+ orchestrator for master-seo.
    Audits an input HTML page, auto-fixes all 6 pillars, generates robots.txt, sitemap.xml, llms.txt, llms-full.txt,
    nginx-pagespeed-100.conf, and _headers, inspects CWV asset budgets, and re-audits for 6/6 (100/100 Full).
.PARAMETER InputHtml
    Path to the unoptimized HTML file.
.PARAMETER ProfileJson
    Path to the site profile JSON file.
.PARAMETER OutDir
    Output directory for optimized HTML and generated SEO/GEO/server artifacts.
.PARAMETER PythonExe
    Path to Python 3.12 executable.
.PARAMETER LivePsiUrl
    Optional live URL to query Google PageSpeed Insights v5 API.
.EXAMPLE
    .\scripts\Invoke-SeoGeoPageSpeed100.ps1 -InputHtml .\templates\sample-unoptimized-page.html -ProfileJson .\templates\sample-site-profile.json -OutDir .\out-pagespeed-100
#>
[CmdletBinding()]
param(
    [string]$InputHtml = "",
    [string]$ProfileJson = "",
    [string]$OutDir = "",
    [string]$PythonExe = "C:\Users\DELL\AppData\Local\Programs\Python\Python312\python.exe",
    [string]$LivePsiUrl = "",
    [ValidateSet("mobile", "desktop", "both")]
    [string]$Strategy = "mobile"
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$RootDir = Split-Path -Parent $ScriptDir

if ([string]::IsNullOrWhiteSpace($InputHtml)) {
    $InputHtml = Join-Path $RootDir "templates\sample-unoptimized-page.html"
}
if ([string]::IsNullOrWhiteSpace($ProfileJson)) {
    $ProfileJson = Join-Path $RootDir "templates\sample-site-profile.json"
}
if ([string]::IsNullOrWhiteSpace($OutDir)) {
    $OutDir = Join-Path $RootDir "out-pagespeed-100"
}

if (-not (Test-Path $OutDir)) {
    New-Item -ItemType Directory -Path $OutDir -Force | Out-Null
}

$AuditorScript = Join-Path $ScriptDir "seo_geo_pagespeed_6x6_auditor.py"
$AutoFixScript = Join-Path $ScriptDir "html_pagespeed_100_autofixer.py"
$ArtifactsScript = Join-Path $ScriptDir "geo_artifacts_server_config_gen.ts"
$BudgetScript = Join-Path $ScriptDir "cwv_asset_budget_inspector.js"
$OptimizedHtml = Join-Path $OutDir "optimized.html"

Write-Host "[1/5] Running Initial 6/6 Audit (Before)..." -ForegroundColor Cyan
& $PythonExe $AuditorScript --input $InputHtml
if ($LASTEXITCODE -ne 0) { throw "Initial audit failed with exit code $LASTEXITCODE" }

Write-Host "`n[2/5] Auto-Fixing HTML across all 6 Pillars..." -ForegroundColor Cyan
& $PythonExe $AutoFixScript --input $InputHtml --profile $ProfileJson --output $OptimizedHtml
if ($LASTEXITCODE -ne 0) { throw "HTML auto-fixer failed with exit code $LASTEXITCODE" }

Write-Host "`n[3/5] Generating SEO/GEO & Server Config Artifacts..." -ForegroundColor Cyan
& node $ArtifactsScript --profile $ProfileJson --out-dir $OutDir
if ($LASTEXITCODE -ne 0) { throw "Artifacts generator failed with exit code $LASTEXITCODE" }

Write-Host "`n[4/5] Inspecting Core Web Vitals Asset Budgets..." -ForegroundColor Cyan
& node $BudgetScript --dir $OutDir
if ($LASTEXITCODE -ne 0) { throw "CWV budget inspector failed with exit code $LASTEXITCODE" }

Write-Host "`n[5/5] Running Final 6/6 Audit (After)..." -ForegroundColor Green
if ([string]::IsNullOrWhiteSpace($LivePsiUrl)) {
    & $PythonExe $AuditorScript --input $OptimizedHtml --check-dir $OutDir
} else {
    & $PythonExe $AuditorScript --input $OptimizedHtml --check-dir $OutDir --live-psi $LivePsiUrl --strategy $Strategy
}
if ($LASTEXITCODE -ne 0) { throw "Final audit failed with exit code $LASTEXITCODE" }
