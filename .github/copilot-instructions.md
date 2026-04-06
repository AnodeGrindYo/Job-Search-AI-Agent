# Copilot Workspace Instructions — FastJobCrawler

## Active Implementation Plan

There is an active multi-step implementation plan in `tracking/items/INIT-0061-llm-source-discovery.md`.

**At the start of every conversation involving implementation work:**
1. Read the file `tracking/items/INIT-0061-llm-source-discovery.md`
2. Check which sub-items (0061a–0061h) are marked DONE vs PLANNED vs IN PROGRESS
3. Resume from the first non-completed sub-item
4. Do NOT re-implement completed items unless explicitly asked

## Tracking Convention

- All tracking items live in `tracking/items/INIT-XXXX-*.md`
- Update the status field in the tracking file after completing each sub-item
- Commit after each completed sub-item

## Project Quick Reference

- **Branch convention**: feature/* or fix/* branches, never commit to main
- **Validation**: `python dev.py validate` before claiming done
- **Tests**: unittest only (no pytest), run with `python dev.py test`
- **LLM client**: `src/app/llm/ollama_client.py` → `generate(prompt, model="qwen3:8b")`
- **Source discovery**: `src/app/sources/discovery.py`, `harvest.py`, `expand_registry.py`
- **Full rules**: See `AGENTS.md` at repo root
