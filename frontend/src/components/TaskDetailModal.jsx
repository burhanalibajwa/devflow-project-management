import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Trash2 } from "lucide-react";
import { useEffect, useState } from "react";
import toast from "react-hot-toast";

import AttachmentsPanel from "./AttachmentsPanel";
import CommentsPanel from "./CommentsPanel";
import Modal from "./Modal";
import * as projectService from "../services/projectService";
import * as taskService from "../services/taskService";

const STATUS_OPTIONS = ["TODO", "IN_PROGRESS", "IN_REVIEW", "DONE"];
const PRIORITY_OPTIONS = ["LOW", "MEDIUM", "HIGH", "CRITICAL"];

export default function TaskDetailModal({ taskId, projectId, onClose, canDelete }) {
  const queryClient = useQueryClient();
  const [draft, setDraft] = useState(null);
  const [saving, setSaving] = useState(false);

  const { data: task } = useQuery({
    queryKey: ["task", taskId],
    queryFn: () => taskService.getTask(taskId),
    enabled: !!taskId,
  });

  const { data: members } = useQuery({
    queryKey: ["project-members", projectId],
    queryFn: () => projectService.listProjectMembers(projectId),
    enabled: !!projectId,
  });

  useEffect(() => {
    if (task) {
      setDraft({
        title: task.title,
        description: task.description || "",
        status: task.status,
        priority: task.priority,
        assignee_id: task.assignee?.id || "",
        due_date: task.due_date || "",
      });
    }
  }, [task]);

  if (!taskId || !draft) return null;

  const invalidateBoard = () => {
    queryClient.invalidateQueries({ queryKey: ["tasks", projectId] });
    queryClient.invalidateQueries({ queryKey: ["task", taskId] });
  };

  const onSave = async () => {
    setSaving(true);
    try {
      await taskService.updateTask(taskId, {
        title: draft.title,
        description: draft.description,
        status: draft.status,
        priority: draft.priority,
        assignee_id: draft.assignee_id || null,
        due_date: draft.due_date || null,
      });
      toast.success("Task updated.");
      invalidateBoard();
      onClose();
    } catch {
      toast.error("Unable to update task. Please check your information and try again.");
    } finally {
      setSaving(false);
    }
  };

  const onDelete = async () => {
    try {
      await taskService.deleteTask(taskId);
      toast.success("Task deleted.");
      invalidateBoard();
      onClose();
    } catch {
      toast.error("Unable to delete task.");
    }
  };

  return (
    <Modal open={!!taskId} onClose={onClose} title="Task details" wide>
      <div className="flex flex-col gap-4">
        <div className="flex flex-col gap-1.5">
          <label className="text-sm font-medium text-slate-700 dark:text-slate-300">Title</label>
          <input
            value={draft.title}
            onChange={(e) => setDraft({ ...draft, title: e.target.value })}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-800"
          />
        </div>

        <div className="flex flex-col gap-1.5">
          <label className="text-sm font-medium text-slate-700 dark:text-slate-300">Description</label>
          <textarea
            rows={4}
            value={draft.description}
            onChange={(e) => setDraft({ ...draft, description: e.target.value })}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-800"
          />
        </div>

        <div className="grid grid-cols-2 gap-3">
          <div className="flex flex-col gap-1.5">
            <label className="text-sm font-medium text-slate-700 dark:text-slate-300">Status</label>
            <select
              value={draft.status}
              onChange={(e) => setDraft({ ...draft, status: e.target.value })}
              className="rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-800"
            >
              {STATUS_OPTIONS.map((s) => (
                <option key={s} value={s}>
                  {s.replace("_", " ")}
                </option>
              ))}
            </select>
          </div>
          <div className="flex flex-col gap-1.5">
            <label className="text-sm font-medium text-slate-700 dark:text-slate-300">Priority</label>
            <select
              value={draft.priority}
              onChange={(e) => setDraft({ ...draft, priority: e.target.value })}
              className="rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-800"
            >
              {PRIORITY_OPTIONS.map((p) => (
                <option key={p} value={p}>
                  {p}
                </option>
              ))}
            </select>
          </div>
        </div>

        <div className="grid grid-cols-2 gap-3">
          <div className="flex flex-col gap-1.5">
            <label className="text-sm font-medium text-slate-700 dark:text-slate-300">Assignee</label>
            <select
              value={draft.assignee_id}
              onChange={(e) => setDraft({ ...draft, assignee_id: e.target.value })}
              className="rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-800"
            >
              <option value="">Unassigned</option>
              {members?.map((m) => (
                <option key={m.user.id} value={m.user.id}>
                  {m.user.name}
                </option>
              ))}
            </select>
          </div>
          <div className="flex flex-col gap-1.5">
            <label className="text-sm font-medium text-slate-700 dark:text-slate-300">Due date</label>
            <input
              type="date"
              value={draft.due_date}
              onChange={(e) => setDraft({ ...draft, due_date: e.target.value })}
              className="rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-800"
            />
          </div>
        </div>

        {task?.reporter && (
          <p className="text-xs text-slate-400">Reported by {task.reporter.name}</p>
        )}

        <hr className="border-slate-200 dark:border-slate-800" />
        <AttachmentsPanel taskId={taskId} />

        <hr className="border-slate-200 dark:border-slate-800" />
        <CommentsPanel taskId={taskId} />

        <div className="flex items-center justify-between pt-2">
          {canDelete ? (
            <button
              onClick={onDelete}
              className="flex items-center gap-1 text-sm text-red-500 hover:text-red-600"
            >
              <Trash2 size={14} /> Delete task
            </button>
          ) : (
            <span />
          )}
          <button
            onClick={onSave}
            disabled={saving}
            className="rounded-lg bg-brand-600 px-4 py-2 text-sm font-medium text-white hover:bg-brand-700 disabled:opacity-60"
          >
            {saving ? "Saving…" : "Save changes"}
          </button>
        </div>
      </div>
    </Modal>
  );
}
