import { cx } from "@/components/ui";
import type { Focus, SourceDocument } from "@/lib/demoTypes";
import { documentFor, KIND_LABELS } from "@/lib/labels";

export function SourceColumn({ documents, focus }: { documents: SourceDocument[]; focus: Focus | null }) {
  const match = focus ? documentFor(documents, focus.location) : null;
  const visible = match ? [match.doc] : documents;
  return (
    <div className="min-w-0 space-y-4">
      <div>
        <h2 className="text-lg font-semibold tracking-tight text-zinc-900">Source</h2>
        <p className="mt-1 text-sm text-zinc-500">
          Exact lines the engine is allowed to cite. PDF and photo bytes are not opened in this version; the packet
          stores the text.
        </p>
        {match && documents.length > 1 && (
          <p className="mt-2 text-xs text-zinc-500">Showing the cited file.</p>
        )}
      </div>
      {visible.map((doc) => (
        <article key={doc.doc_id} className="overflow-hidden rounded-xl border border-zinc-200 bg-white">
          <header className="flex items-center justify-between gap-3 border-b border-zinc-200 px-3 py-2">
            <p className="truncate font-mono text-xs text-zinc-600">{doc.filename}</p>
            <p className="text-xs font-medium text-zinc-500">{KIND_LABELS[doc.kind]}</p>
          </header>
          <ol className="py-2 font-mono text-[13px] leading-6">
            {doc.text.split("\n").map((line, index) => {
              const lineNo = index + 1;
              const citedLine = match?.line ?? null;
              const onThisDoc = Boolean(focus && match?.doc.doc_id === doc.doc_id);
              const hit = onThisDoc && (citedLine != null ? lineNo === citedLine : line.includes(focus?.quote ?? ""));
              return (
                <li key={`${doc.doc_id}-${lineNo}`} className={cx("grid grid-cols-[2.25rem_1fr] gap-3 px-3", hit && "bg-indigo-50")}>
                  <span className="text-right text-zinc-400">{lineNo}</span>
                  <span className="whitespace-pre-wrap text-zinc-800">
                    {hit && focus ? <Quoted text={line} quote={focus.quote} /> : line}
                  </span>
                </li>
              );
            })}
          </ol>
        </article>
      ))}
    </div>
  );
}

function Quoted({ text, quote }: { text: string; quote: string }) {
  const index = text.indexOf(quote);
  if (index < 0) return text;
  return (
    <>
      {text.slice(0, index)}
      <mark className="rounded bg-indigo-200/80 px-0.5 text-indigo-950">{quote}</mark>
      {text.slice(index + quote.length)}
    </>
  );
}
