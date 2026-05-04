$path = "c:\PERSO\FASTJOBCRAWLER\tracking\items\EVO-MASTER.md"
$content = Get-Content $path -Encoding Unicode -Raw
$old = "| INIT-0099 | Manual send endpoint POST /applications/:id/send + 11 tests | moteur | DONE | feature/init-0042-universal-onboarding | 857f0d0 |"
$new = $old + "`r`n| INIT-0100 | Wire followup_dispatch + response_detection into autopilot cycle | moteur | DONE | feature/init-0042-universal-onboarding | 4a8227c |"
if ($content.Contains($old)) {
    $content = $content.Replace($old, $new)
    Set-Content $path -Encoding Unicode -Value $content -NoNewline
    Write-Host "Updated."
} else {
    Write-Host "Pattern not found."
    Get-Content $path -Encoding Unicode | Select-String "INIT-009"
}
