"use client";

import { useEffect, useRef } from "react";
import { cx } from "@/components/ui";
import { STEPS } from "@/lib/labels";

export function StepRail({
  step,
  badges,
  sourceLabel,
  onSelect,
}: {
  step: number;
  badges: string[];
  sourceLabel: string;
  onSelect: (index: number) => void;
}) {
  const navRef = useRef<HTMLElement>(null);

  useEffect(() => {
    const nav = navRef.current;
    if (!nav) return;
    const current = nav.querySelector<HTMLElement>('[aria-current="step"]');
    if (!current) return;
    const navBox = nav.getBoundingClientRect();
    const box = current.getBoundingClientRect();
    if (box.left < navBox.left + 4 || box.right > navBox.right - 4) {
      nav.scrollTo({ left: nav.scrollLeft + (box.left - navBox.left) - 12 });
    }
  }, [step]);

  return (
    <div className="sticky top-14 z-20 border-b border-zinc-200 bg-white/90 backdrop-blur">
      <div className="mx-auto max-w-6xl px-4 py-2.5 sm:px-6">
        <nav ref={navRef} aria-label="Onboarding steps" className="overflow-x-auto">
          <ol className="flex w-max min-w-full items-center lg:w-full lg:justify-between">
            {STEPS.map((item, index) => (
              <li key={item.id} className="flex items-center">
                {index > 0 && <span className="mx-1.5 h-px w-3 shrink-0 bg-zinc-300 lg:w-5" aria-hidden="true" />}
                <button
                  type="button"
                  onClick={() => onSelect(index)}
                  aria-current={step === index ? "step" : undefined}
                  className={cx(
                    "flex items-center gap-2 rounded-full py-1 pr-2.5 pl-1 text-left",
                    step === index ? "bg-indigo-50 text-indigo-800" : "text-zinc-600 hover:bg-zinc-100 hover:text-zinc-900",
                  )}
                >
                  <span
                    className={cx(
                      "grid size-6 shrink-0 place-items-center rounded-full text-xs font-semibold",
                      step === index
                        ? "bg-indigo-600 text-white"
                        : index < step
                          ? "bg-indigo-100 text-indigo-700"
                          : "bg-zinc-200 text-zinc-600",
                    )}
                  >
                    {index + 1}
                  </span>
                  <span className="leading-tight">
                    <span className="block text-[13px] font-medium whitespace-nowrap">{item.label}</span>
                    {badges[index] && (
                      <span className="block text-[11px] font-normal whitespace-nowrap text-zinc-400">{badges[index]}</span>
                    )}
                  </span>
                </button>
              </li>
            ))}
          </ol>
        </nav>
        <p className="mt-1.5 truncate font-mono text-[11px] text-zinc-500" title={sourceLabel}>
          {sourceLabel}
        </p>
      </div>
    </div>
  );
}
