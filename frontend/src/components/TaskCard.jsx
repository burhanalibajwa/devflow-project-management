import { Draggable } from "@hello-pangea/dnd";
import clsx from "clsx";
import { Calendar } from "lucide-react";

const PRIORITY_COLORS = {
  LOW: "bg-slate-100 text-slate-600 dark:bg-slate-800 dark:text-slate-300",
  MEDIUM: "bg-blue-100 text-blue-700 dark:bg-blue-900/40 dark:text-blue-300",
  HIGH: "bg-amber-100 text-amber-700 dark:bg-amber-900/40 dark:text-amber-300",
  CRITICAL: "bg-red-100 text-red-700 dark:bg-red-900/40 dark:text-red-300",
};

export default function TaskCard({ task, index, onClick }) {
  return (
    <Draggable draggableId={task.id} index={index}>
      {(provided, snapshot) => (
        <div
          ref={provided.innerRef}
          {...provided.draggableProps}
          {...provided.dragHandleProps}
          onClick={onClick}
          className={clsx(
            "cursor-pointer rounded-lg border border-slate-200 bg-white p-3 shadow-sm transition dark:border-slate-800 dark:bg-slate-900",
            snapshot.isDragging && "ring-2 ring-brand-400"
          )}
        >
          <div className="mb-2 flex flex-wrap gap-1">
            {task.labels?.map((label) => (
              <span
                key={label.id}
                className="rounded-full px-2 py-0.5 text-[10px] font-medium text-white"
                style={{ backgroundColor: label.color }}
              >
                {label.name}
              </span>
            ))}
          </div>

          <p className="text-sm font-medium text-slate-800 dark:text-slate-100">{task.title}</p>

          <div className="mt-3 flex items-center justify-between">
            <span
              className={clsx(
                "rounded-full px-2 py-0.5 text-[10px] font-semibold uppercase",
                PRIORITY_COLORS[task.priority]
              )}
            >
              {task.priority}
            </span>

            <div className="flex items-center gap-2">
              {task.due_date && (
                <span className="flex items-center gap-1 text-[11px] text-slate-400">
                  <Calendar size={12} />
                  {task.due_date}
                </span>
              )}
              {task.assignee && (
                <div
                  title={task.assignee.name}
                  className="flex h-6 w-6 items-center justify-center rounded-full bg-brand-100 text-[10px] font-semibold text-brand-700 dark:bg-brand-900/50 dark:text-brand-300"
                >
                  {task.assignee.name?.[0]?.toUpperCase()}
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </Draggable>
  );
}
