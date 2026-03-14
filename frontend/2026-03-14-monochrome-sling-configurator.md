# Monochrome Sling Configurator SPA Implementation Plan

> **For agentic workers:** REQUIRED: Use superpowers:subagent-driven-development (if subagents available) or superpowers:executing-plans to implement this plan. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a production-ready React SPA with strict monochrome styling that accepts structured or free-text sling specs, posts to `/api/configure`, and renders SWL, spec label, BOM components, and inline SVG drawings.

**Architecture:** Frontend (`React + shadcn/ui + Tailwind`) handles input modes, request lifecycle, and rendering. Backend (`FastAPI`) handles normalization, deterministic SWL/spec computation, component generation (components feature), and SVG generation. A typed API contract is mirrored in frontend and backend models.

**Tech Stack:** React + TypeScript + Vite, shadcn/ui, Tailwind CSS, FastAPI + Pydantic, Vitest/RTL, pytest, Playwright.

---

## Summary
- Deliver one-page configurator with two input tabs: `Structured` and `Free Text`.
- Enforce strict visual system: black/white/grays only, monospace everywhere, zero border-radius, bottom-rule inputs, uppercase 10px labels, 11px body text.
- Implement `POST /api/configure` with deterministic response:
  - `components[]` (`name`, `spec`, `qty`)
  - `swl`
  - `spec_label`
  - `component_svg`
  - `assembly_svg`
- No placeholder output data in production runtime.

## Key Implementation Changes
- Backend in `backend/` root:
  - `backend/main.py` FastAPI entrypoint
  - `backend/models.py`, `backend/parser.py`, `backend/calculator.py`, `backend/components.py`, `backend/svg.py`
  - `backend/tests/test_backend.py`
- Frontend in `frontend/`:
  - Tabbed input panel with all optional structured fields + free-text textarea
  - `Generate` request flow to `/api/configure`
  - Loading bar + output rendering (SWL badge, spec card, component list, SVG panels)
  - Strict monochrome global styles

## Test Plan
- Backend: schema validation, parser defaults, SWL/spec, components, SVG validity, `/api/configure` contract.
- Frontend: render smoke, style guard, mode switching, request flow, output rendering.
- E2E: structured + free-text generation flow with no placeholder output.

## Assumptions
- FastAPI selected over Convex.
- Existing `backend/feature components` is legacy and untouched.
- New production API lives in backend root.
