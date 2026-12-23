# Usage: powershell -NoProfile -ExecutionPolicy Bypass -File tests\run_tests.ps1 [-Daomai PATH]
# On-disk tests need tigr_win32; it is installed into a scratch project.
param([string]$Daomai = 'daomai')
$root = Split-Path $PSScriptRoot -Parent
$out = Join-Path ([IO.Path]::GetTempPath()) ('tigr-tests-' + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Force $out | Out-Null
$failed = 0
Push-Location $out
try {
    & $Daomai install tigr_fs-0.2.2
    & $Daomai install tigr_win32-0.2.2
    if ($LASTEXITCODE -ne 0) { Write-Host 'FAILED installing dependencies'; $failed++ }
    else {
        foreach ($name in @('test_brotli', 'test_files', 'test_encode')) {
            $exe = Join-Path $out "$name.exe"
            & $Daomai build (Join-Path $PSScriptRoot "$name.tg") --path $root --path $PSScriptRoot --path (Join-Path $out 'modules\tigr_fs') --path (Join-Path $out 'modules\tigr_win32') --target=windows -o $exe
            if ($LASTEXITCODE -ne 0) { Write-Host "FAILED $name (build)"; $failed++; continue }
            Push-Location $root
            try { & $exe; if ($LASTEXITCODE -ne 0) { Write-Host "FAILED $name (exit $LASTEXITCODE)"; $failed++ } }
            finally { Pop-Location }
        }
    }
} finally { Pop-Location }
Remove-Item -Recurse -Force $out
if ($failed -gt 0) { Write-Host "FAILED: $failed step(s)"; exit 1 }
Write-Host 'ALL TEST FILES PASSED'
exit 0