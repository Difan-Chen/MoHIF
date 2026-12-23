$ErrorActionPreference = 'Stop'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$base = 'MoHIF_dataset_20261219_rev.zip'
$expected = 'F230259843BFFBC43310057D0982FB96E77DD2AB1956AA44F862D2440CD8BFB2'
$parts = @(Get-ChildItem -LiteralPath $here -Filter "$base.*" | Where-Object { $_.Name -match '\.\d{3}$' } | Sort-Object Name)
if ($parts.Count -ne 13) { throw "Need all 13 volume parts in this folder; found $($parts.Count)." }
$out = Join-Path $here $base
$fs = [System.IO.File]::Open($out, [System.IO.FileMode]::Create)
try {
    foreach ($p in $parts) {
        $in = [System.IO.File]::OpenRead($p.FullName)
        try { $in.CopyTo($fs) } finally { $in.Dispose() }
    }
} finally { $fs.Dispose() }
$hash = (Get-FileHash -LiteralPath $out -Algorithm SHA256).Hash
if ($hash -ne $expected) {
    Write-Host "SHA-256: $hash"
    throw 'Checksum mismatch. Please download all parts again.'
}
Write-Host "OK. Reassembled zip verified: $out"
Write-Host "Now extract that zip to get the folder MoHIF_... (dataset)."
