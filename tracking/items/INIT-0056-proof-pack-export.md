# INIT-0056: Proof-Pack Export Pipeline

## Status: done

## Scope

Create a single proof-oriented export command that assembles the strongest
possible truthful dossier from the existing database and exports multiple
files directly useful for job-search proof and operational follow-up.

### Deliverables
- `src/app/reporting/proof_pack.py` — proof-pack builder (reporting module)
- `src/app/cli/proof_pack_export.py` — CLI handler
- CLI registered as `reporting build-proof-pack` in main.py
- `tests/test_proof_pack.py` — comprehensive test suite

### Outputs produced
1. `master_tracker.csv` — full enriched tracker with evidence columns
2. `master_tracker.json` — same data in JSON
3. `applications_only.csv` — rows with actual applications
4. `proof_summary.json` — aggregate statistics and evidence counts
5. `prospects_ready_to_apply.csv` — actionable rows without applications

### Evidence columns added
- `evidence_source_count`
- `evidence_opening_count`
- `evidence_application_count`
- `evidence_company_intelligence_present`
- `proof_strength` (strong / medium / light)

### CLI shape
```
fastjobcrawler reporting build-proof-pack --output-dir DIR [filters]
```

### Verification
- [x] `python -m unittest tests.test_proof_pack -v` — 50 tests OK
- [x] `python dev.py test` — 1137 tests OK
- [x] `python dev.py validate` — 1137 tests OK

### Commits
- (pending)

### Follow-up
- Consider adding date-range filtering for time-bounded proof exports
- Consider adding per-source breakdown in summary
