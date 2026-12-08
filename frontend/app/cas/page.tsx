// TODO(owner-compliance-review): this file contains user-facing copy.
import type { Metadata } from "next";
import Breadcrumb from "@/components/Breadcrumb";
import CasUpload from "@/components/CasUpload";

export const metadata: Metadata = {
  title: "CAS Portfolio Analysis",
  description:
    "Analyze your mutual fund Consolidated Account Statement (CAS) in memory. Check portfolio XIRR, asset allocation vs targets, and direct vs regular plan distribution. ARN 345439.",
};

export default function CasPage() {
  return (
    <div className="w-full space-y-6 px-4 lg:px-0">
      <Breadcrumb items={[{ label: "Home", href: "/" }, { label: "CAS Analysis" }]} />

      <div className="space-y-2">
        <h1 className="text-3xl font-bold text-navy-950">Consolidated Account Statement (CAS) Analysis</h1>
      </div>

      <CasUpload />
    </div>
  );
}
