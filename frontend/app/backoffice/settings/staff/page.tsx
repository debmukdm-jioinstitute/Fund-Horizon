"use client";

import { useEffect, useMemo, useState } from "react";
import { createPortal } from "react-dom";
import { useAuth } from "@/components/AuthContext";
import StaffDrawer, { accessSummary } from "@/components/backoffice/StaffDrawer";
import {
  PAGE_GROUPS,
  avatarTone,
  hasAllPages,
  initialsOf,
  roleLabel,
} from "@/components/backoffice/staffGroups";
import {
  deleteStaffMember,
  listStaffMembers,
  updateStaffMember,
  type StaffMemberItem,
} from "@/lib/backoffice";
import DropdownClose from "@/components/DropdownClose";

import { useUrlState } from "@/lib/useUrlState";
const mutedCls = "text-terminal-secondary ";

function Avatar({ name }: { name: string }) {
  return (
    <span
      aria-hidden
      className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full text-[13px] font-semibold text-terminal-primary"
      style={{ backgroundColor: avatarTone(name) }}
    >
      {initialsOf(name)}
    </span>
  );
}

function DetailPanel({ member, onClose, onReset }: { member: StaffMemberItem; onClose: () => void; onReset: () => void }) {
  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4"
      onMouseDown={(e) => {
        if (e.target === e.currentTarget) onClose();
      }}
    >
      <div role="dialog" aria-modal="true" aria-labelledby="staff-detail-title" className="w-full max-w-lg  border border-terminal-border  bg-terminal-surface  p-5 shadow-xl">
        <div className="flex items-start justify-between gap-3">
          <div className="flex items-center gap-3">
            <Avatar name={member.name} />
            <div>
              <h2 id="staff-detail-title" className="text-[16px] font-semibold text-terminal-primary ">
                {member.name}
              </h2>
              <p className={`text-[12px] ${mutedCls}`}>{roleLabel(member.role)}</p>
            </div>
          </div>
          <button type="button" onClick={onClose} aria-label="Close" className=" p-1 text-[16px] text-terminal-secondary hover:bg-terminal-surface ">
            ✕
          </button>
        </div>
        <dl className="mt-4 space-y-2 text-[13px] text-terminal-primary ">
          <div className="flex gap-2">
            <dt className="w-24 shrink-0 font-semibold">User ID</dt>
            <dd className="break-all font-semibold select-all">{member.email}</dd>
          </div>
          <div className="flex gap-2">
            <dt className="w-24 shrink-0 font-semibold">Password</dt>
            <dd>
              Stored encrypted, cannot be viewed.{" "}
              <button type="button" onClick={onReset} className="text-terminal-accent  hover:underline">
                Reset password
              </button>
            </dd>
          </div>
          <div className="flex gap-2">
            <dt className="w-24 shrink-0 font-semibold">Mobile</dt>
            <dd>{member.mobile || "Not given"}</dd>
          </div>
          <div className="flex gap-2">
            <dt className="w-24 shrink-0 font-semibold">Status</dt>
            <dd>{member.status === "inactive" ? "Inactive" : "Active"}</dd>
          </div>
          <div className="flex gap-2">
            <dt className="w-24 shrink-0 font-semibold">Page access</dt>
            <dd>
              {hasAllPages(member.role, member.pages) ? (
                "All pages"
              ) : (
                <span className="space-y-1">
                  {PAGE_GROUPS.filter((g) => g.pages.some((p) => (member.pages ?? []).includes(p.href))).map((g) => (
                    <span key={g.key} className="block">
                      <span className="font-semibold">{g.label}: </span>
                      {g.pages.filter((p) => (member.pages ?? []).includes(p.href)).map((p) => p.label).join(", ")}
                    </span>
                  ))}
                </span>
              )}
            </dd>
          </div>
        </dl>
        <div className="mt-4 flex justify-end">
          <button type="button" onClick={onClose} className="terminal-btn">
            Close
          </button>
        </div>
      </div>
    </div>
  );
}

/** Dedicated Staff & permissions page (admin-only). The list is always the live API response — never hardcoded. */
export default function StaffPermissionsPage() {
  const { customer, loading } = useAuth();
  const isAdmin = customer?.role === "admin";
  const [list, setList] = useState<StaffMemberItem[]>([]);
  const [loadingList, setLoadingList] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);
  const [search, setSearch] = useUrlState<string>("q", "");
  const [roleFilter, setRoleFilter] = useState("all");
  const [statusFilter, setStatusFilter] = useState("all");
  const [drawer, setDrawer] = useState<{ mode: "create" | "edit"; member?: StaffMemberItem } | null>(null);
  const [detail, setDetail] = useState<StaffMemberItem | null>(null);
  const [openMenu, setOpenMenu] = useState<{ id: string; style: React.CSSProperties } | null>(null);
  const [busyId, setBusyId] = useState<string | null>(null);

  async function load() {
    setLoadingList(true);
    setLoadError(null);
    try {
      setList(await listStaffMembers());
    } catch (e) {
      setLoadError(e instanceof Error ? e.message : "Could not load staff members.");
    } finally {
      setLoadingList(false);
    }
  }

  useEffect(() => {
    if (!loading && isAdmin) load();
    else if (!loading) setLoadingList(false);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [loading, isAdmin]);

  // 'click' (not mousedown): the Manage button's own click toggles first while
  // bubbling, so a mousedown closer would reopen the menu it just closed.
  useEffect(() => {
    const onDoc = (e: MouseEvent) => {
      if (!(e.target as Element).closest("[data-staff-menu]")) setOpenMenu(null);
    };
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") setOpenMenu(null);
    };
    // The menu is position:fixed, so it would drift from its button on scroll or resize.
    const close = () => setOpenMenu(null);
    window.addEventListener("scroll", close, true);
    window.addEventListener("resize", close);
    document.addEventListener("click", onDoc);
    document.addEventListener("keydown", onKey);
    return () => {
      window.removeEventListener("scroll", close, true);
      window.removeEventListener("resize", close);
      document.removeEventListener("click", onDoc);
      document.removeEventListener("keydown", onKey);
    };
  }, []);

  const rolesPresent = useMemo(() => {
    const seen = new Map<string, string>();
    list.forEach((m) => seen.set(m.role, roleLabel(m.role)));
    return Array.from(seen.entries()).sort((a, b) => a[1].localeCompare(b[1]));
  }, [list]);

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    return list.filter((m) => {
      if (q && !`${m.name} ${m.email}`.toLowerCase().includes(q)) return false;
      if (roleFilter !== "all" && m.role !== roleFilter) return false;
      if (statusFilter !== "all" && (m.status ?? "active") !== statusFilter) return false;
      return true;
    });
  }, [list, search, roleFilter, statusFilter]);

  async function act(member: StaffMemberItem, body: Parameters<typeof updateStaffMember>[1], confirmText?: string) {
    if (confirmText && !window.confirm(confirmText)) return;
    setBusyId(member.id);
    setActionError(null);
    try {
      const r = await updateStaffMember(member.id, body);
      if (r.temporary_password) {
        setNotice(`New temporary password for ${member.name}: ${r.temporary_password} (shown once, share securely)`);
      } else {
        setNotice("Updated.");
      }
      await load();
    } catch (e) {
      setActionError(e instanceof Error ? e.message : "Update failed.");
    } finally {
      setBusyId(null);
      setOpenMenu(null);
    }
  }

  async function remove(member: StaffMemberItem) {
    if (!window.confirm(`Permanently delete ${member.name} (${member.email})? This removes the whole record and cannot be undone. Deactivate instead to keep it.`)) return;
    setBusyId(member.id);
    setActionError(null);
    try {
      await deleteStaffMember(member.id);
      setNotice(`${member.name} deleted.`);
      setDetail(null);
      await load();
    } catch (e) {
      setActionError(e instanceof Error ? e.message : "Delete failed.");
    } finally {
      setBusyId(null);
      setOpenMenu(null);
    }
  }

  if (loading) {
    return <p className={`p-4 text-[13px] ${mutedCls}`}>Loading…</p>;
  }

  if (!isAdmin) {
    return (
      <div className="space-y-4">
        <div className="flex items-center justify-between pb-2 border-b border-terminal-border ">
          <div>
            <h2 className="text-[18px] font-semibold text-terminal-primary ">Staff &amp; permissions</h2>
          </div>
        </div>
        <p className="terminal-panel p-4 text-[13px] text-terminal-primary ">
          This page is for administrators. Ask an admin to change team access.
        </p>
      </div>
    );
  }

  return (
    <div className="space-y-4 pb-12">
      <div className="flex flex-wrap items-start justify-between gap-3 pb-2 border-b border-terminal-border ">
        <div>
          <h2 className="text-[18px] font-semibold text-terminal-primary ">Staff &amp; permissions</h2>
        </div>
        <button type="button" onClick={() => setDrawer({ mode: "create" })} className="terminal-btn-accent">
          + Add staff
        </button>
      </div>

      {notice && (
        <div role="status" className=" border border-[#C5DDF7] bg-terminal-accentBg dark:border-[#1F4A74] dark:bg-[#0F2A45] px-3 py-2 text-[13px] text-terminal-primary  break-all">
          {notice}{" "}
          <button type="button" onClick={() => setNotice(null)} className="ml-2 underline">
            dismiss
          </button>
        </div>
      )}
      {actionError && (
        <p role="alert" className="text-[13px] font-medium text-rose-700 dark:text-rose-300">
          {actionError}
        </p>
      )}

      <div className="flex flex-wrap gap-3">
        <div className="relative min-w-[14rem] max-w-xl flex-1">
          <span aria-hidden className="pointer-events-none absolute left-2.5 top-1/2 -translate-y-1/2 text-terminal-secondary">⌕</span>
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search staff"
            autoComplete="off"
            aria-label="Search staff"
            className="terminal-input w-full pl-8"
          />
        </div>
        <select value={roleFilter} onChange={(e) => setRoleFilter(e.target.value)} aria-label="Filter by role" className="terminal-input">
          <option value="all">All roles</option>
          {rolesPresent.map(([value, label]) => (
            <option key={value} value={value}>
              {label}
            </option>
          ))}
        </select>
        <select value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)} aria-label="Filter by status" className="terminal-input">
          <option value="all">All statuses</option>
          <option value="active">Active</option>
          <option value="inactive">Inactive</option>
        </select>
      </div>

      <p className={`text-[13px] ${mutedCls}`}>
        {loadingList ? "Loading staff…" : `${filtered.length} staff member${filtered.length === 1 ? "" : "s"}`}
      </p>

      {loadError ? (
        <p role="alert" className="text-[13px] font-medium text-rose-700 dark:text-rose-300">
          {loadError}
        </p>
      ) : (
        <div className="terminal-panel overflow-x-auto">
          <table className="terminal-table min-w-[720px]">
            <thead>
              <tr>
                <th>Staff member</th>
                <th>Role</th>
                <th>Page access</th>
                <th>Status</th>
                <th className="text-right">Actions</th>
              </tr>
            </thead>
            <tbody>
              {filtered.map((m) => {
                const inactive = m.status === "inactive";
                return (
                  <tr key={m.id}>
                    <td>
                      <button type="button" onClick={() => setDetail(m)} className="flex items-center gap-2.5 text-left">
                        <Avatar name={m.name} />
                        <span className="font-medium text-terminal-accent  hover:underline">{m.name}</span>
                      </button>
                      <span className={`block pl-[46px] text-[11px] ${mutedCls} break-all`}>{m.email}</span>
                    </td>
                    <td>{roleLabel(m.role)}</td>
                    <td title={accessSummary(m)} className="max-w-[320px] truncate">
                      {accessSummary(m)}
                    </td>
                    <td className="whitespace-nowrap">
                      <span aria-hidden className={`mr-1.5 inline-block h-2 w-2 rounded-full ${inactive ? "bg-[#9AA6B8]" : "bg-[#1A9E32]"}`} />
                      {inactive ? "Inactive" : "Active"}
                    </td>
                    <td className="text-right">
                      <div className="inline-block" data-staff-menu>
                        <button
                          type="button"
                          aria-haspopup="true"
                          aria-expanded={openMenu?.id === m.id}
                          onClick={(e) => {
                            const b = e.currentTarget.getBoundingClientRect();
                            const { clientWidth: w, clientHeight: h } = document.documentElement; // excludes scrollbars
                            const up = h - b.bottom < 280;
                            const style = { right: w - b.right, ...(up ? { bottom: h - b.top + 4 } : { top: b.bottom + 4 }) };
                            setOpenMenu((cur) => (cur?.id === m.id ? null : { id: m.id, style }));
                          }}
                          className="terminal-btn"
                        >
                          Manage ▾
                        </button>
                        {openMenu?.id === m.id && createPortal(
                          // Portal: row animations and the scrolling panel would otherwise cover and clip the menu.
                          <div role="menu" data-staff-menu style={openMenu.style} className="fixed z-50 w-48  border border-terminal-border  bg-terminal-surface  p-1 text-left shadow-xl">
                            <DropdownClose onClose={() => setOpenMenu(null)} />
                            <button type="button" role="menuitem" onClick={() => { setDetail(m); setOpenMenu(null); }} className="block w-full  px-3 py-2 text-left text-[13px] hover:bg-terminal-surface ">
                              View details
                            </button>
                            <button type="button" role="menuitem" onClick={() => { setDrawer({ mode: "edit", member: m }); setOpenMenu(null); }} className="block w-full  px-3 py-2 text-left text-[13px] hover:bg-terminal-surface ">
                              Edit details &amp; access
                            </button>
                            <button
                              type="button"
                              role="menuitem"
                              disabled={busyId === m.id}
                              onClick={() =>
                                act(
                                  m,
                                  { status: inactive ? "active" : "inactive" },
                                  inactive ? undefined : `Deactivate ${m.name}? They will be signed out.`,
                                )
                              }
                              className="block w-full  px-3 py-2 text-left text-[13px] hover:bg-terminal-surface  disabled:opacity-50"
                            >
                              {inactive ? "Activate" : "Deactivate"}
                            </button>
                            <button
                              type="button"
                              role="menuitem"
                              disabled={busyId === m.id}
                              onClick={() => act(m, { reset_password: true }, `Reset password for ${m.name}? They will be signed out.`)}
                              className="block w-full  px-3 py-2 text-left text-[13px] hover:bg-terminal-surface  disabled:opacity-50"
                            >
                              Reset password
                            </button>
                            <button
                              type="button"
                              role="menuitem"
                              disabled={busyId === m.id || m.id === customer?.id}
                              onClick={() => remove(m)}
                              className="block w-full  px-3 py-2 text-left text-[13px] text-rose-700 dark:text-rose-300 hover:bg-terminal-surface  disabled:opacity-50"
                            >
                              Delete record
                            </button>
                          </div>,
                          document.body,
                        )}
                      </div>
                    </td>
                  </tr>
                );
              })}
              {!loadingList && filtered.length === 0 && (
                <tr>
                  <td colSpan={5} className="py-8 text-center">
                    {list.length === 0 ? (
                      <span>
                        No staff members yet.{" "}
                        <button type="button" onClick={() => setDrawer({ mode: "create" })} className="text-terminal-accent  hover:underline">
                          Add staff
                        </button>
                      </span>
                    ) : (
                      <span>
                        No staff members match those filters.{" "}
                        <button
                          type="button"
                          onClick={() => {
                            setSearch("");
                            setRoleFilter("all");
                            setStatusFilter("all");
                          }}
                          className="text-terminal-accent  hover:underline"
                        >
                          Clear filters
                        </button>
                      </span>
                    )}
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      )}

      <p className={`flex items-center gap-1.5 text-[12px] ${mutedCls}`}>
        <span aria-hidden>ⓘ</span> Open a staff member to view contact details and access.
      </p>

      {detail && (
        <DetailPanel
          member={detail}
          onClose={() => setDetail(null)}
          onReset={async () => {
            await act(detail, { reset_password: true }, `Reset password for ${detail.name}? They will be signed out.`);
            setDetail(null);
          }}
        />
      )}
      {drawer && (
        <StaffDrawer
          mode={drawer.mode}
          member={drawer.member}
          onClose={() => setDrawer(null)}
          onDone={(msg) => {
            setNotice(msg);
            setDrawer(null);
            load();
          }}
        />
      )}
    </div>
  );
}
