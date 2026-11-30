import { useEffect, useState } from "react";
import { Bell, ChevronLeft, ChevronRight, FileText, LayoutDashboard, LogOut, Menu, Moon, Settings, ShieldCheck, Sun, Users, X, Scale, ClipboardList, BookOpen, BrainCircuit } from "lucide-react";
import { NavLink, Outlet, useNavigate } from "react-router-dom";

import { useAuth } from "@/auth/use-auth";
import { useDashboard } from "@/hooks/use-dashboard";
import type { Role } from "@/lib/api";
import { cn } from "@/lib/utils";

const navigation: Array<{ label: string; to: string; icon: typeof LayoutDashboard; roles: Role[] }> = [
  { label: "Dashboard", to: "/dashboard", icon: LayoutDashboard, roles: ["admin", "provider", "reviewer"] },
  { label: "Patients", to: "/patients", icon: Users, roles: ["admin", "provider", "reviewer"] },
  { label: "Documents", to: "/upload", icon: FileText, roles: ["admin", "provider"] },
  { label: "Clinical Review", to: "/upload", icon: BrainCircuit, roles: ["admin", "provider", "reviewer"] },
  { label: "Policy Interpretation", to: "/policies", icon: BookOpen, roles: ["admin", "provider", "reviewer"] },
  { label: "Prior Authorizations", to: "/authorizations", icon: ClipboardList, roles: ["admin", "provider", "reviewer"] },
  { label: "Appeals", to: "/appeals", icon: Scale, roles: ["admin", "provider", "reviewer"] },
  { label: "Users", to: "/users", icon: Users, roles: ["admin"] },
  { label: "Analytics", to: "/analytics", icon: LayoutDashboard, roles: ["admin", "provider", "reviewer", "auditor"] },
  { label: "Settings", to: "/settings", icon: Settings, roles: ["admin"] },
];

function Sidebar({ collapsed, onNavigate }: { collapsed: boolean; onNavigate?: () => void }) {
  const { user, logout } = useAuth();
  return <nav className={cn("flex h-full flex-col border-r bg-white p-4 transition-all dark:bg-slate-950", collapsed ? "w-20" : "w-64")} aria-label="Main navigation">
    <div className="mb-8 flex items-center gap-3 px-2 text-slate-900 dark:text-white"><span className="grid size-9 shrink-0 place-items-center rounded-lg bg-blue-600 text-white"><ShieldCheck size={21} /></span>{!collapsed && <span className="font-semibold leading-tight">Prior Authorization<br />Assistant</span>}</div>
    <div className="space-y-1">{navigation.filter((item) => user && item.roles.includes(user.role)).map(({ label, to, icon: Icon }) => <NavLink key={to} to={to} onClick={onNavigate} title={collapsed ? label : undefined} className={({ isActive }) => cn("flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-colors", isActive ? "bg-blue-50 text-blue-700 dark:bg-blue-950 dark:text-blue-200" : "text-slate-600 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-800")}><Icon size={18} /><span className={cn(collapsed && "sr-only")}>{label}</span></NavLink>)}</div>
    <div className="mt-auto border-t pt-4"><div className={cn("px-2", collapsed && "sr-only")}><p className="truncate text-sm font-medium text-slate-800 dark:text-white">{user?.full_name}</p><p className="text-xs capitalize text-slate-500">{user?.role}</p></div><button onClick={() => void logout()} title="Log out" className="mt-3 flex w-full items-center gap-3 rounded-lg px-3 py-2 text-sm text-slate-600 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-800"><LogOut size={17} /><span className={cn(collapsed && "sr-only")}>Log out</span></button></div>
  </nav>;
}

export function AppShell() {
  const [mobileOpen, setMobileOpen] = useState(false); const [collapsed, setCollapsed] = useState(false); const [dark, setDark] = useState(() => localStorage.getItem("theme") === "dark"); const [notificationsOpen, setNotificationsOpen] = useState(false); const [globalSearch, setGlobalSearch] = useState("");
  const { user, accessToken } = useAuth(); const { data: dashboard } = useDashboard(accessToken); const navigate = useNavigate();
  useEffect(() => { document.documentElement.classList.toggle("dark", dark); localStorage.setItem("theme", dark ? "dark" : "light"); }, [dark]);
  const sidebarWidth = collapsed ? "lg:ml-20" : "lg:ml-64";
  return <div className="min-h-screen bg-slate-50 dark:bg-slate-900"><aside className="fixed inset-y-0 left-0 z-30 hidden lg:block"><Sidebar collapsed={collapsed} /></aside><header className={cn("sticky top-0 z-20 flex h-16 items-center gap-3 border-b bg-white px-4 dark:bg-slate-950", sidebarWidth)}><button className="rounded-md p-2 hover:bg-slate-100 lg:hidden" onClick={() => setMobileOpen(true)} aria-label="Open navigation"><Menu /></button><button className="hidden rounded-md p-2 hover:bg-slate-100 lg:inline-flex dark:hover:bg-slate-800" onClick={() => setCollapsed((value) => !value)} aria-label="Toggle sidebar">{collapsed ? <ChevronRight size={18} /> : <ChevronLeft size={18} />}</button><form className="hidden max-w-md flex-1 md:block" onSubmit={(event) => { event.preventDefault(); navigate(`/dashboard?search=${encodeURIComponent(globalSearch)}`); }}><input value={globalSearch} onChange={(event) => setGlobalSearch(event.target.value)} aria-label="Global search" placeholder="Search patient, MRN, insurance, authorization, or document" className="w-full rounded-lg border bg-slate-50 px-3 py-2 text-sm dark:bg-slate-900" /></form><div className="ml-auto flex items-center gap-2"><button onClick={() => setDark((value) => !value)} className="rounded-lg p-2 hover:bg-slate-100 dark:hover:bg-slate-800" aria-label="Toggle dark mode">{dark ? <Sun size={18} /> : <Moon size={18} />}</button><button onClick={() => setNotificationsOpen((value) => !value)} className="relative rounded-lg p-2 hover:bg-slate-100 dark:hover:bg-slate-800" aria-label="Open notifications"><Bell size={18} />{(dashboard?.unread_notification_count ?? 0) > 0 && <span className="absolute -right-1 -top-1 grid min-w-4 place-items-center rounded-full bg-emerald-500 px-1 text-[10px] text-white">{dashboard?.unread_notification_count}</span>}</button><div className="hidden border-l pl-3 text-right sm:block"><p className="text-sm font-medium">{user?.full_name}</p><p className="text-xs capitalize text-slate-500">{user?.role}</p></div></div>{notificationsOpen && <div className="absolute right-4 top-14 w-80 rounded-xl border bg-white p-4 shadow-xl dark:bg-slate-950"><p className="text-sm font-semibold">Notifications</p>{dashboard?.notifications.length ? <ul className="mt-3 space-y-3">{dashboard.notifications.slice(0, 5).map((item) => <li key={item.id}><p className="text-sm font-medium">{item.action}</p><p className="truncate text-xs text-slate-500">{item.resource}</p></li>)}</ul> : <p className="mt-3 text-sm text-slate-500">No data available</p>}<button onClick={() => { setNotificationsOpen(false); navigate("/dashboard"); }} className="mt-3 text-sm font-medium text-blue-700">Open dashboard</button></div>}</header>{mobileOpen && <div className="fixed inset-0 z-40 lg:hidden"><button className="absolute inset-0 bg-slate-950/30" onClick={() => setMobileOpen(false)} aria-label="Close navigation" /><div className="relative h-full w-64 shadow-xl"><Sidebar collapsed={false} onNavigate={() => setMobileOpen(false)} /></div><button className="absolute left-64 top-4 rounded-md bg-white p-2 shadow" onClick={() => setMobileOpen(false)} aria-label="Close navigation"><X /></button></div>}<main className={cn("mx-auto max-w-[1600px] p-4 md:p-6", sidebarWidth)}><Outlet /></main></div>;
}
