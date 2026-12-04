"use client";

import React from "react";
import { ResearchFrame } from "@/components/backoffice/PerspectiveHome";
import FundTools from "@/components/backoffice/FundTools";

export default function FundToolsPage() {
  return (
    <ResearchFrame badge="Mutual funds" title="Fund tools" back={{ label: "Mutual funds", href: "/backoffice/mutual-funds" }}>
      <FundTools />
    </ResearchFrame>
  );
}
