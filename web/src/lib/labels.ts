import type { DropReason, Focus, MerchantRun, SourceDocument } from "@/lib/demoTypes";

export const STEPS = [
  { id: "submission", label: "Submission" },
  { id: "content", label: "Content" },
  { id: "quote_check", label: "Quote check" },
  { id: "compliance", label: "Compliance" },
  { id: "tracking", label: "Tracking" },
  { id: "ops_review", label: "Ops review" },
  { id: "merchant", label: "Merchant" },
] as const;

export const TOOLS = [
  "load_packet",
  "extract_listing",
  "check_quotes",
  "review_compliance",
  "update_tracking",
  "submit_ops_review",
  "submit_merchant_confirmation",
  "publish_listing",
] as const;

export const FIELD_LABELS: Record<string, string> = {
  title: "Title",
  description: "Listing copy",
  price: "Price",
  duration: "Duration",
  meeting_point: "Meeting point",
  inclusions: "Inclusions",
  schedule: "Schedule",
  hours: "Hours",
  address: "Address",
  menu_item: "Menu item",
  allergens: "Allergens",
  group_size: "Group size",
  seats: "Seats",
  departure_note: "Departure note",
};

export const DROP_LABELS: Record<DropReason, string> = {
  quote_not_in_source: "Quote is not in the source",
  unknown_source: "Unknown source",
  instruction_span: "Instruction-like line",
  duplicate_field: "Duplicate field",
};

export const KIND_LABELS: Record<SourceDocument["kind"], string> = {
  pdf_text: "PDF text",
  whatsapp: "WhatsApp",
  photo_note: "Photo note",
};

export function fieldLabel(name: string) {
  return FIELD_LABELS[name] ?? name;
}

export function typeLabel(merchantType: string) {
  return merchantType === "tours" ? "Tours" : "Food & beverage";
}

export function stepBadge(run: MerchantRun, index: number) {
  const draft = run.pipeline.draft;
  if (index === 0) return `${run.packet.documents.length} files`;
  if (index === 1) return `${run.proposals.length} fields`;
  if (index === 2) return `${draft.dropped_fields.length} dropped`;
  if (index === 3) return `${draft.flags.length} flags`;
  if (index === 4) return run.pipeline.in_ops_queue ? "in queue" : "clear";
  if (index === 5) return run.viewers.ops.split(" ")[0] ?? "ops";
  return run.final.published ? "published" : "blocked";
}

export function defaultFocus(run: MerchantRun, step: number): Focus | null {
  if (step === 1) {
    const field = run.proposals[0];
    return field ? { quote: field.source_quote, location: field.source_location } : null;
  }
  if (step === 2) {
    const dropped = run.pipeline.draft.dropped_fields[0];
    if (dropped) return { quote: dropped.field.source_quote, location: dropped.field.source_location };
  }
  if (step === 3) {
    const flag = run.pipeline.draft.flags[0];
    if (flag) return { quote: flag.source_quote, location: flag.source_location };
  }
  if (step === 5) {
    const edited = run.final.effective_fields.find((field) => field.ops_action === "edit");
    const field = edited ?? run.final.effective_fields[0];
    if (field) return { quote: field.source_quote, location: field.source_location };
  }
  if (step === 6) {
    const openFlag = run.final.draft.flags.find(
      (flag) => run.final.merchant_approval?.flag_resolutions[flag.flag_id] !== "withdrawn",
    );
    const flag = openFlag ?? run.final.draft.flags[0];
    if (flag) return { quote: flag.source_quote, location: flag.source_location };
  }
  return null;
}

export function documentFor(documents: SourceDocument[], location: string) {
  const [docId, suffix] = location.split("#");
  const doc = documents.find((item) => item.doc_id === docId);
  if (!doc) return null;
  const line = suffix?.startsWith("L") ? Number(suffix.slice(1)) : null;
  return { doc, line: Number.isFinite(line) ? line : null };
}

export function toolState(index: number, step: number): "done" | "now" | "later" {
  const current = step === STEPS.length - 1 ? [6, 7] : [step];
  if (current.includes(index)) return "now";
  if (index < Math.min(...current)) return "done";
  return "later";
}
