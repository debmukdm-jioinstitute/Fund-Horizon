"use client";

import React from "react";
import { ResearchFrame } from "@/components/backoffice/PerspectiveHome";
import CategoryReturns from "@/components/backoffice/CategoryReturns";

export default function CategoryReturnsPage() {
  return (
    <ResearchFrame badge="Mutual funds" title="Category returns" back={{ label: "Mutual funds", href: "/backoffice/mutual-funds" }}>
      <CategoryReturns />
    </ResearchFrame>
  );
}
