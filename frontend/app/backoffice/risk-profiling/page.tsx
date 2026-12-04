"use client";

import BackBar from "@/components/BackBar";
import RiskClientLink from "@/components/backoffice/RiskClientLink";
import RiskWizard from "./RiskWizard";

export default function RiskProfilingPage() {
  return (
    <>
      <BackBar fallback="/backoffice" label="Back to backoffice" />
      <RiskClientLink />
      <RiskWizard />
    </>
  );
}
