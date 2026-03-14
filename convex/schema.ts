import { defineSchema, defineTable } from "convex/server";
import { v } from "convex/values";

export default defineSchema({
  rigging_requests: defineTable({
    request_hash: v.string(),
    idempotency_key: v.string(),
    status: v.union(v.literal("pending"), v.literal("completed"), v.literal("failed")),
    description: v.string(),
    sling_count: v.number(),
    strict_mode: v.boolean(),
    lifting_profile: v.string(),
    engine_version: v.string(),
    rule_engine_version: v.string(),
    catalog_version: v.string(),
    standards_revision: v.string(),
    calculation_profile: v.string(),
    created_at_ms: v.number(),
    updated_at_ms: v.number(),
    error: v.optional(v.string()),
  })
    .index("by_hash", ["request_hash"])
    .index("by_status", ["status"])
    .index("by_created", ["created_at_ms"]),

  rigging_results: defineTable({
    request_id: v.id("rigging_requests"),
    request_hash: v.string(),
    risk_level: v.string(),
    payload: v.any(),
    created_at_ms: v.number(),
  })
    .index("by_request_id", ["request_id"])
    .index("by_hash", ["request_hash"]),

  rigging_components: defineTable({
    request_id: v.id("rigging_requests"),
    component_id: v.string(),
    component_type: v.string(),
    role: v.string(),
    spec: v.string(),
    unit: v.string(),
    per_sling: v.number(),
    total_required: v.number(),
    selected_wll: v.optional(v.number()),
  }).index("by_request_id", ["request_id"]),

  rigging_failures: defineTable({
    request_id: v.id("rigging_requests"),
    failure_type: v.string(),
    failed_component: v.string(),
    equation_reference: v.string(),
    engineering_reason: v.string(),
    recommended_fix: v.string(),
  }).index("by_request_id", ["request_id"]),

  rule_audit: defineTable({
    request_id: v.id("rigging_requests"),
    request_hash: v.string(),
    rule_engine_version: v.string(),
    catalog_version: v.string(),
    standards_revision: v.string(),
    calculation_profile: v.string(),
    equations: v.any(),
    rejected_catalog_candidates: v.any(),
    contradictions: v.any(),
    metrics: v.any(),
    created_at_ms: v.number(),
  }).index("by_request_id", ["request_id"]),
});
