"use client";

import React from "react";
import { ResearchFrame } from "@/components/backoffice/PerspectiveHome";
import InvestmentProposal from "@/components/backoffice/InvestmentProposal";

export default function InvestmentProposalPage() {
  return (
    <ResearchFrame badge="Mutual funds" title="Investment proposal" back={{ label: "Mutual funds", href: "/backoffice/mutual-funds" }}>
      <InvestmentProposal />
    </ResearchFrame>
  );
}
