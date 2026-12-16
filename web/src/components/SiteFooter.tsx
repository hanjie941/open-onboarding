import Link from "next/link";
import { GITHUB_URL, PORTFOLIO_URL } from "@/lib/site";

export function SiteFooter() {
  return (
    <footer className="border-t border-zinc-200/80">
      <div className="mx-auto flex max-w-6xl flex-col gap-2 px-4 py-6 text-sm text-zinc-500 sm:flex-row sm:items-center sm:justify-between sm:px-6">
        <p>MIT license. Lantern Exchange, its merchants, and its rules are fictional.</p>
        <nav className="flex gap-4" aria-label="Footer">
          <Link href="/demo" className="hover:text-zinc-800">
            Demo
          </Link>
          <Link href="/app" className="hover:text-zinc-800">
            Use your key
          </Link>
          <a href={PORTFOLIO_URL} className="hover:text-zinc-800" target="_blank" rel="noreferrer">
            Portfolio
          </a>
          <a href={GITHUB_URL} className="hover:text-zinc-800" target="_blank" rel="noreferrer">
            GitHub
          </a>
        </nav>
      </div>
    </footer>
  );
}
