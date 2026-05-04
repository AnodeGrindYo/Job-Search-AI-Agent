$path = "c:\PERSO\FASTJOBCRAWLER\tracking\items\EVO-MASTER.md"
$content = Get-Content $path -Encoding Unicode -Raw

$target = "| INIT-0100 | Wire followup_dispatch + response_detection into autopilot cycle | moteur | DONE | feature/init-0042-universal-onboarding | 4a8227c |"
$lineEnding = "`r`n"

# Remove all existing INIT-0100 rows first
$lines = $content -split $lineEnding
$lines = $lines | Where-Object { $_ -notmatch "^\| INIT-0100 \|" }
$content = $lines -join $lineEnding

# Now insert one INIT-0100 row after INIT-0099 table row
$init0099 = "| INIT-0099 | Manual send endpoint POST /applications/:id/send + 11 tests | moteur | DONE | feature/init-0042-universal-onboarding | 857f0d0 |"
if ($content.Contains($init0099)) {
    $content = $content.Replace($init0099, $init0099 + $lineEnding + $target)
    Set-Content $path -Encoding Unicode -Value $content -NoNewline
    Write-Host "Fixed."
} else {
    Write-Host "INIT-0099 row not found."
}
