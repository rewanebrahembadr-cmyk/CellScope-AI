import Link from "next/link";
import { Aperture, ArrowUpRight } from "lucide-react";
import type { ReactNode } from "react";

export function Wordmark() {
  return <Link className="wordmark" href="/" aria-label="CellScope AI home"><Aperture size={29} strokeWidth={1.6}
    aria-hidden="true" /><span>cellscope<span className="wordmark-dot">.</span></span></Link>;
}

export function Label({ children }: { children: ReactNode }) {
  return <p className="eyebrow">{children}</p>;
}

export function State({ children, role }: { children: ReactNode; role?: "status" | "alert" }) {
  return <div className="state" role={role}>{children}</div>;
}

export function WorkspaceLink({ children }: { children: ReactNode }) {
  return <Link href="/workspace" className="button primary">{children}<ArrowUpRight size={16} aria-hidden="true" /></Link>;
}
