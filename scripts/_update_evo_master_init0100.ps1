$path = "c:\PERSO\FASTJOBCRAWLER\tracking\items\EVO-MASTER.md"
$content = Get-Content $path -Encoding Unicode -Raw
$lineEnding = "`r`n"

# Update "Dernier item complete" line
$oldDernier = "- Dernier item complete : INIT-0099 DONE (POST /applications/:id/send endpoint + 11 tests, moteur manuel amorce)"
$newDernier = "- Dernier item complete : INIT-0100 DONE (followup_dispatch + response_detection wires dans autopilot cycle, 13 steps / 14 step names, 8 tests)"
if ($content.Contains($oldDernier)) {
    $content = $content.Replace($oldDernier, $newDernier)
    Write-Host "Updated: Dernier item"
} else { Write-Host "NOT FOUND: Dernier item" }

# Update "Item en cours" line
$oldItem = "- Item en cours (PRIORITE MOTEUR) : aucun - chaine EVO-0025/EVO-0026/EVO-0027 + INIT-0099 fermee localement"
$newItem = "- Item en cours (PRIORITE MOTEUR) : aucun - chaine EVO-0025/EVO-0026/EVO-0027 + INIT-0099/INIT-0100 fermes"
if ($content.Contains($oldItem)) {
    $content = $content.Replace($oldItem, $newItem)
    Write-Host "Updated: Item en cours"
} else { Write-Host "NOT FOUND: Item en cours" }

# Update "Tests" line
$oldTests = "- Tests : python dev.py validate vert (2184 tests OK + UI bundle build OK + smoke check OK - INIT-0099)"
$newTests = "- Tests : python dev.py validate vert (2192 tests OK + UI bundle build OK + smoke check OK - INIT-0100)"
if ($content.Contains($oldTests)) {
    $content = $content.Replace($oldTests, $newTests)
    Write-Host "Updated: Tests"
} else { Write-Host "NOT FOUND: Tests" }

# Append INIT-0100 validation note after INIT-0099 note
$oldNote = "- 2026-05-03 INIT-0099 send endpoint: POST /api/v1/applications/{id}/send added; _build_smtp_transport_from_environment() helper; 200/404/409/422/502/503 status mapping; dry_run support; 11 tests in test_server_applications_send.py; python dev.py validate: 2184 tests OK + UI build OK + smoke OK; commit 857f0d0"
$newNote = $oldNote + $lineEnding + "- 2026-05-03 INIT-0100 autopilot wiring: _run_step_followup_dispatch + _run_step_response_detection added to continuous.py; _CYCLE_STEP_NAMES=13 / _STEP_NAMES=14; CycleBudget.max_followup_dispatches; 8 new tests in test_workflow_followup_dispatch.py; test_workflow_autopilot.py + test_workflow_run_continuously.py updated; python dev.py validate: 2192 tests OK + UI build OK + smoke OK; commit 4a8227c"
if ($content.Contains($oldNote)) {
    $content = $content.Replace($oldNote, $newNote)
    Write-Host "Updated: INIT-0100 validation note"
} else { Write-Host "NOT FOUND: validation note" }

Set-Content $path -Encoding Unicode -Value $content -NoNewline
Write-Host "All done."
