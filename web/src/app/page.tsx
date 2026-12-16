import Link from "next/link";

const AGENTS = [
  {
    title: "Content and translation",
    body: "Reads the brochure text, the WhatsApp thread, and the photo notes. Writes English listing copy. Every field keeps the original quote, including the Spanish caption salida al anochecer.",
  },
  {
    title: "Compliance and risk",
    body: "Checks the draft against the synthetic Lantern Exchange rules: prohibited offers, missing licence numbers, prices that are not in the quote, and required fields that never arrived.",
  },
  {
    title: "Tracking",
    body: "Keeps each merchant's stage, lists what is still missing, drafts a chase note from a template, and puts the packet on the ops queue.",
  },
];

export default function HomePage() {
  return (
    <div className="mx-auto max-w-6xl px-4 py-14 sm:px-6 sm:py-20">
      <p className="text-sm font-medium text-indigo-700">Fictional marketplace demo</p>
      <h1 className="mt-3 max-w-3xl text-4xl font-semibold tracking-tight text-zinc-900 sm:text-5xl">
        A messy merchant packet, a checked listing, and no publish without both approvals.
      </h1>
      <p className="mt-5 max-w-2xl text-lg leading-relaxed text-zinc-600">
        Lantern Exchange receives a brochure, a WhatsApp thread, and a photo note. An orchestrator runs a content
        agent, a quote checker, a compliance agent, and a tracking agent. Marketplace ops reviews every field. The
        merchant confirms. The engine refuses to publish anything earlier.
      </p>
      <div className="mt-8 flex flex-wrap gap-3">
        <Link
          href="/demo"
          className="inline-flex items-center rounded-md bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700"
        >
          Open the demo
        </Link>
        <Link
          href="/app"
          className="inline-flex items-center rounded-md border border-zinc-300 bg-white px-4 py-2 text-sm font-medium text-zinc-800 hover:bg-zinc-50"
        >
          Use your key locally
        </Link>
      </div>
      <p className="mt-4 max-w-2xl text-sm text-zinc-500">
        The walkthrough replays Lumen Kayak Co-op and Pepperlane Night Noodles. It does not call a model or a live MCP
        server.
      </p>

      <section className="mt-16" aria-labelledby="agents-heading">
        <h2 id="agents-heading" className="text-xl font-semibold tracking-tight text-zinc-900">
          Three agents, one fixed order
        </h2>
        <div className="mt-5 grid gap-4 md:grid-cols-3">
          {AGENTS.map((agent) => (
            <article key={agent.title} className="rounded-xl border border-zinc-200 bg-white p-5">
              <h3 className="font-semibold text-zinc-900">{agent.title}</h3>
              <p className="mt-2 text-sm leading-6 text-zinc-600">{agent.body}</p>
            </article>
          ))}
        </div>
      </section>

      <section className="mt-12" aria-labelledby="gate-heading">
        <h2 id="gate-heading" className="text-xl font-semibold tracking-tight text-zinc-900">
          Two people have to say yes
        </h2>
        <div className="mt-5 grid gap-4 md:grid-cols-2">
          <article className="rounded-xl border border-zinc-200 bg-white p-5">
            <p className="text-xs font-semibold tracking-wide text-indigo-700 uppercase">1 · Ops review</p>
            <h3 className="mt-2 font-semibold text-zinc-900">Alicia Cho and Samir Adeyemi</h3>
            <p className="mt-2 text-sm leading-6 text-zinc-600">
              Marketplace ops approves, edits, or rejects each field. An edit cannot introduce a number that is not in
              the packet. Ops cannot waive a block flag.
            </p>
          </article>
          <article className="rounded-xl border border-zinc-200 bg-white p-5">
            <p className="text-xs font-semibold tracking-wide text-indigo-700 uppercase">2 · Merchant confirmation</p>
            <h3 className="mt-2 font-semibold text-zinc-900">Mara Ellison and Nia Pell</h3>
            <p className="mt-2 text-sm leading-6 text-zinc-600">
              The merchant sees the reviewed listing and confirms it. Pepperlane can then be published. Lumen stays
              blocked: the coral souvenir is withdrawn, and the passenger-boat permit number is still missing.
            </p>
          </article>
        </div>
      </section>
    </div>
  );
}
