# Monochrome Sling Configurator

Single-page sling configurator with React + shadcn/ui + Tailwind frontend and FastAPI backend.

## Frontend

- Path: `frontend`
- Start:
  - `cd frontend`
  - `npm install`
  - `npm run dev`
- Build:
  - `npm run build`
- Test:
  - `npm run test`

## Backend

- Path: `backend`
- Install:
  - `cd backend`
  - `pip install -r requirements.txt`
- Start:
- `uvicorn main:app --reload --host 127.0.0.1 --port 8080`
- Test:
  - `pytest -q`

## API Contract

### Legacy Compatibility

POST `/api/configure`

Request:
- Structured mode:
```json
{
  "mode": "structured",
  "structured": {
    "mass_te": 2.5,
    "legs": 2,
    "safety_factor": 7,
    "material_type": "WIRE ROPE SLING ASSY"
  }
}
```

- Free text mode:
```json
{
  "mode": "free_text",
  "free_text": "mass 3 te, legs 2, sf 8, dia 16 mm, iwrc, 6x36"
}
```

Response:
```json
{
  "components": [{ "name": "WIRE ROPE LEG", "spec": "16 MM UNGALVANIZED", "qty": 2 }],
  "swl": 0.75,
  "spec_label": "CHAIN_SLING | BRIDLE | EN 818-4, EN 1677",
  "component_svg": "",
  "assembly_svg": ""
}
```

### Engineering Endpoint (v2)

POST `/api/rigging/components`

Request:

```json
{
  "description": "4-leg chain sling EN 818-4, 10 mm Grade 80, leg length 3 m, WLL 5.6 t at 45 deg",
  "sling_count": 1,
  "strict_mode": true,
  "lifting_profile": "standard"
}
```

Response includes:

- version pinning (`engine_version`, `rule_engine_version`, `catalog_version`, `standards_revision`, `calculation_profile`)
- data layers (`input_spec`, `derived_values`, `validation_results`)
- engineering `components`, `equations`, `contradictions`, and `observability`

## Convex Integration

- Convex files are in `convex/schema.ts` and `convex/rigging.ts`.
- Required Convex env vars:
  - `RIGGING_ENGINE_URL`
  - `RIGGING_ENGINE_TOKEN`
  - `RIGGING_ENGINE_SIGNING_SECRET`

Suggested setup:

```bash
npx convex dev
npx convex env set RIGGING_ENGINE_URL http://127.0.0.1:8080
npx convex env set RIGGING_ENGINE_TOKEN your-token
npx convex env set RIGGING_ENGINE_SIGNING_SECRET your-secret
```

Runtime flow:

1. Call `submitRiggingRequest` mutation.
2. Convex schedules `runRiggingAnalysis` internal action.
3. Action calls FastAPI `/api/rigging/components`.
4. `storeRiggingResult` persists results, components, failures, and rule audit.
5. Client polls/subscribes with `getRiggingResult`.

## Monochrome Constraints

- Colors: only black, white, and gray tones.
- Typography: monospace only.
- Labels: uppercase, 10px.
- Body: 11px.
- Inputs: bottom-rule style.
- Radius: 0 everywhere.
- No placeholder output data shown in runtime output.
