import { v } from "convex/values";
import { internal } from "./_generated/api";
import {
  internalAction,
  internalMutation,
  internalQuery,
  mutation,
  query,
} from "./_generated/server";

const ENGINE_VERSION = "2.0.0";
const RULE_ENGINE_VERSION = "2.0.0";
const CATALOG_VERSION = "2026.03";
const STANDARDS_REVISION = "2026-Q1";
const CALCULATION_PROFILE = "dnv_conservative";

function stableHash(input: string) {
  let hash = 2166136261;
  for (let i = 0; i < input.length; i += 1) {
    hash ^= input.charCodeAt(i);
    hash +=
      (hash << 1) +
      (hash << 4) +
      (hash << 7) +
      (hash << 8) +
      (hash << 24);
  }
  return (hash >>> 0).toString(16);
}

function buildRequestHash(input: {
  description: string;
  sling_count: number;
  strict_mode: boolean;
  lifting_profile: string;
}) {
  const normalized = {
    description: input.description.trim().toLowerCase().replace(/\s+/g, " "),
    sling_count: input.sling_count,
    strict_mode: input.strict_mode,
    lifting_profile: input.lifting_profile,
    engine_version: ENGINE_VERSION,
    rule_engine_version: RULE_ENGINE_VERSION,
    catalog_version: CATALOG_VERSION,
    standards_revision: STANDARDS_REVISION,
    calculation_profile: CALCULATION_PROFILE,
  };
  return stableHash(JSON.stringify(normalized));
}

export const submitRiggingRequest = mutation({
  args: {
    description: v.string(),
    sling_count: v.optional(v.number()),
    strict_mode: v.optional(v.boolean()),
    lifting_profile: v.optional(v.string()),
    idempotency_key: v.optional(v.string()),
  },
  handler: async (ctx, args) => {
    const slingCount = args.sling_count ?? 1;
    const strictMode = args.strict_mode ?? true;
    const liftingProfile = args.lifting_profile ?? "standard";
    const idempotencyKey =
      args.idempotency_key ??
      stableHash(`${args.description}:${Date.now()}`);
    const requestHash = buildRequestHash({
      description: args.description,
      sling_count: slingCount,
      strict_mode: strictMode,
      lifting_profile: liftingProfile,
    });

    const cached = await ctx.db
      .query("rigging_results")
      .withIndex("by_hash", (q) => q.eq("request_hash", requestHash))
      .first();
    if (cached) {
      return { status: "cached", request_id: cached.request_id, result_id: cached._id };
    }

    const existing = await ctx.db
      .query("rigging_requests")
      .withIndex("by_hash", (q) => q.eq("request_hash", requestHash))
      .filter((q) => q.eq(q.field("status"), "pending"))
      .first();
    if (existing) {
      return { status: "in_progress", request_id: existing._id };
    }

    const now = Date.now();
    const requestId = await ctx.db.insert("rigging_requests", {
      request_hash: requestHash,
      idempotency_key: idempotencyKey,
      status: "pending",
      description: args.description,
      sling_count: slingCount,
      strict_mode: strictMode,
      lifting_profile: liftingProfile,
      engine_version: ENGINE_VERSION,
      rule_engine_version: RULE_ENGINE_VERSION,
      catalog_version: CATALOG_VERSION,
      standards_revision: STANDARDS_REVISION,
      calculation_profile: CALCULATION_PROFILE,
      created_at_ms: now,
      updated_at_ms: now,
    });

    await ctx.scheduler.runAfter(0, internal.rigging.runRiggingAnalysis, {
      request_id: requestId,
      idempotency_key: idempotencyKey,
    });
    return { status: "queued", request_id: requestId };
  },
});

export const runRiggingAnalysis = internalAction({
  args: {
    request_id: v.id("rigging_requests"),
    idempotency_key: v.string(),
  },
  handler: async (ctx, args) => {
    const request = await ctx.runQuery(internal.rigging.getRequestById, {
      request_id: args.request_id,
    });
    if (!request || request.status !== "pending") {
      return;
    }

    const engineUrl = process.env.RIGGING_ENGINE_URL;
    const engineToken = process.env.RIGGING_ENGINE_TOKEN;
    const signingSecret = process.env.RIGGING_ENGINE_SIGNING_SECRET;
    if (!engineUrl || !engineToken || !signingSecret) {
      await ctx.runMutation(internal.rigging.markRequestFailed, {
        request_id: args.request_id,
        error: "Missing RIGGING_ENGINE_URL/TOKEN/SIGNING_SECRET env vars",
      });
      return;
    }

    const body = JSON.stringify({
      description: request.description,
      sling_count: request.sling_count,
      strict_mode: request.strict_mode,
      lifting_profile: request.lifting_profile,
    });
    const signature = stableHash(`${signingSecret}:${body}`);

    const response = await fetch(`${engineUrl}/api/rigging/components`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${engineToken}`,
        "X-Rigging-Signature": signature,
      },
      body,
    });
    if (!response.ok) {
      await ctx.runMutation(internal.rigging.markRequestFailed, {
        request_id: args.request_id,
        error: `Engine HTTP ${response.status}`,
      });
      return;
    }

    const payload = await response.json();
    await ctx.runMutation(internal.rigging.storeRiggingResult, {
      request_id: args.request_id,
      request_hash: request.request_hash,
      payload,
    });
  },
});

export const storeRiggingResult = internalMutation({
  args: {
    request_id: v.id("rigging_requests"),
    request_hash: v.string(),
    payload: v.any(),
  },
  handler: async (ctx, args) => {
    const now = Date.now();
    await ctx.db.insert("rigging_results", {
      request_id: args.request_id,
      request_hash: args.request_hash,
      risk_level: args.payload?.validation_results?.risk_level ?? "INVALID",
      payload: args.payload,
      created_at_ms: now,
    });

    const components = args.payload?.components ?? [];
    for (const component of components) {
      await ctx.db.insert("rigging_components", {
        request_id: args.request_id,
        component_id: component.component_id,
        component_type: component.component_type,
        role: component.role,
        spec: component.spec,
        unit: component.unit,
        per_sling: component.per_sling,
        total_required: component.total_required,
        selected_wll: component.selected_wll ?? undefined,
      });
    }

    const failures = args.payload?.validation_results?.failures ?? [];
    for (const failure of failures) {
      await ctx.db.insert("rigging_failures", {
        request_id: args.request_id,
        failure_type: failure.failure_type,
        failed_component: failure.failed_component,
        equation_reference: failure.equation_reference,
        engineering_reason: failure.engineering_reason,
        recommended_fix: failure.recommended_fix,
      });
    }

    await ctx.db.insert("rule_audit", {
      request_id: args.request_id,
      request_hash: args.request_hash,
      rule_engine_version: args.payload?.rule_engine_version ?? "unknown",
      catalog_version: args.payload?.catalog_version ?? "unknown",
      standards_revision: args.payload?.standards_revision ?? "unknown",
      calculation_profile: args.payload?.calculation_profile ?? "unknown",
      equations: args.payload?.equations ?? [],
      rejected_catalog_candidates: args.payload?.rejected_catalog_candidates ?? [],
      contradictions: args.payload?.contradictions ?? [],
      metrics: args.payload?.observability ?? {},
      created_at_ms: now,
    });

    await ctx.db.patch(args.request_id, {
      status: "completed",
      updated_at_ms: now,
      error: undefined,
    });
  },
});

export const markRequestFailed = internalMutation({
  args: {
    request_id: v.id("rigging_requests"),
    error: v.string(),
  },
  handler: async (ctx, args) => {
    await ctx.db.patch(args.request_id, {
      status: "failed",
      updated_at_ms: Date.now(),
      error: args.error,
    });
  },
});

export const getRequestById = internalQuery({
  args: { request_id: v.id("rigging_requests") },
  handler: async (ctx, args) => ctx.db.get(args.request_id),
});

export const getRiggingResult = query({
  args: { request_id: v.id("rigging_requests") },
  handler: async (ctx, args) => {
    const request = await ctx.db.get(args.request_id);
    if (!request) {
      return null;
    }
    const result = await ctx.db
      .query("rigging_results")
      .withIndex("by_request_id", (q) => q.eq("request_id", args.request_id))
      .first();
    return { request, result };
  },
});

export const requestStatus = query({
  args: { request_hash: v.string() },
  handler: async (ctx, args) => {
    const request = await ctx.db
      .query("rigging_requests")
      .withIndex("by_hash", (q) => q.eq("request_hash", args.request_hash))
      .first();
    return request ?? null;
  },
});
