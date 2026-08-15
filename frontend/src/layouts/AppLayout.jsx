import {
  Building2,
  LayoutDashboard,
  Menu,
  UserCircle,
  X,
} from "lucide-react";
import { useState } from "react";
import { NavLink } from "react-router-dom";

import GlobalSearchBar from "../components/GlobalSearchBar";
import NotificationBell from "../components/NotificationBell";
import { useAuthStore } from "../store/authStore";

const NAV_ITEMS = [
  { to: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { to: "/organizations", label: "Organizations", icon: Building2 },
  { to: "/profile", label: "Profile", icon: UserCircle },
];

export default function AppLayout({ children }) {
  const [drawerOpen, setDrawerOpen] = useState(false);
  const user = useAuthStore((s) => s.user);
  const logout = useAuthStore((s) => s.logout);

  return (
    <div className="flex min-h-screen bg-slate-50 dark:bg-slate-950">
      {/* Mobile top bar */}
      <div className="fixed inset-x-0 top-0 z-30 flex items-center justify-between border-b border-slate-200 bg-white px-4 py-3 dark:border-slate-800 dark:bg-slate-900 md:hidden">
        <span className="text-lg font-bold text-brand-600 dark:text-brand-400">DevFlow</span>
        <div className="flex items-center gap-1">
          <NotificationBell />
          <button onClick={() => setDrawerOpen(true)} aria-label="Open menu">
            <Menu size={22} />
          </button>
        </div>
      </div>

      {/* Mobile drawer overlay */}
      {drawerOpen && (
        <div
          className="fixed inset-0 z-40 bg-black/40 md:hidden"
          onClick={() => setDrawerOpen(false)}
        />
      )}

      {/* Sidebar (drawer on mobile, static on desktop) */}
      <aside
        className={`fixed inset-y-0 left-0 z-50 w-64 transform border-r border-slate-200 bg-white p-4 transition-transform dark:border-slate-800 dark:bg-slate-900 md:static md:translate-x-0 ${
          drawerOpen ? "translate-x-0" : "-translate-x-full"
        }`}
      >
        <div className="mb-6 flex items-center justify-between">
          <span className="text-xl font-bold text-brand-600 dark:text-brand-400">DevFlow</span>
          <div className="flex items-center gap-1">
            <div className="hidden md:block">
              <NotificationBell />
            </div>
            <button onClick={() => setDrawerOpen(false)} className="md:hidden" aria-label="Close menu">
              <X size={20} />
            </button>
          </div>
        </div>

        <nav className="flex flex-col gap-1">
          {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              onClick={() => setDrawerOpen(false)}
              className={({ isActive }) =>
                `flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition ${
                  isActive
                    ? "bg-brand-50 text-brand-700 dark:bg-brand-900/30 dark:text-brand-300"
                    : "text-slate-600 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-800"
                }`
              }
            >
              <Icon size={18} />
              {label}
            </NavLink>
          ))}
        </nav>

        <div className="absolute bottom-4 left-4 right-4">
          <div className="mb-2 truncate text-sm text-slate-500 dark:text-slate-400">{user?.name}</div>
          <button
            onClick={logout}
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm hover:bg-slate-50 dark:border-slate-700 dark:hover:bg-slate-800"
          >
            Log out
          </button>
        </div>
      </aside>

      <main className="flex-1 pt-14 md:pt-0">
        <div className="hidden items-center justify-end border-b border-slate-200 bg-white px-6 py-2.5 dark:border-slate-800 dark:bg-slate-900 md:flex">
          <GlobalSearchBar />
        </div>
        {children}
      </main>
    </div>
  );
}
