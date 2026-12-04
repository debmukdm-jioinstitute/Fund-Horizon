"use client";

import React, { useState, useEffect } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useAuth } from "@/components/AuthContext";
import { useUrlFlag } from "@/lib/useUrlState";

export default function AuthPortal() {
  const router = useRouter();
  const { customer, loading: authLoading, login } = useAuth();

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  // Modals
  const [showForgotModal, setShowForgotModal] = useUrlFlag("forgot");
  const [forgotEmail, setForgotEmail] = useState("");
  const [forgotSubmitted, setForgotSubmitted] = useState(false);


  useEffect(() => {
    if (!authLoading && customer) {
      if (customer.is_staff) {
        router.replace("/backoffice");
      } else {
        router.replace("/account/plans");
      }
    }
  }, [customer, authLoading, router]);

  async function handleLogin(e: React.FormEvent) {
    e.preventDefault();
    setError(null);

    const trimmedEmail = email.trim();
    if (!trimmedEmail) {
      setError(
        "Please enter your staff email address."
      );
      return;
    }
    if (!password) {
      setError("Please enter your password.");
      return;
    }

    setSubmitting(true);
    const err = await login(trimmedEmail, password);
    setSubmitting(false);

    if (err) {
      setError(err);
      return;
    }

    router.push("/backoffice");
  }

  // "!" beats the global input[type] rule in globals.css, which is unlayered.
  const field =
    "w-full pl-11 pr-3.5 !h-14 !rounded-lg !border !border-[#292724] !bg-[#141414] !text-[#F0EDE6] placeholder-[#6f6a60] !text-[15px] transition-all duration-200 hover:!border-[#4a4436] focus:!border-[#C4AB7C] focus:!bg-[#181714] focus:!shadow-[0_0_0_3px_rgba(196,171,124,0.16)]";
  const icon = "w-[18px] h-[18px]";

  return (
    <div className="min-h-screen w-full flex flex-col lg:flex-row bg-[#0B0B0B] text-[#F0EDE6]">
      {/* ================= LEFT BRAND PANE ================= */}
      <section
        aria-label="Fund Horizon Brand Overview"
        className="fh-auth-brand w-full lg:w-1/2 lg:min-h-screen relative flex flex-col justify-between gap-6 p-7 sm:p-12 lg:p-16 overflow-hidden select-none bg-[#101010] lg:border-r lg:border-[#373229]"
      >
        {/* Architectural horizon rings: concentric ellipses that breathe outward */}
        <svg aria-hidden className="absolute -top-8 left-1/2 -translate-x-1/2 w-[130%] max-w-[1100px] pointer-events-none" viewBox="-560 -330 1120 660" fill="none">
          {Array.from({ length: 15 }, (_, i) => (
            <ellipse key={i} className="fh-ring" style={{ animationDelay: `${i * 0.18}s` }} cx="0" cy="0" rx={150 + i * 34} ry={78 + i * 21} stroke="#C4AB7C" strokeOpacity={0.5 - i * 0.03} />
          ))}
        </svg>

        <header className="relative z-10 fh-up">
          <Link href="/" className="inline-block group">
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img src="/images/logo-horizontal.png" alt="Fund Horizon: Your Future Our Focus" className="h-24 sm:h-28 w-auto rounded-xl bg-white p-3 transition-transform duration-200 group-hover:scale-[1.03]" />
          </Link>
        </header>

        <div className="relative z-10 my-auto py-6 lg:py-12 max-w-[560px] fh-up" style={{ animationDelay: "0.1s" }}>
          <h1 className="text-[44px] sm:text-[60px] lg:text-[72px] font-bold tracking-[-0.04em] leading-[1.05] text-[#F0EDE6]">
            Plan with clarity.
            <br />
            Grow with
            <br />
            <span className="text-[#CDB991]">confidence.</span>
          </h1>
          <p className="text-[20px] text-[#a8a49d] mt-7">Your future, in focus.</p>
          <div className="fh-sign w-14 h-0.5 bg-[#C4AB7C] mt-6" />
        </div>

        <footer className="relative z-10 max-w-sm fh-up hidden lg:block" style={{ animationDelay: "0.2s" }}>
          <p className="text-[14px] leading-6 text-[#a8a49d]">Your data is secure with industry-standard encryption and trusted infrastructure.</p>
        </footer>
      </section>

      {/* ================= RIGHT SIGN-IN PANE ================= */}
      <main className="w-full lg:w-1/2 min-h-screen bg-[#0B0B0B] flex flex-col justify-between px-6 sm:px-12 lg:px-[112px] py-10 relative">
        <div />
        <div className="w-full max-w-[566px] mx-auto py-10 fh-up">
          <div className="flex items-center gap-2 text-[11px] font-medium tracking-[0.2em] text-[#C4AB7C] mb-3.5">
            <svg className="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 15v2m-6 4h12a2 2 0 002-2v-6a2 2 0 00-2-2H6a2 2 0 00-2 2v6a2 2 0 002 2zm10-10V7a4 4 0 00-8 0v4h8z" />
            </svg>
            SECURE STAFF PORTAL
          </div>
          <h2 className="text-[34px] sm:text-[40px] leading-[1.1] font-medium tracking-[-0.025em] text-[#F0EDE6]">
            Welcome to
            <br />
            Fund Horizon
          </h2>
          <p className="text-[16px] text-[#96928b] mt-3">Staff terminal for advisors, operations and administrators</p>


          <form onSubmit={handleLogin} className="mt-7 space-y-5" noValidate>
            <div>
              <label htmlFor="portal-email" className="text-[13px] font-medium text-[#bfb8ab] block mb-2.5">Email</label>
              <div className="relative flex items-center">
                <span className="absolute left-4 text-[#7d776b] pointer-events-none">
                  <svg className={icon} fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M3 8l7.89 5.26a2 2 0 002.22 0L21 8M5 19h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z" /></svg>
                </span>
                <input id="portal-email" type="text" value={email} onChange={(e) => setEmail(e.target.value)} placeholder="Enter your staff email" autoComplete="username" className={field} />
              </div>
            </div>

            <div>
              <label htmlFor="portal-password" className="text-[13px] font-medium text-[#bfb8ab] block mb-2.5">Password</label>
              <div className="relative flex items-center">
                <span className="absolute left-4 text-[#7d776b] pointer-events-none">
                  <svg className={icon} fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M12 15v2m-6 4h12a2 2 0 002-2v-6a2 2 0 00-2-2H6a2 2 0 00-2 2v6a2 2 0 002 2zm10-10V7a4 4 0 00-8 0v4h8z" /></svg>
                </span>
                <input id="portal-password" type={showPassword ? "text" : "password"} value={password} onChange={(e) => setPassword(e.target.value)} placeholder="Enter your password" autoComplete="current-password" className={`${field} pr-12`} />
                <button type="button" onClick={() => setShowPassword(!showPassword)} aria-label={showPassword ? "Hide password" : "Show password"} className="absolute right-3 text-[#7d776b] hover:text-[#CDB991] transition-colors p-1.5">
                  <svg className={icon} fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    {showPassword ? (
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M13.875 18.825A10.05 10.05 0 0112 19c-4.478 0-8.268-2.943-9.543-7a9.97 9.97 0 011.563-3.029m5.858.908a3 3 0 114.243 4.243M9.878 9.878l4.242 4.242M9.88 9.88l-3.29-3.29m7.532 7.532l3.29 3.29M3 3l3.59 3.59m0 0A9.953 9.953 0 0112 5c4.478 0 8.268 2.943 9.543 7a10.025 10.025 0 01-4.132 5.411m0 0L21 21" />
                    ) : (
                      <>
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M2.458 12C3.732 7.943 7.523 5 12 5c4.478 0 8.268 2.943 9.542 7-1.274 4.057-5.064 7-9.542 7-4.477 0-8.268-2.943-9.542-7z" />
                      </>
                    )}
                  </svg>
                </button>
              </div>
              <div className="flex justify-end mt-3">
                <button type="button" onClick={() => { setShowForgotModal(true); setForgotSubmitted(false); }} className="text-[13px] font-medium text-[#bfb8ab] hover:text-[#CDB991] hover:underline underline-offset-4 transition-colors">
                  Forgot password?
                </button>
              </div>
            </div>

            {error && (
              <div role="alert" className="fh-up p-3.5 rounded-lg bg-[#B42332]/10 border border-[#B42332]/40 text-[13px] text-[#FF9AA2] flex items-center gap-2">
                <svg className="w-4 h-4 flex-shrink-0" fill="currentColor" viewBox="0 0 20 20"><path fillRule="evenodd" d="M18 10a8 8 0 11-16 0 8 8 0 0116 0zm-7 4a1 1 0 11-2 0 1 1 0 012 0zm-1-9a1 1 0 00-1 1v4a1 1 0 102 0V6a1 1 0 00-1-1z" clipRule="evenodd" /></svg>
                {error}
              </div>
            )}

            <button type="submit" disabled={submitting} className="group w-full h-[58px] rounded-md bg-[#E9E2D5] text-[#181715] font-medium text-[16px] shadow-[0_10px_30px_-12px_rgba(205,185,145,0.5)] transition-all duration-200 hover:bg-[#F4EEE2] hover:-translate-y-0.5 hover:shadow-[0_16px_36px_-12px_rgba(205,185,145,0.7)] active:translate-y-0 disabled:opacity-70 disabled:hover:translate-y-0 flex items-center justify-center gap-3">
              {submitting ? (
                <>
                  <svg className="animate-spin h-4 w-4" viewBox="0 0 24 24" fill="none"><circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="3" /><path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" /></svg>
                  <span>Authenticating…</span>
                </>
              ) : (
                <>
                  <span>Log in as Staff</span>
                  <span aria-hidden className="text-lg leading-none transition-transform duration-200 group-hover:translate-x-1">→</span>
                </>
              )}
            </button>
          </form>
        </div>

      </main>

      {/* ================= FORGOT PASSWORD MODAL ================= */}
      {showForgotModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/50 backdrop-blur-sm animate-fadeIn">
          <div className="bg-white dark:bg-[#17202C] rounded-2xl max-w-md w-full p-6 shadow-xl border border-[#E4E9EF] dark:border-[#2B3644] relative">
            <button
              type="button"
              onClick={() => setShowForgotModal(false)}
              className="absolute top-4 right-4 text-[#98A2B3] hover:text-[#344054] dark:hover:text-white"
            >
              ✕
            </button>

            <h3 className="text-lg font-bold text-[#101828] dark:text-[#EDF2F7]">
              Reset password
            </h3>
            <p className="text-xs text-[#667085] dark:text-[#A8B4C4] mt-1">
              Enter your registered email address and we will assist you with access recovery.
            </p>

            {forgotSubmitted ? (
              <div className="mt-4 p-3 rounded-xl bg-[#1A73E8]/10 text-xs text-[#1A73E8] dark:text-[#8AB8FF] leading-relaxed">
                If an account exists for {forgotEmail}, recovery guidance has been triggered. For security, staff terminal access must be reset via your compliance officer.
              </div>
            ) : (
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  if (forgotEmail.trim()) {
                    setForgotSubmitted(true);
                  }
                }}
                className="mt-4 space-y-3"
              >
                <div>
                  <label
                    htmlFor="forgot-email"
                    className="text-xs font-semibold text-[#344054] dark:text-[#EDF2F7] block mb-1"
                  >
                    Registered Email
                  </label>
                  <input
                    id="forgot-email"
                    type="email"
                    required
                    value={forgotEmail}
                    onChange={(e) => setForgotEmail(e.target.value)}
                    placeholder="you@fundhorizon.com"
                    className="w-full px-3 py-2 rounded-xl border border-[#C3D6F2] dark:border-[#2B3644] bg-white dark:bg-[#10151C] text-sm text-[#101828] dark:text-[#EDF2F7] focus:outline-none focus:ring-2 focus:ring-[#1A73E8]"
                  />
                </div>
                <div className="flex gap-2 pt-2">
                  <button
                    type="button"
                    onClick={() => setShowForgotModal(false)}
                    className="flex-1 py-2 px-3 rounded-xl border border-[#C3D6F2] text-xs font-semibold text-[#344054] dark:text-[#EDF2F7]"
                  >
                    Cancel
                  </button>
                  <button
                    type="submit"
                    className="flex-1 py-2 px-3 rounded-xl bg-gradient-to-b from-[#4C9AFF] to-[#1A73E8] text-white text-xs font-semibold"
                  >
                    Send instructions
                  </button>
                </div>
              </form>
            )}
          </div>
        </div>
      )}

    </div>
  );
}
