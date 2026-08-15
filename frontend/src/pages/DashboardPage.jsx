import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Link } from "react-router-dom";

import Skeleton from "../components/Skeleton";
import AppLayout from "../layouts/AppLayout";
import * as dashboardService from "../services/dashboardService";
import * as orgService from "../services/organizationService";
import { useAuthStore } from "../store/authStore";

const STATUS_COLORS = {
  TODO: "#94a3b8",
  IN_PROGRESS: "#3d6bfa",
  IN_REVIEW: "#f59e0b",
  DONE: "#22c55e",
};

const PRIORITY_COLORS = {
  LOW: "#94a3b8",
  MEDIUM: "#3d6bfa",
  HIGH: "#f59e0b",
  CRITICAL: "#ef4444",
};

function StatCard({ label, value }) {
  return (
    <div className="rounded-xl border border-slate-200 p-4 dark:border-slate-800">
      <div className="text-xs text-slate-500 dark:text-slate-400">{label}</div>
      <div className="mt-1 text-2xl font-bold">{value ?? "—"}</div>
    </div>
  );
}

export default function DashboardPage() {
  const user = useAuthStore((s) => s.user);
  const [orgId, setOrgId] = useState(null);

  const { data: organizations } = useQuery({
    queryKey: ["organizations"],
    queryFn: orgService.listOrganizations,
  });

  const activeOrgId = orgId || organizations?.[0]?.id;

  const { data: stats, isLoading } = useQuery({
    queryKey: ["dashboard-stats", activeOrgId],
    queryFn: () => dashboardService.getDashboardStats({ organization: activeOrgId }),
    enabled: !!activeOrgId,
  });

  const statusChartData = stats
    ? Object.entries(stats.tasks_by_status).map(([status, count]) => ({ status, count }))
    : [];
  const priorityChartData = stats
    ? Object.entries(stats.tasks_by_priority).map(([priority, count]) => ({ priority, count }))
    : [];

  if (organizations && organizations.length === 0) {
    return (
      <AppLayout>
        <div className="mx-auto max-w-3xl px-4 py-10">
          <h1 className="mb-2 text-2xl font-bold">Welcome, {user?.name}</h1>
          <p className="text-slate-500 dark:text-slate-400">
            Create an{" "}
            <Link to="/organizations" className="text-brand-600 hover:underline dark:text-brand-400">
              organization
            </Link>{" "}
            to see your dashboard.
          </p>
        </div>
      </AppLayout>
    );
  }

  return (
    <AppLayout>
      <div className="mx-auto max-w-5xl px-4 py-10">
        <div className="mb-6 flex flex-wrap items-center justify-between gap-3">
          <h1 className="text-2xl font-bold">Dashboard</h1>
          {organizations?.length > 1 && (
            <select
              value={activeOrgId || ""}
              onChange={(e) => setOrgId(e.target.value)}
              className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm dark:border-slate-700 dark:bg-slate-800"
            >
              {organizations.map((org) => (
                <option key={org.id} value={org.id}>
                  {org.name}
                </option>
              ))}
            </select>
          )}
        </div>

        {isLoading ? (
          <div className="grid grid-cols-2 gap-4 sm:grid-cols-4">
            {Array.from({ length: 8 }).map((_, i) => (
              <Skeleton key={i} className="h-20 w-full" />
            ))}
          </div>
        ) : (
          <>
            <div className="grid grid-cols-2 gap-4 sm:grid-cols-4">
              <StatCard label="Total projects" value={stats?.total_projects} />
              <StatCard label="Active projects" value={stats?.active_projects} />
              <StatCard label="Total tasks" value={stats?.total_tasks} />
              <StatCard label="Completed tasks" value={stats?.completed_tasks} />
              <StatCard label="Pending tasks" value={stats?.pending_tasks} />
              <StatCard label="Overdue tasks" value={stats?.overdue_tasks} />
              <StatCard label="Assigned to me" value={stats?.assigned_to_me} />
            </div>

            <div className="mt-8 grid gap-6 md:grid-cols-2">
              <div className="rounded-xl border border-slate-200 p-4 dark:border-slate-800">
                <h2 className="mb-3 text-sm font-semibold text-slate-700 dark:text-slate-300">
                  Tasks by status
                </h2>
                <ResponsiveContainer width="100%" height={220}>
                  <PieChart>
                    <Pie
                      data={statusChartData}
                      dataKey="count"
                      nameKey="status"
                      cx="50%"
                      cy="50%"
                      outerRadius={80}
                      label
                    >
                      {statusChartData.map((entry) => (
                        <Cell key={entry.status} fill={STATUS_COLORS[entry.status] || "#94a3b8"} />
                      ))}
                    </Pie>
                    <Tooltip />
                    <Legend />
                  </PieChart>
                </ResponsiveContainer>
              </div>

              <div className="rounded-xl border border-slate-200 p-4 dark:border-slate-800">
                <h2 className="mb-3 text-sm font-semibold text-slate-700 dark:text-slate-300">
                  Tasks by priority
                </h2>
                <ResponsiveContainer width="100%" height={220}>
                  <BarChart data={priorityChartData}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis dataKey="priority" fontSize={12} />
                    <YAxis fontSize={12} allowDecimals={false} />
                    <Tooltip />
                    <Bar dataKey="count">
                      {priorityChartData.map((entry) => (
                        <Cell key={entry.priority} fill={PRIORITY_COLORS[entry.priority] || "#3d6bfa"} />
                      ))}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="mt-8 grid gap-6 md:grid-cols-2">
              <div className="rounded-xl border border-slate-200 p-4 dark:border-slate-800">
                <h2 className="mb-3 text-sm font-semibold text-slate-700 dark:text-slate-300">
                  Project progress
                </h2>
                <div className="flex flex-col gap-3">
                  {stats?.project_progress.map((p) => (
                    <div key={p.project_id}>
                      <div className="mb-1 flex justify-between text-xs text-slate-500 dark:text-slate-400">
                        <span>{p.project_name}</span>
                        <span>{p.progress_percent}%</span>
                      </div>
                      <div className="h-2 w-full overflow-hidden rounded-full bg-slate-100 dark:bg-slate-800">
                        <div
                          className="h-full bg-brand-500"
                          style={{ width: `${p.progress_percent}%` }}
                        />
                      </div>
                    </div>
                  ))}
                  {stats?.project_progress.length === 0 && (
                    <p className="text-xs text-slate-400">No projects yet.</p>
                  )}
                </div>
              </div>

              <div className="rounded-xl border border-slate-200 p-4 dark:border-slate-800">
                <h2 className="mb-3 text-sm font-semibold text-slate-700 dark:text-slate-300">
                  Team productivity
                </h2>
                <div className="flex flex-col gap-2">
                  {stats?.team_productivity.map((t) => (
                    <div key={t.assignee__id} className="flex justify-between text-sm">
                      <span>{t.assignee__name}</span>
                      <span className="text-slate-500 dark:text-slate-400">
                        {t.completed_count} completed
                      </span>
                    </div>
                  ))}
                  {stats?.team_productivity.length === 0 && (
                    <p className="text-xs text-slate-400">No completed tasks yet.</p>
                  )}
                </div>
              </div>
            </div>

            <div className="mt-8">
              <h2 className="mb-3 text-sm font-semibold text-slate-700 dark:text-slate-300">
                Recent activity
              </h2>
              <div className="flex flex-col gap-1">
                {stats?.recent_activity.map((a) => (
                  <p key={a.id} className="text-sm text-slate-600 dark:text-slate-300">
                    {a.description}
                  </p>
                ))}
                {stats?.recent_activity.length === 0 && (
                  <p className="text-xs text-slate-400">No activity yet.</p>
                )}
              </div>
            </div>
          </>
        )}
      </div>
    </AppLayout>
  );
}
