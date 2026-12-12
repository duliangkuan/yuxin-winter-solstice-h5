param(
  [string]$LiveUrl = ""
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $root

function Assert-True($cond, $msg) {
  if (-not $cond) {
    Write-Error "FAIL: $msg"
    exit 1
  }
  Write-Output "PASS: $msg"
}

Write-Output "=== 1. Local Static & Zero-External-Dependency Gate ==="
$html = Get-Content "$root\index.html" -Raw -Encoding UTF8
$css  = Get-Content "$root\style.css" -Raw -Encoding UTF8
$js   = Get-Content "$root\app.js" -Raw -Encoding UTF8

# Check zero external HTTP(S) URLs (exclude W3C SVG namespace if any)
$extMatches = @($html, $css, $js) | Select-String -Pattern "https?://(?!www\.w3\.org|yuxin-winter-solstice-ow2yx71jjei\.qoder\.zone)" -AllMatches
Assert-True ($null -eq $extMatches -or $extMatches.Count -eq 0) "Zero external HTTP(S) dependencies in HTML/CSS/JS"

# Check required copy and default-on music config
Assert-True ($html -match "首都师范大学附属育新学校") "Cover school name updated to 首都师范大学附属育新学校"
Assert-True ($html -match 'class="music-btn is-playing"' -and $html -match 'aria-pressed="true"') "Music button defaults to active/playing state in HTML"
Assert-True ($html -match '<audio[^>]+autoplay[^>]+loop') "Audio element has native autoplay and loop attributes"
Assert-True (-not ($css -match "overflow-x\s*:\s*hidden")) "No overflow-x: hidden on html/body"
Assert-True (-not ($js -match "unlockAudioOnce")) "No stale unlockAudioOnce references in app.js"
cmd /c "node --check `"$root\app.js`" 2>&1" | Out-Null
Assert-True ($LASTEXITCODE -eq 0) "app.js passes Node syntax check"

# Check required local files
$requiredFiles = @("index.html", "style.css", "app.js", "vercel.json", "assets\bg-main.jpg", "assets\bg-schedule.jpg", "assets\bgm.mp3", "assets\share-cover.jpg", "assets\art-title.woff2", "assets\zen-maru-regular.woff2", "assets\zen-maru-medium.woff2")
foreach ($f in $requiredFiles) {
  $p = Join-Path $root $f
  Assert-True ((Test-Path $p) -and ((Get-Item $p).Length -gt 100)) "File exists and non-empty: $f"
}

Write-Output "=== 2. Audio Loudness & Duration Gate ==="
$volOut = (cmd /c "ffmpeg -i `"$root\assets\bgm.mp3`" -af volumedetect -f null NUL 2>&1" | Out-String)
if ($volOut -match "max_volume:\s*([-\d\.]+)\s*dB") {
  $maxDb = [double]$Matches[1]
  Assert-True ($maxDb -gt -12.0) "Local bgm.mp3 is audible (max_volume = $maxDb dB > -12 dB)"
} else {
  Assert-True $false "Could not parse max_volume from bgm.mp3"
}

if ($LiveUrl -ne "") {
  Write-Output "=== 3. Direct China Connectivity & Live Update Gate ($LiveUrl) ==="
  $base = $LiveUrl.TrimEnd("/")

  # Direct connect without proxy for HTML + headers
  $hdrFile = Join-Path $env:TEMP "h5_verify_headers.txt"
  $bodyFile = Join-Path $env:TEMP "h5_verify_index.html"
  $code = curl.exe --noproxy "*" -s -D $hdrFile -o $bodyFile -w "%{http_code}" --max-time 12 "$base/"
  Assert-True ($code -eq "200") "Direct China connect (no proxy) to $base/ returned HTTP $code"

  $headers = Get-Content $hdrFile -Raw
  Assert-True ($headers -match "(?i)cache-control:.*no-cache") "HTML response has no-cache header for instant updates"

  $liveHtml = Get-Content $bodyFile -Raw -Encoding UTF8
  Assert-True (-not ($liveHtml -match "googleapis|gstatic")) "Live HTML has zero blocked Google Fonts links"
  Assert-True ($liveHtml -match "v=20261212h") "Live HTML matches latest build version v=20261212h"

  # Direct connect check for all static assets
  $assets = @(
    "style.css?v=20261212h",
    "app.js?v=20261212a",
    "assets/bg-main.jpg?v=20261212a",
    "assets/bg-schedule.jpg?v=20261212a",
    "assets/bgm.mp3?v=20261212a",
    "assets/share-cover.jpg?v=20261212h",
    "assets/qrcode-yuxin.png?v=20261212g",
    "assets/invitation-qrcode-card.png",
    "assets/art-title.woff2?v=20261212e",
    "assets/zen-maru-regular.woff2?v=20261212c",
    "assets/zen-maru-medium.woff2?v=20261212c"
  )
  foreach ($a in $assets) {
    $acode = curl.exe --noproxy "*" -s -o NUL -w "%{http_code}" --max-time 15 "$base/$a"
    Assert-True ($acode -eq "200") "Direct China connect asset $a returned HTTP $acode"
  }

  # Download live BGM via direct connection and verify hash matches local audible file
  $liveBgm = Join-Path $env:TEMP "h5_verify_bgm.mp3"
  curl.exe --noproxy "*" -s -o $liveBgm --max-time 20 "$base/assets/bgm.mp3?v=20261212a"
  $localHash = (Get-FileHash "$root\assets\bgm.mp3" -Algorithm SHA256).Hash
  $liveHash  = (Get-FileHash $liveBgm -Algorithm SHA256).Hash
  Assert-True ($localHash -eq $liveHash) "Live bgm.mp3 SHA256 matches local verified Faye Wong chorus"
}

Write-Output "=== ALL GATES PASSED ==="
