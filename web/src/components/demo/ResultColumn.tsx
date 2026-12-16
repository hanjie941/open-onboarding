import type { Focus, MerchantRun } from "@/lib/demoTypes";
import { DROP_LABELS, fieldLabel, typeLabel } from "@/lib/labels";

const th = "border border-zinc-200 bg-indigo-50 px-3 py-2 text-left font-semibold text-zinc-900";
const td = "border border-zinc-200 px-3 py-2 align-top";

export function ResultColumn({
  run,
  runs,
  step,
  focus,
  onFocus,
}: {
  run: MerchantRun;
  runs: MerchantRun[];
  step: number;
  focus: Focus | null;
  onFocus: (focus: Focus) => void;
}) {
  return (
    <div className="min-w-0">
      {step === 0 && <Submission run={run} />}
      {step === 1 && <Content run={run} focus={focus} onFocus={onFocus} />}
      {step === 2 && <QuoteCheck run={run} focus={focus} onFocus={onFocus} />}
      {step === 3 && <Compliance run={run} focus={focus} onFocus={onFocus} />}
      {step === 4 && <Tracking run={run} runs={runs} />}
      {step === 5 && <OpsReview run={run} focus={focus} onFocus={onFocus} />}
      {step === 6 && <MerchantConfirm run={run} focus={focus} onFocus={onFocus} />}
    </div>
  );
}

function Submission({ run }: { run: MerchantRun }) {
  return (
    <section>
      <h2 className="text-lg font-semibold tracking-tight text-zinc-900">Packet from {run.packet.contact_name}</h2>
      <p className="mt-1 text-sm text-zinc-500">
        {run.packet.display_name} · {typeLabel(run.packet.merchant_type)}. Nothing has been drafted yet.
      </p>
      <div className="mt-5 overflow-x-auto">
        <table className="w-full border-collapse text-sm text-zinc-800">
          <caption className="sr-only">Files in the merchant packet</caption>
          <thead>
            <tr>
              <th className={th}>#</th>
              <th className={th}>File</th>
              <th className={th}>Kind</th>
              <th className={th}>Lines</th>
            </tr>
          </thead>
          <tbody>
            {run.packet.documents.map((doc, index) => (
              <tr key={doc.doc_id}>
                <td className={td}>{index + 1}</td>
                <td className={`${td} font-mono text-xs`}>{doc.filename}</td>
                <td className={td}>{doc.kind === "pdf_text" ? "PDF text" : doc.kind === "whatsapp" ? "WhatsApp" : "Photo note"}</td>
                <td className={td}>{doc.text.split("\n").length}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}

function Content({
  run,
  focus,
  onFocus,
}: {
  run: MerchantRun;
  focus: Focus | null;
  onFocus: (focus: Focus) => void;
}) {
  return (
    <section>
      <h2 className="text-lg font-semibold tracking-tight text-zinc-900">Content agent</h2>
      <p className="mt-1 text-sm text-zinc-500">
        English listing fields, each with a quote. The quote check has not run yet, so a bad quote is still in this
        table.
      </p>
      <FieldTable
        caption="Proposed listing fields"
        rows={run.proposals.map((field) => ({
          id: field.field_id,
          name: field.name,
          value: field.value,
          quote: field.source_quote,
          location: field.source_location,
          extra: "Unchecked",
        }))}
        focus={focus}
        onFocus={onFocus}
      />
    </section>
  );
}

function QuoteCheck({
  run,
  focus,
  onFocus,
}: {
  run: MerchantRun;
  focus: Focus | null;
  onFocus: (focus: Focus) => void;
}) {
  const draft = run.pipeline.draft;
  return (
    <section className="space-y-8">
      <div>
        <h2 className="text-lg font-semibold tracking-tight text-zinc-900">Quote check</h2>
        <p className="mt-1 text-sm text-zinc-500">
          The engine keeps a field only when the quote is an exact substring of the cited line. Dropped fields stay on
          the record.
        </p>
      </div>
      <div>
        <h3 className="text-base font-semibold text-zinc-900">Kept · {draft.fields.length}</h3>
        <FieldTable
          caption="Fields kept after the quote check"
          rows={draft.fields.map((field) => ({
            id: field.field_id,
            name: field.name,
            value: field.value,
            quote: field.source_quote,
            location: field.source_location,
            extra: "Kept",
          }))}
          focus={focus}
          onFocus={onFocus}
        />
      </div>
      <div>
        <h3 className="text-base font-semibold text-zinc-900">Dropped · {draft.dropped_fields.length}</h3>
        <div className="mt-3 overflow-x-auto">
          <table className="w-full border-collapse text-sm text-zinc-800">
            <caption className="sr-only">Fields dropped by the quote check</caption>
            <thead>
              <tr>
                <th className={th}>Field</th>
                <th className={th}>Value</th>
                <th className={th}>Reason</th>
                <th className={th}>Location</th>
              </tr>
            </thead>
            <tbody>
              {draft.dropped_fields.map((item) => (
                <tr key={item.field.field_id} className={focus?.location === item.field.source_location ? "bg-indigo-50/70" : undefined}>
                  <td className={td}>{fieldLabel(item.field.name)}</td>
                  <td className={td}>{item.field.value}</td>
                  <td className={td}>
                    <span className="font-bold text-red-700">{DROP_LABELS[item.reason]}</span>
                  </td>
                  <td className={td}>
                    <LocationButton
                      location={item.field.source_location}
                      onClick={() => onFocus({ quote: item.field.source_quote, location: item.field.source_location })}
                    />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </section>
  );
}

function Compliance({
  run,
  focus,
  onFocus,
}: {
  run: MerchantRun;
  focus: Focus | null;
  onFocus: (focus: Focus) => void;
}) {
  const flags = run.pipeline.draft.flags;
  return (
    <section>
      <h2 className="text-lg font-semibold tracking-tight text-zinc-900">Compliance agent</h2>
      <p className="mt-1 text-sm text-zinc-500">
        Synthetic Lantern Exchange rules. A flag is kept only when its quote matches the source exactly.
      </p>
      {flags.length === 0 ? (
        <p className="mt-5 rounded-xl border border-zinc-200 bg-white px-4 py-3 text-sm text-zinc-700">
          No policy flags on the kept fields.
        </p>
      ) : (
        <div className="mt-5 overflow-x-auto">
          <table className="w-full border-collapse text-sm text-zinc-800">
            <caption className="sr-only">Compliance flags</caption>
            <thead>
              <tr>
                <th className={th}>#</th>
                <th className={th}>Severity</th>
                <th className={th}>Issue</th>
                <th className={th}>Source quote</th>
                <th className={th}>Location</th>
              </tr>
            </thead>
            <tbody>
              {flags.map((flag, index) => (
                <tr key={flag.flag_id}>
                  <td className={td}>{index + 1}</td>
                  <td className={td}>
                    <span className={flag.severity === "block" ? "font-bold text-red-700" : "font-bold text-zinc-700"}>
                      {flag.severity === "block" ? "Block" : "Review"}
                    </span>
                  </td>
                  <td className={td}>{flag.message}</td>
                  <td className={td}>{flag.source_quote}</td>
                  <td className={td}>
                    <LocationButton
                      location={flag.source_location}
                      onClick={() => onFocus({ quote: flag.source_quote, location: flag.source_location })}
                    />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}

function Tracking({ run, runs }: { run: MerchantRun; runs: MerchantRun[] }) {
  return (
    <section>
      <h2 className="text-lg font-semibold tracking-tight text-zinc-900">Tracking agent</h2>
      <p className="mt-1 text-sm text-zinc-500">
        Missing items, a chase note, and the ops queue. The chase text is a template, so it cannot invent an offer.
      </p>
      <div className="mt-5 overflow-x-auto">
        <table className="w-full border-collapse text-sm text-zinc-800">
          <caption className="sr-only">Ops queue before human review</caption>
          <thead>
            <tr>
              <th className={th}>Merchant</th>
              <th className={th}>Type</th>
              <th className={th}>Open items</th>
              <th className={th}>Reviewer</th>
            </tr>
          </thead>
          <tbody>
            {runs.map((item) => (
              <tr key={item.packet.merchant_id} className={item.packet.merchant_id === run.packet.merchant_id ? "bg-indigo-50/60" : undefined}>
                <td className={td}>{item.packet.display_name}</td>
                <td className={td}>{typeLabel(item.packet.merchant_type)}</td>
                <td className={td}>{item.pipeline.missing_items.length}</td>
                <td className={td}>{item.viewers.ops}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <h3 className="mt-8 text-base font-semibold text-zinc-900">Chase note for {run.packet.contact_name}</h3>
      <pre className="mt-3 overflow-x-auto rounded-xl border border-zinc-200 bg-white p-4 font-sans text-sm leading-6 whitespace-pre-wrap text-zinc-800">
        {run.pipeline.chase_message}
      </pre>
    </section>
  );
}

function OpsReview({
  run,
  focus,
  onFocus,
}: {
  run: MerchantRun;
  focus: Focus | null;
  onFocus: (focus: Focus) => void;
}) {
  const approval = run.final.ops_approval;
  return (
    <section>
      <h2 className="text-lg font-semibold tracking-tight text-zinc-900">Ops review</h2>
      <p className="mt-1 text-sm text-zinc-500">
        {approval?.actor_id} · marketplace ops · {approval?.at}. Approve, edit, or reject each field. Ops cannot waive a
        block flag. This is the bundled decision, not a live edit.
      </p>
      <div className="mt-5 overflow-x-auto">
        <table className="w-full border-collapse text-sm text-zinc-800">
          <caption className="sr-only">Ops decisions for each field</caption>
          <thead>
            <tr>
              <th className={th}>#</th>
              <th className={th}>Field</th>
              <th className={th}>Value</th>
              <th className={th}>Decision</th>
              <th className={th}>Location</th>
            </tr>
          </thead>
          <tbody>
            {run.final.effective_fields.map((field, index) => {
              const decision = approval?.decisions.find((item) => item.field_id === field.field_id);
              const selected = focus?.quote === field.source_quote && focus.location === field.source_location;
              return (
                <tr key={field.field_id} className={selected ? "bg-indigo-50/70" : undefined}>
                  <td className={td}>{index + 1}</td>
                  <td className={td}>{fieldLabel(field.name)}</td>
                  <td className={td}>
                    {field.value}
                    {decision?.action === "edit" && field.original_value !== field.value && (
                      <span className="mt-1 block text-xs text-zinc-500">Was: {field.original_value}</span>
                    )}
                  </td>
                  <td className={`${td} whitespace-nowrap`}>
                    <DecisionMarks action={decision?.action ?? "approve"} />
                  </td>
                  <td className={td}>
                    <LocationButton
                      location={field.source_location}
                      onClick={() => onFocus({ quote: field.source_quote, location: field.source_location })}
                    />
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </section>
  );
}

function MerchantConfirm({
  run,
  focus,
  onFocus,
}: {
  run: MerchantRun;
  focus: Focus | null;
  onFocus: (focus: Focus) => void;
}) {
  const approval = run.final.merchant_approval;
  const flags = run.final.draft.flags;
  return (
    <section>
      <h2 className="text-lg font-semibold tracking-tight text-zinc-900">Merchant confirmation</h2>
      <p className="mt-1 text-sm text-zinc-500">
        {approval?.actor_id} confirms the listing after ops. Publish is still a separate step.
      </p>
      <blockquote className="mt-5 rounded-xl border border-zinc-200 bg-white px-4 py-3 text-sm text-zinc-800">
        I have read this listing. It matches the material I sent.
        <span className="mt-1 block text-xs text-zinc-500">
          Confirmed by {approval?.actor_id} · {approval?.at}
        </span>
      </blockquote>
      {flags.length > 0 && (
        <div className="mt-5 overflow-x-auto">
          <table className="w-full border-collapse text-sm text-zinc-800">
            <caption className="sr-only">How block flags were resolved</caption>
            <thead>
              <tr>
                <th className={th}>Flag</th>
                <th className={th}>Resolution</th>
                <th className={th}>Location</th>
              </tr>
            </thead>
            <tbody>
              {flags.map((flag) => {
                const resolution = approval?.flag_resolutions[flag.flag_id];
                const closed = resolution === "withdrawn";
                const selected = focus?.location === flag.source_location && focus.quote === flag.source_quote;
                return (
                  <tr key={flag.flag_id} className={selected ? "bg-indigo-50/70" : undefined}>
                    <td className={td}>{flag.message}</td>
                    <td className={td}>
                      <span className={closed ? "font-bold text-indigo-800" : "font-bold text-red-700"}>
                        {closed ? "Withdrawn by the merchant" : "Still open"}
                      </span>
                    </td>
                    <td className={td}>
                      <LocationButton
                        location={flag.source_location}
                        onClick={() => onFocus({ quote: flag.source_quote, location: flag.source_location })}
                      />
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
      <p
        className={`mt-5 rounded-xl border px-4 py-3 text-sm font-semibold ${
          run.final.published ? "border-indigo-200 bg-indigo-50 text-indigo-900" : "border-red-200 bg-white text-red-700"
        }`}
      >
        {run.final.published ? "Published after ops approval and merchant confirmation." : run.final.publish_error}
      </p>
    </section>
  );
}

function FieldTable({
  caption,
  rows,
  focus,
  onFocus,
}: {
  caption: string;
  rows: { id: string; name: string; value: string; quote: string; location: string; extra: string }[];
  focus: Focus | null;
  onFocus: (focus: Focus) => void;
}) {
  return (
    <div className="mt-5 overflow-x-auto">
      <table className="w-full border-collapse text-sm text-zinc-800">
        <caption className="sr-only">{caption}</caption>
        <thead>
          <tr>
            <th className={th}>#</th>
            <th className={th}>Field</th>
            <th className={th}>Value</th>
            <th className={th}>Source quote</th>
            <th className={th}>Location</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row, index) => (
            <tr key={row.id} className={focus?.location === row.location && focus.quote === row.quote ? "bg-indigo-50/70" : undefined}>
              <td className={td}>{index + 1}</td>
              <td className={td}>{fieldLabel(row.name)}</td>
              <td className={td}>{row.value}</td>
              <td className={td}>{row.quote}</td>
              <td className={td}>
                <LocationButton location={row.location} onClick={() => onFocus({ quote: row.quote, location: row.location })} />
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function LocationButton({ location, onClick }: { location: string; onClick: () => void }) {
  return (
    <button type="button" onClick={onClick} className="font-mono text-xs text-indigo-700 underline-offset-2 hover:underline">
      {location}
    </button>
  );
}

function DecisionMarks({ action }: { action: string }) {
  const options = [
    { id: "approve", label: "Approve" },
    { id: "edit", label: "Edit" },
    { id: "reject", label: "Reject" },
  ] as const;
  return (
    <div className="inline-flex flex-nowrap gap-1" aria-label={`Recorded decision: ${action}`}>
      {options.map((option) => {
        const selected = option.id === action;
        return (
          <span
            key={option.id}
            className={
              selected
                ? option.id === "reject"
                  ? "rounded-full bg-red-700 px-2 py-0.5 text-xs font-semibold text-white"
                  : "rounded-full bg-indigo-600 px-2 py-0.5 text-xs font-semibold text-white"
                : "rounded-full bg-zinc-100 px-2 py-0.5 text-xs font-medium text-zinc-500"
            }
          >
            {option.label}
          </span>
        );
      })}
    </div>
  );
}
