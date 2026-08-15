import { DragDropContext, Droppable } from "@hello-pangea/dnd";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Plus } from "lucide-react";
import { useMemo, useState } from "react";
import toast from "react-hot-toast";
import { Link, useParams } from "react-router-dom";

import Skeleton from "../components/Skeleton";
import TaskCard from "../components/TaskCard";
import TaskDetailModal from "../components/TaskDetailModal";
import AppLayout from "../layouts/AppLayout";
import * as projectService from "../services/projectService";
import * as taskService from "../services/taskService";
import { useAuthStore } from "../store/authStore";

const COLUMNS = [
  { key: "TODO", label: "To Do" },
  { key: "IN_PROGRESS", label: "In Progress" },
  { key: "IN_REVIEW", label: "In Review" },
  { key: "DONE", label: "Done" },
];

export default function KanbanBoardPage() {
  const { projectId } = useParams();
  const queryClient = useQueryClient();
  const currentUser = useAuthStore((s) => s.user);

  const [activeTaskId, setActiveTaskId] = useState(null);
  const [quickAddColumn, setQuickAddColumn] = useState(null);
  const [quickAddTitle, setQuickAddTitle] = useState("");

  const { data: project } = useQuery({
    queryKey: ["project", projectId],
    queryFn: () => projectService.getProject(projectId),
  });

  const { data: tasksData, isLoading } = useQuery({
    queryKey: ["tasks", projectId],
    queryFn: () => taskService.listTasks({ project: projectId, ordering: "position" }),
  });

  const tasks = useMemo(() => {
    const list = tasksData?.results || tasksData || [];
    return list;
  }, [tasksData]);

  const columnTasks = useMemo(() => {
    const grouped = { TODO: [], IN_PROGRESS: [], IN_REVIEW: [], DONE: [] };
    for (const task of tasks) {
      if (grouped[task.status]) grouped[task.status].push(task);
    }
    for (const key of Object.keys(grouped)) {
      grouped[key].sort((a, b) => a.position - b.position);
    }
    return grouped;
  }, [tasks]);

  const isManager = project?.project_manager?.id === currentUser?.id;

  const onDragEnd = async (result) => {
    const { destination, source, draggableId } = result;
    if (!destination) return;
    if (destination.droppableId === source.droppableId && destination.index === source.index) return;

    // Optimistic update so the board feels instant.
    const previous = queryClient.getQueryData(["tasks", projectId]);
    queryClient.setQueryData(["tasks", projectId], (old) => {
      const list = [...((old?.results || old) ?? [])];
      const idx = list.findIndex((t) => t.id === draggableId);
      if (idx !== -1) {
        list[idx] = { ...list[idx], status: destination.droppableId, position: destination.index };
      }
      return old?.results ? { ...old, results: list } : list;
    });

    try {
      await taskService.reorderTask(draggableId, {
        status: destination.droppableId,
        position: destination.index,
      });
      queryClient.invalidateQueries({ queryKey: ["tasks", projectId] });
    } catch {
      toast.error("Unable to move task. Reverting.");
      queryClient.setQueryData(["tasks", projectId], previous);
    }
  };

  const onQuickAdd = async (columnKey) => {
    if (!quickAddTitle.trim()) {
      setQuickAddColumn(null);
      return;
    }
    try {
      await taskService.createTask({ project: projectId, title: quickAddTitle, status: columnKey });
      queryClient.invalidateQueries({ queryKey: ["tasks", projectId] });
      setQuickAddTitle("");
      setQuickAddColumn(null);
    } catch {
      toast.error("Unable to create task.");
    }
  };

  return (
    <AppLayout>
      <div className="px-4 py-6 md:px-8">
        <div className="mb-6 flex items-center justify-between">
          <div>
            <Link
              to={`/projects/${projectId}`}
              className="text-xs text-slate-400 hover:underline"
            >
              ← Back to project
            </Link>
            <h1 className="text-2xl font-bold">{project?.name || "Board"}</h1>
          </div>
        </div>

        {isLoading ? (
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {COLUMNS.map((c) => (
              <Skeleton key={c.key} className="h-64 w-full" />
            ))}
          </div>
        ) : (
          <DragDropContext onDragEnd={onDragEnd}>
            <div className="flex gap-4 overflow-x-auto pb-4">
              {COLUMNS.map((column) => (
                <div key={column.key} className="w-72 flex-shrink-0">
                  <div className="mb-3 flex items-center justify-between px-1">
                    <h2 className="text-sm font-semibold text-slate-600 dark:text-slate-300">
                      {column.label}
                    </h2>
                    <span className="rounded-full bg-slate-100 px-2 py-0.5 text-xs text-slate-500 dark:bg-slate-800">
                      {columnTasks[column.key].length}
                    </span>
                  </div>

                  <Droppable droppableId={column.key}>
                    {(provided, snapshot) => (
                      <div
                        ref={provided.innerRef}
                        {...provided.droppableProps}
                        className={`flex min-h-[120px] flex-col gap-2 rounded-lg p-2 transition ${
                          snapshot.isDraggingOver
                            ? "bg-brand-50 dark:bg-brand-900/20"
                            : "bg-slate-100/50 dark:bg-slate-900/40"
                        }`}
                      >
                        {columnTasks[column.key].map((task, index) => (
                          <TaskCard
                            key={task.id}
                            task={task}
                            index={index}
                            onClick={() => setActiveTaskId(task.id)}
                          />
                        ))}
                        {provided.placeholder}

                        {quickAddColumn === column.key ? (
                          <div className="rounded-lg border border-slate-300 bg-white p-2 dark:border-slate-700 dark:bg-slate-900">
                            <input
                              autoFocus
                              value={quickAddTitle}
                              onChange={(e) => setQuickAddTitle(e.target.value)}
                              onKeyDown={(e) => {
                                if (e.key === "Enter") onQuickAdd(column.key);
                                if (e.key === "Escape") setQuickAddColumn(null);
                              }}
                              onBlur={() => onQuickAdd(column.key)}
                              placeholder="Task title…"
                              className="w-full bg-transparent text-sm outline-none"
                            />
                          </div>
                        ) : (
                          <button
                            onClick={() => setQuickAddColumn(column.key)}
                            className="flex items-center gap-1 rounded-lg px-2 py-1.5 text-xs text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800"
                          >
                            <Plus size={14} /> Add task
                          </button>
                        )}
                      </div>
                    )}
                  </Droppable>
                </div>
              ))}
            </div>
          </DragDropContext>
        )}
      </div>

      <TaskDetailModal
        taskId={activeTaskId}
        projectId={projectId}
        canDelete={isManager}
        onClose={() => setActiveTaskId(null)}
      />
    </AppLayout>
  );
}
