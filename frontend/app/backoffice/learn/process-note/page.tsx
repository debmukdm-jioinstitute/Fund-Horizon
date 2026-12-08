"use client";

import { useCallback } from "react";
import { useRouter } from "next/navigation";
import { AcademyProvider } from "@/components/academy/AcademyContext";
import { ProcessNoteBrowser } from "@/components/backoffice/ProcessNoteBrowser";

// Thin page. The ResearchFrame wrapper (badge "Academy") comes from
// frontend/app/backoffice/learn/layout.tsx, so no frame is added here.
// The AcademyProvider go maps back to the Academy hub, which is what the
// reused ProcessNote component uses for its breadcrumb and
// "Return to Academy Hub" button.
export default function ProcessNotePage() {
  const router = useRouter();
  const go = useCallback(() => {
    router.push("/backoffice/learn");
  }, [router]);

  return (
    <AcademyProvider go={go}>
      <ProcessNoteBrowser />
    </AcademyProvider>
  );
}
