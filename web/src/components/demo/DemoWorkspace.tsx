"use client";

import { useEffect, useState } from "react";
import { ResultColumn } from "@/components/demo/ResultColumn";
import { SourceColumn } from "@/components/demo/SourceColumn";
import { StepRail } from "@/components/demo/StepRail";
import { Button, cx } from "@/components/ui";
import fixtureJson from "@/demo/fixture.json";
import type { Fixture, Focus } from "@/lib/demoTypes";
import { defaultFocus, STEPS, stepBadge, TOOLS, toolState, typeLabel } from "@/lib/labels";

const fixture = fixtureJson as Fixture;

type Pin = Focus & { merchantId: string; step: number };

export function DemoWorkspace() {
  const [merchantId, setMerchantId] = useState(fixture.merchants[0]?.packet.merchant_id ?? "");
  const [step, setStep] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [pin, setPin] = useState<Pin | null>(null);
  const run = fixture.merchants.find((item) => item.packet.merchant_id === merchantId) ?? fixture.merchants[0];

  useEffect(() => {
    const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    setPlaying(!reduce);
  }, []);

  useEffect(() => {
    if (!playing) return;
    if (step >= STEPS.length - 1) {
      setPlaying(false);
      return;
    }
    const timer = window.setTimeout(() => {
      setStep((current) => (current >= STEPS.length - 1 ? current : current + 1));
    }, 1800);
    return () => window.clearTimeout(timer);
  }, [playing, step, merchantId]);

  if (!run) return null;

  const activePin = pin && pin.merchantId === merchantId && pin.step === step ? pin : null;
  const focus = activePin ?? defaultFocus(run, step);
  const primary = run.packet.documents[0];
  const sourceLabel = `${primary?.filename ?? "packet"} · ${typeLabel(run.packet.merchant_type)} · replayed fixture`;

  function chooseMerchant(nextId: string) {
    setMerchantId(nextId);
    setStep(0);
    setPin(null);
  }

  function chooseStep(index: number) {
    setPlaying(false);
    setStep(index);
  }

  return (
    <div>
      <StepRail step={step} badges={fixture.merchants.length ? STEPS.map((_, index) => stepBadge(run, index)) : []} sourceLabel={sourceLabel} onSelect={chooseStep} />
      <div className="mx-auto max-w-6xl px-4 py-8 sm:px-6">
        <div className="mb-6 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div className="flex flex-wrap gap-2" role="group" aria-label="Fictional merchants">
            {fixture.merchants.map((item) => {
              const active = item.packet.merchant_id === run.packet.merchant_id;
              return (
                <button
                  key={item.packet.merchant_id}
                  type="button"
                  aria-pressed={active}
                  onClick={() => chooseMerchant(item.packet.merchant_id)}
                  className={cx(
                    "rounded-full px-3 py-1.5 text-sm font-medium",
                    active ? "bg-indigo-50 text-indigo-800 ring-1 ring-indigo-200" : "text-zinc-600 hover:bg-white",
                  )}
                >
                  {item.packet.display_name} · {typeLabel(item.packet.merchant_type)}
                </button>
              );
            })}
          </div>
          <div className="flex gap-2">
            <Button variant="secondary" onClick={() => setPlaying((value) => !value)} aria-pressed={playing}>
              {playing ? "Pause" : "Play"}
            </Button>
            <Button
              variant="ghost"
              onClick={() => {
                setStep(0);
                setPin(null);
                setPlaying(true);
              }}
            >
              Replay
            </Button>
          </div>
        </div>

        <p className="mb-6 text-sm text-zinc-500">
          Viewing as {step >= 6 ? run.viewers.merchant : step === 5 ? run.viewers.ops : run.packet.contact_name}
          {step >= 6 ? " · merchant" : step === 5 ? " · marketplace ops" : " · merchant packet"}. Demo users only:{" "}
          {fixture.users.map((user) => user.name).join(", ")}.
        </p>

        <div key={`${run.packet.merchant_id}-${step}`} className="step-panel grid gap-8 lg:grid-cols-2" aria-live="polite">
          <SourceColumn documents={run.packet.documents} focus={focus} />
          <ResultColumn
            run={run}
            runs={fixture.merchants}
            step={step}
            focus={focus}
            onFocus={(next) => setPin({ ...next, merchantId: run.packet.merchant_id, step })}
          />
        </div>

        <ToolStrip step={step} />

        <div className="mt-10 flex items-center justify-between border-t border-zinc-200 pt-6">
          <Button variant="ghost" onClick={() => chooseStep(step - 1)} disabled={step === 0}>
            ← Back
          </Button>
          {step < STEPS.length - 1 && (
            <Button variant="primary" onClick={() => chooseStep(step + 1)}>
              Next: {STEPS[step + 1]?.label} →
            </Button>
          )}
        </div>
      </div>
    </div>
  );
}

function ToolStrip({ step }: { step: number }) {
  return (
    <div className="mt-8">
      <h2 className="text-sm font-semibold text-zinc-900">Orchestrator tool calls</h2>
      <p className="mt-1 text-xs text-zinc-500">Replayed from the bundled run. This page does not open a model or an MCP server.</p>
      <ol className="mt-3 flex flex-wrap gap-2">
        {TOOLS.map((tool, index) => {
          const state = toolState(index, step);
          return (
            <li
              key={tool}
              className={cx(
                "rounded-full px-2.5 py-1 font-mono text-xs",
                state === "now" && "bg-indigo-600 text-white",
                state === "done" && "bg-indigo-50 text-indigo-800",
                state === "later" && "bg-white text-zinc-400 ring-1 ring-zinc-200",
              )}
            >
              {tool}
            </li>
          );
        })}
      </ol>
    </div>
  );
}
