# FastJobCrawler - Evolution Plan

## Purpose

This folder contains the complete evolution study, architecture, and implementation
plan for transforming FastJobCrawler from a CLI+Sheets tool into a world-class
AI-driven job prospecting platform with real-time multi-device UI, full workflow
control, and autonomous intelligence.

## Document Index

| # | File | Contents |
|---|------|----------|
| 00 | [00_vision.md](00_vision.md) | Product vision, goals, and design principles |
| 01 | [01_current_state_audit.md](01_current_state_audit.md) | Audit of what exists today, strengths, gaps |
| 02 | [02_target_architecture.md](02_target_architecture.md) | Target architecture (backend API, UI, multi-device) |
| 03 | [03_ui_specification.md](03_ui_specification.md) | UI screens, interactions, real-time features |
| 04 | [04_api_layer.md](04_api_layer.md) | REST/WebSocket API specification |
| 05 | [05_implementation_roadmap.md](05_implementation_roadmap.md) | Phased implementation plan with tracking IDs |
| 06 | [06_tracking_protocol.md](06_tracking_protocol.md) | How to track progress across unlimited prompts |
| 07 | [07_execution_system.md](07_execution_system.md) | Persistent execution system for cross-chat continuity |
| 08 | [08_prompt_catalog.md](08_prompt_catalog.md) | Copy-ready prompts for bounded execution item by item |

## Governance

- Every implementation prompt must start by reading `06_tracking_protocol.md`
- Every execution prompt must also read `07_execution_system.md`
- Every implementation prompt must use `08_prompt_catalog.md` when applicable
- Every implementation prompt must check the current phase status in `tracking/items/`
- No phase may skip validation before proceeding to the next
- The agent stays local; only the UI layer is multi-device
