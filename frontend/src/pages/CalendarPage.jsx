import { useQuery } from "@tanstack/react-query";
import { ChevronLeft, ChevronRight } from "lucide-react";
import { useMemo, useState } from "react";
import { useParams } from "react-router-dom";

import TaskDetailModal from "../components/TaskDetailModal";
import AppLayout from "../layouts/AppLayout";
import * as taskService from "../services/taskService";

const WEEKDAYS = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];

function toISODate(date) {
  return date.toISOString().slice(0, 10);
}

function buildMonthGrid(year, month) {
  const firstDay = new Date(year, month, 1);
  const startOffset = firstDay.getDay();
  const gridStart = new Date(year, month, 1 - startOffset);

  const days = [];
  for (let i = 0; i < 42; i++) {
    const date = new Date(gridStart);
    date.setDate(gridStart.getDate() + i);
    days.push(date);
  }
  return days;
}

export default function CalendarPage() {
  const { orgId } = useParams();
  const [cursor, setCursor] = useState(() => new Date());
  const [activeTaskId, setActiveTaskId] = useState(null);
  const [activeProjectId, setActiveProjectId] = useState(null);

  const year = cursor.getFullYear();
  const month = cursor.getMonth();
  const days = useMemo(() => buildMonthGrid(year, month), [year, month]);

  const rangeStart = toISODate(days[0]);
  const rangeEnd = toISODate(days[days.length - 1]);

  const { data: tasksData, isLoading } = useQuery({
    queryKey: ["calendar-tasks", orgId, rangeStart, rangeEnd],
    queryFn: () =>
      taskService.listTasks({
        organization: orgId,
        due_after: rangeStart,
        due_before: rangeEnd,
      }),
    enabled: !!orgId,
  });

  const tasks = tasksData?.results || tasksData || [];

  const tasksByDate = useMemo(() => {
    const map = {};
    for (const task of tasks) {
      if (!task.due_date) continue;
      if (!map[task.due_date]) map[task.due_date] = [];
      map[task.due_date].push(task);
    }
    return map;
  }, [tasks]);

  const today = toISODate(new Date());

  return (
    <AppLayout>
      <div className="mx-auto max-w-5xl px-4 py-10">
        <div className="mb-6 flex items-center justify-between">
          <h1 className="text-2xl font-bold">Calendar</h1>
          <div className="flex items-center gap-3">
            <button
              onClick={() => setCursor(new Date(year, month - 1, 1))}
              className="rounded-lg border border-slate-300 p-1.5 hover:bg-slate-50 dark:border-slate-700 dark:hover:bg-slate-800"
              aria-label="Previous month"
            >
              <ChevronLeft size={16} />
            </button>
            <span className="w-32 text-center text-sm font-medium">
              {cursor.toLocaleString("default", { month: "long", year: "numeric" })}
            </span>
            <button
              onClick={() => setCursor(new Date(year, month + 1, 1))}
              className="rounded-lg border border-slate-300 p-1.5 hover:bg-slate-50 dark:border-slate-700 dark:hover:bg-slate-800"
              aria-label="Next month"
            >
              <ChevronRight size={16} />
            </button>
          </div>
        </div>

        {isLoading ? (
          <p className="text-sm text-slate-400">Loading…</p>
        ) : (
          <div className="grid grid-cols-7 gap-px overflow-hidden rounded-xl border border-slate-200 bg-slate-200 dark:border-slate-800 dark:bg-slate-800">
            {WEEKDAYS.map((d) => (
              <div
                key={d}
                className="bg-slate-50 px-2 py-1.5 text-center text-xs font-medium text-slate-500 dark:bg-slate-900 dark:text-slate-400"
              >
                {d}
              </div>
            ))}
            {days.map((date) => {
              const iso = toISODate(date);
              const inMonth = date.getMonth() === month;
              const dayTasks = tasksByDate[iso] || [];
              return (
                <div
                  key={iso}
                  className={`min-h-[90px] bg-white p-1.5 dark:bg-slate-900 ${
                    inMonth ? "" : "opacity-40"
                  }`}
                >
                  <div
                    className={`mb-1 text-xs ${
                      iso === today
                        ? "flex h-5 w-5 items-center justify-center rounded-full bg-brand-600 font-semibold text-white"
                        : "text-slate-500 dark:text-slate-400"
                    }`}
                  >
                    {date.getDate()}
                  </div>
                  <div className="flex flex-col gap-1">
                    {dayTasks.slice(0, 3).map((task) => (
                      <button
                        key={task.id}
                        onClick={() => {
                          setActiveProjectId(task.project);
                          setActiveTaskId(task.id);
                        }}
                        className="truncate rounded bg-brand-50 px-1.5 py-0.5 text-left text-[11px] text-brand-700 hover:bg-brand-100 dark:bg-brand-900/30 dark:text-brand-300"
                      >
                        {task.title}
                      </button>
                    ))}
                    {dayTasks.length > 3 && (
                      <span className="text-[10px] text-slate-400">+{dayTasks.length - 3} more</span>
                    )}
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>

      <TaskDetailModal
        taskId={activeTaskId}
        projectId={activeProjectId}
        canDelete={false}
        onClose={() => setActiveTaskId(null)}
      />
    </AppLayout>
  );
}
