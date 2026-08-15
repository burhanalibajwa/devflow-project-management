import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { useParams } from "react-router-dom";

import Skeleton from "../components/Skeleton";
import AppLayout from "../layouts/AppLayout";
import * as dashboardService from "../services/dashboardService";
import * as projectService from "../services/projectService";

export default function ReportsPage() {
  const { orgId } = useParams();
  const [projectId, setProjectId] = useState("");

  const { data: projectsData } = useQuery({
    queryKey: ["projects", orgId],
    queryFn: () => projectService.listProjects({ organization: orgId }),
  });
  const projects = projectsData?.results || projectsData || [];

  const filters = projectId ? { project: projectId } : { organization: orgId };

  const { data: completion, isLoading: l1 } = useQuery({
    queryKey: ["report-completion", orgId, projectId],
    queryFn: () => dashboardService.getTaskCompletionReport(filters),
  });

  const { data: progress, isLoading: l2 } = useQuery({
    queryKey: ["report-progress", orgId],
    queryFn: () => dashboardService.getProjectProgressReport({ organization: orgId }),
  });

  const { data: productivity, isLoading: l3 } = useQuery({
    queryKey: ["report-productivity", orgId, projectId],
    queryFn: () => dashboardService.getTeamProductivityReport(filters),
  });

  const { data: overdue, isLoading: l4 } = useQuery({
    queryKey: ["report-overdue", orgId, projectId],
    queryFn: () => dashboardService.getOverdueTasksReport(filters),
  });

  const { data: priorityDist, isLoading: l5 } = useQuery({
    queryKey: ["report-priority", orgId, projectId],
    queryFn: () => dashboardService.getPriorityDistributionReport(filters),
  });

  const { data: statusDist, isLoading: l6 } = useQuery({
    queryKey: ["report-status", orgId, projectId],
    queryFn: () => dashboardService.getStatusDistributionReport(filters),
  });

  return (
    <AppLayout>
      <div className="mx-auto max-w-4xl px-4 py-10">
        <div className="mb-6 flex items-center justify-between">
          <h1 className="text-2xl font-bold">Reports</h1>
          <select
            value={projectId}
            onChange={(e) => setProjectId(e.target.value)}
            className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm dark:border-slate-700 dark:bg-slate-800"
          >
            <option value="">All projects</option>
            {projects.map((p) => (
              <option key={p.id} value={p.id}>
                {p.name}
              </option>
            ))}
          </select>
        </div>

        <div className="grid gap-6 md:grid-cols-2">
          <div className="rounded-xl border border-slate-200 p-4 dark:border-slate-800">
            <h2 className="mb-2 text-sm font-semibold text-slate-700 dark:text-slate-300">
              Task completion
            </h2>
            {l1 ? (
              <Skeleton className="h-16 w-full" />
            ) : (
              <div className="text-3xl font-bold text-brand-600 dark:text-brand-400">
                {completion?.completion_rate_percent}%
                <span className="ml-2 text-sm font-normal text-slate-400">
                  {completion?.completed_tasks}/{completion?.total_tasks} tasks
                </span>
              </div>
            )}
          </div>

          <div className="rounded-xl border border-slate-200 p-4 dark:border-slate-800">
            <h2 className="mb-2 text-sm font-semibold text-slate-700 dark:text-slate-300">
              Status distribution
            </h2>
            {l6 ? (
              <Skeleton className="h-16 w-full" />
            ) : (
              <div className="flex flex-col gap-1 text-sm">
                {Object.entries(statusDist || {}).map(([status, count]) => (
                  <div key={status} className="flex justify-between">
                    <span>{status.replace("_", " ")}</span>
                    <span className="text-slate-500 dark:text-slate-400">{count}</span>
                  </div>
                ))}
              </div>
            )}
          </div>

          <div className="rounded-xl border border-slate-200 p-4 dark:border-slate-800">
            <h2 className="mb-2 text-sm font-semibold text-slate-700 dark:text-slate-300">
              Priority distribution
            </h2>
            {l5 ? (
              <Skeleton className="h-16 w-full" />
            ) : (
              <div className="flex flex-col gap-1 text-sm">
                {Object.entries(priorityDist || {}).map(([priority, count]) => (
                  <div key={priority} className="flex justify-between">
                    <span>{priority}</span>
                    <span className="text-slate-500 dark:text-slate-400">{count}</span>
                  </div>
                ))}
              </div>
            )}
          </div>

          <div className="rounded-xl border border-slate-200 p-4 dark:border-slate-800">
            <h2 className="mb-2 text-sm font-semibold text-slate-700 dark:text-slate-300">
              Team productivity
            </h2>
            {l3 ? (
              <Skeleton className="h-16 w-full" />
            ) : (
              <div className="flex flex-col gap-1 text-sm">
                {productivity?.length === 0 && (
                  <p className="text-xs text-slate-400">No completed tasks yet.</p>
                )}
                {productivity?.map((p) => (
                  <div key={p.assignee__id} className="flex justify-between">
                    <span>{p.assignee__name}</span>
                    <span className="text-slate-500 dark:text-slate-400">{p.completed_count}</span>
                  </div>
                ))}
              </div>
            )}
          </div>

          <div className="rounded-xl border border-slate-200 p-4 dark:border-slate-800 md:col-span-2">
            <h2 className="mb-2 text-sm font-semibold text-slate-700 dark:text-slate-300">
              Project progress
            </h2>
            {l2 ? (
              <Skeleton className="h-24 w-full" />
            ) : (
              <div className="flex flex-col gap-3">
                {progress?.map((p) => (
                  <div key={p.project_id}>
                    <div className="mb-1 flex justify-between text-xs text-slate-500 dark:text-slate-400">
                      <span>{p.project_name}</span>
                      <span>
                        {p.completed_tasks}/{p.total_tasks} ({p.progress_percent}%)
                      </span>
                    </div>
                    <div className="h-2 w-full overflow-hidden rounded-full bg-slate-100 dark:bg-slate-800">
                      <div className="h-full bg-brand-500" style={{ width: `${p.progress_percent}%` }} />
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>

          <div className="rounded-xl border border-slate-200 p-4 dark:border-slate-800 md:col-span-2">
            <h2 className="mb-2 text-sm font-semibold text-slate-700 dark:text-slate-300">
              Overdue tasks
            </h2>
            {l4 ? (
              <Skeleton className="h-16 w-full" />
            ) : overdue?.length === 0 ? (
              <p className="text-xs text-slate-400">No overdue tasks. Nice.</p>
            ) : (
              <div className="flex flex-col gap-1.5 text-sm">
                {overdue?.map((t) => (
                  <div key={t.id} className="flex justify-between">
                    <span>{t.title}</span>
                    <span className="text-red-500">{t.due_date}</span>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>
    </AppLayout>
  );
}
