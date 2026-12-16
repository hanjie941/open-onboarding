export type DropReason = "quote_not_in_source" | "unknown_source" | "instruction_span" | "duplicate_field";

export type ProposedField = {
  field_id: string;
  name: string;
  value: string;
  source_quote: string;
  source_location: string;
};

export type Flag = {
  flag_id: string;
  severity: "block" | "review";
  code: string;
  message: string;
  field_id: string | null;
  source_quote: string;
  source_location: string;
};

export type Draft = {
  fields: ProposedField[];
  dropped_fields: { field: ProposedField; reason: DropReason }[];
  flags: Flag[];
  dropped_flags: { flag: Flag; reason: DropReason }[];
};

export type Decision = {
  field_id: string;
  action: "approve" | "edit" | "reject";
  edited_value: string | null;
  note: string;
};

export type Approval = {
  actor_role: "ops" | "merchant";
  actor_id: string;
  decisions: Decision[];
  flag_resolutions: Record<string, "pending" | "withdrawn">;
  confirmed: boolean;
  at: string;
};

export type ToolLogEntry = { tool: string; detail: string };

export type RunState = {
  display_name: string;
  merchant_type: string;
  contact_name: string;
  stage: string;
  draft: Draft;
  effective_fields: {
    field_id: string;
    name: string;
    value: string;
    original_value: string;
    source_quote: string;
    source_location: string;
    ops_action: string | null;
    merchant_action: string | null;
    rejected: boolean;
  }[];
  missing_items: string[];
  chase_message: string | null;
  needs_chase: boolean;
  in_ops_queue: boolean;
  ops_approval: Approval | null;
  merchant_approval: Approval | null;
  published: boolean;
  publish_blockers: string[];
  publish_error: string | null;
  tool_log: ToolLogEntry[];
};

export type SourceDocument = {
  doc_id: string;
  kind: "pdf_text" | "whatsapp" | "photo_note";
  filename: string;
  text: string;
};

export type MerchantRun = {
  viewers: { ops: string; merchant: string };
  packet: {
    merchant_id: string;
    merchant_type: "tours" | "food_and_beverage";
    display_name: string;
    contact_name: string;
    documents: SourceDocument[];
  };
  proposals: ProposedField[];
  pipeline: RunState;
  final: RunState;
};

export type Fixture = {
  marketplace: string;
  fictional: boolean;
  note: string;
  users: { name: string; role: string }[];
  merchants: MerchantRun[];
};

export type Focus = { quote: string; location: string };
