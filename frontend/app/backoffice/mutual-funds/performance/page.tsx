"use client";

import React from "react";
import { ResearchFrame } from "@/components/backoffice/PerspectiveHome";
import FundPerformance from "@/components/backoffice/FundPerformance";

export default function FundPerformancePage() {
  return (
    <ResearchFrame badge="Mutual funds" title="Fund performance" back={{ label: "Mutual funds", href: "/backoffice/mutual-funds" }}>
      <FundPerformance />
    </ResearchFrame>
  );
}
