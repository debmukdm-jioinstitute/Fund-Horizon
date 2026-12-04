"use client";

import React, { Suspense, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import Logo from "@/components/Logo";
import { API_URL, resolveApiUrl } from "@/lib/api";
import RiskWizard from "@/app/backoffice/risk-profiling/RiskWizard";

type Prefill = { name: string; email: string; mobile: string };

/** Client page: the same planner staff use, opened through an advisor's one-off link (checked first, then prefilled). */
export default function ClientRiskProfilePage() {
  return (
    <Suspense fallback={null}>
      <Page />
    </Suspense>
  );
}

function Page() {
  const token = useSearchParams().get("t") ?? "";
  const [prefill, setPrefill] = useState<Prefill | null>(null);
  const [gone, setGone] = useState(!token);

  useEffect(() => {
    if (!token) return;
    fetch(resolveApiUrl(`${API_URL}/api/crm/public/risk-link/${encodeURIComponent(token)}`))
      .then(async (r) => (r.ok ? setPrefill(await r.json()) : setGone(true)))
      .catch(() => setGone(true));
  }, [token]);

  return (
    <div className="min-h-screen">
      <div className="flex justify-center pt-6 print:hidden"><Logo size="lg" showSubtitle href="/" /></div>
      {gone ? (
        <p className="mx-auto mt-10 max-w-md px-4 text-center text-sm text-terminal-secondary">
          This link is invalid or has expired. Please ask your advisor for a new one.
        </p>
      ) : prefill ? (
        <RiskWizard token={token} prefill={prefill} />
      ) : (
        <p className="mt-10 text-center text-sm text-terminal-secondary">Checking your link…</p>
      )}
    </div>
  );
}
