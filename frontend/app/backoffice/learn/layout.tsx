"use client";

import { ResearchFrame } from "@/components/backoffice/PerspectiveHome";

export default function Layout({ children }: { children: React.ReactNode }) {
  return <ResearchFrame badge="Academy">{children}</ResearchFrame>;
}
