import type { Metadata } from "next";
import Link from "next/link";

export const metadata: Metadata = {
  title: "Use your key",
  description: "Run the onboarding engine locally with your own model key. This page does not accept a key.",
};

const PROVIDERS = [
  { name: "OpenAI", env: "OPENAI_API_KEY", flag: "openai" },
  { name: "Anthropic", env: "ANTHROPIC_API_KEY", flag: "anthropic" },
  { name: "Gemini", env: "GEMINI_API_KEY", flag: "gemini" },
];

export default function UseYourKeyPage() {
  return (
    <div className="mx-auto max-w-6xl px-4 py-14 sm:px-6">
      <p className="text-sm font-medium text-indigo-700">Local only</p>
      <h1 className="mt-3 text-3xl font-semibold tracking-tight text-zinc-900">Use your own key on your machine.</h1>
      <p className="mt-4 max-w-2xl text-lg leading-relaxed text-zinc-600">
        The no-key path replays the bundled merchants. Bring-your-own-key asks OpenAI, Anthropic, or Gemini from the
        Python process on your computer. The key stays in the environment. This website has no key field and does not
        call a provider.
      </p>
      <p className="mt-4 text-sm text-zinc-500">
        Want the animated replay instead? <Link href="/demo" className="text-indigo-700 hover:underline">Open the demo</Link>.
      </p>

      <div className="mt-10 grid gap-4 md:grid-cols-3">
        {PROVIDERS.map((provider) => (
          <article key={provider.env} className="rounded-xl border border-zinc-200 bg-white p-5">
            <h2 className="font-semibold text-zinc-900">{provider.name}</h2>
            <p className="mt-2 font-mono text-sm text-zinc-700">{provider.env}</p>
            <p className="mt-2 text-sm text-zinc-500">Pass <span className="font-mono">--provider {provider.flag}</span></p>
          </article>
        ))}
      </div>

      <section className="mt-10" aria-labelledby="commands-heading">
        <h2 id="commands-heading" className="text-xl font-semibold tracking-tight text-zinc-900">
          Commands
        </h2>
        <pre className="mt-4 overflow-x-auto rounded-xl border border-zinc-200 bg-white p-4 font-mono text-[13px] leading-6 text-zinc-800">
          {`pip install -e ".[dev]"
open-onboarding demo

# key in the environment, never as a flag
export OPENAI_API_KEY="..."
open-onboarding run --merchant lumen-kayak --byok --provider openai

open-onboarding run --packet packet.json --byok --provider anthropic
open-onboarding mcp`}
        </pre>
        <p className="mt-3 max-w-2xl text-sm leading-6 text-zinc-500">
          <span className="font-mono">--byok</span> on a bundled merchant sends that fictional packet to the provider
          you name. Quote checking, the synthetic policy, and the publish gate still run locally after the model
          responds. Set <span className="font-mono">OPEN_ONBOARDING_MODEL</span> to override the default model name.
          Copy <span className="font-mono">.env.example</span> to <span className="font-mono">.env</span> if you want
          the file; <span className="font-mono">.env</span> is gitignored.
        </p>
      </section>
    </div>
  );
}
