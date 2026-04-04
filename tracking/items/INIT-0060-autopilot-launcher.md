# INIT-0060: Autopilot launcher scripts

- **Status:** done
- **Scope:** Add user-facing scripts for Google Sheets setup and autopilot launch
- **Branch:** `feature/init-0060-autopilot-launcher`

## Files added

- `scripts/setup_google_sheets.py` – Creates the Google Spreadsheet with pre-built worksheets, prints ID/URL
- `scripts/run_autopilot.ps1` – PowerShell launcher for continuous autopilot mode with budget controls

## Verification

- Scripts are standalone and importable
- No test changes needed (scripts are user entry points, not library code)

## Notes

- Google Cloud project must have Sheets API + Drive API enabled
- Spreadsheet ID passed via `--spreadsheet-id` or `$env:FASTJOBCRAWLER_SPREADSHEET_ID`
