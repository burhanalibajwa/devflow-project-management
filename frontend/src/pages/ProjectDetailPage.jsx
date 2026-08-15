import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Plus, Trash2 } from "lucide-react";
import { useState } from "react";
import { useForm } from "react-hook-form";
import toast from "react-hot-toast";
import { Link, useParams } from "react-router-dom";

import Modal from "../components/Modal";
import Skeleton from "../components/Skeleton";
import ActivityFeed from "../components/ActivityFeed";
import AppLayout from "../layouts/AppLayout";
import * as dashboardService from "../services/dashboardService";
import * as projectService from "../services/projectService";
import { useAuthStore } from "../store/authStore";

const STATUS_OPTIONS = ["PLANNING", "ACTIVE", "ON_HOLD", "COMPLETED", "ARCHIVED"];
const PRIORITY_OPTIONS = ["LOW", "MEDIUM", "HIGH", "CRITICAL"];

export default function ProjectDetailPage() {
  const { projectId } = useParams();
  const queryClient = useQueryClient();
  const currentUser = useAuthStore((s) => s.user);
  const [modalOpen, setModalOpen] = useState(false);

  const { data: project, isLoading: projectLoading } = useQuery({
    queryKey: ["project", projectId],
    queryFn: () => projectService.getProject(projectId),
  });

  const { data: members, isLoading: membersLoading } = useQuery({
    queryKey: ["project-members", projectId],
    queryFn: () => projectService.listProjectMembers(projectId),
  });

  const { data: sprintsData, isLoading: sprintsLoading } = useQuery({
    queryKey: ["sprints", projectId],
    queryFn: () => dashboardService.listSprints(projectId),
  });
  const sprints = sprintsData?.results || sprintsData || [];

  const [sprintModalOpen, setSprintModalOpen] = useState(false);
  const sprintForm = useForm({ defaultValues: { status: "PLANNED" } });

  const onCreateSprint = async (values) => {
    try {
      await dashboardService.createSprint({ project: projectId, ...values });
      toast.success("Sprint created.");
      queryClient.invalidateQueries({ queryKey: ["sprints", projectId] });
      sprintForm.reset({ status: "PLANNED" });
      setSprintModalOpen(false);
    } catch {
      toast.error("Unable to create sprint.");
    }
  };

  const isManager = project?.project_manager?.id === currentUser?.id;

  const addForm = useForm();

  const onUpdateField = async (field, value) => {
    try {
      const updated = await projectService.updateProject(projectId, { [field]: value });
      queryClient.setQueryData(["project", projectId], updated);
      toast.success("Project updated.");
    } catch {
      toast.error("Unable to update project.");
    }
  };

  const onAddMember = async ({ email }) => {
    try {
      await projectService.addProjectMember(projectId, email);
      toast.success("Member added.");
      queryClient.invalidateQueries({ queryKey: ["project-members", projectId] });
      queryClient.invalidateQueries({ queryKey: ["project", projectId] });
      addForm.reset();
      setModalOpen(false);
    } catch (err) {
      const message = err?.response?.data?.errors?.email?.[0] || "Unable to add member.";
      toast.error(message);
    }
  };

  const onRemoveMember = async (memberId) => {
    try {
      await projectService.removeProjectMember(projectId, memberId);
      toast.success("Member removed.");
      queryClient.invalidateQueries({ queryKey: ["project-members", projectId] });
    } catch {
      toast.error("Unable to remove member.");
    }
  };

  if (projectLoading) {
    return (
      <AppLayout>
        <div className="mx-auto max-w-3xl px-4 py-10">
          <Skeleton className="h-10 w-64" />
        </div>
      </AppLayout>
    );
  }

  return (
    <AppLayout>
      <div className="mx-auto max-w-3xl px-4 py-10">
        <div className="flex items-start justify-between">
          <div>
            <h1 className="text-2xl font-bold">{project?.name}</h1>
            {project?.description && (
              <p className="mt-1 text-slate-500 dark:text-slate-400">{project.description}</p>
            )}
          </div>
          <Link
            to={`/projects/${projectId}/board`}
            className="rounded-lg bg-brand-600 px-4 py-2 text-sm font-medium text-white hover:bg-brand-700"
          >
            Open board
          </Link>
        </div>

        <div className="mt-6 grid grid-cols-2 gap-4 sm:grid-cols-4">
          <div>
            <div className="text-xs text-slate-500 dark:text-slate-400">Status</div>
            <select
              value={project?.status}
              disabled={!isManager}
              onChange={(e) => onUpdateField("status", e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-2 py-1 text-sm disabled:opacity-60 dark:border-slate-700 dark:bg-slate-800"
            >
              {STATUS_OPTIONS.map((s) => (
                <option key={s} value={s}>
                  {s}
                </option>
              ))}
            </select>
          </div>
          <div>
            <div className="text-xs text-slate-500 dark:text-slate-400">Priority</div>
            <select
              value={project?.priority}
              disabled={!isManager}
              onChange={(e) => onUpdateField("priority", e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-2 py-1 text-sm disabled:opacity-60 dark:border-slate-700 dark:bg-slate-800"
            >
              {PRIORITY_OPTIONS.map((p) => (
                <option key={p} value={p}>
                  {p}
                </option>
              ))}
            </select>
          </div>
          <div>
            <div className="text-xs text-slate-500 dark:text-slate-400">Deadline</div>
            <input
              type="date"
              value={project?.deadline || ""}
              disabled={!isManager}
              onChange={(e) => onUpdateField("deadline", e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-2 py-1 text-sm disabled:opacity-60 dark:border-slate-700 dark:bg-slate-800"
            />
          </div>
          <div>
            <div className="text-xs text-slate-500 dark:text-slate-400">Manager</div>
            <div className="mt-1 truncate text-sm">
              {project?.project_manager ? project.project_manager.name : "Unassigned"}
            </div>
          </div>
        </div>

        <section className="mt-10">
          <div className="mb-3 flex items-center justify-between">
            <h2 className="text-lg font-semibold">Members</h2>
            <button
              onClick={() => setModalOpen(true)}
              className="flex items-center gap-1 rounded-lg border border-slate-300 px-3 py-1.5 text-sm hover:bg-slate-50 dark:border-slate-700 dark:hover:bg-slate-800"
            >
              <Plus size={14} /> Add
            </button>
          </div>

          {membersLoading ? (
            <Skeleton className="h-24 w-full" />
          ) : (
            <div className="divide-y divide-slate-200 rounded-xl border border-slate-200 dark:divide-slate-800 dark:border-slate-800">
              {members?.map((m) => (
                <div key={m.id} className="flex items-center justify-between px-4 py-3">
                  <div>
                    <div className="text-sm font-medium">{m.user.name}</div>
                    <div className="text-xs text-slate-500 dark:text-slate-400">{m.user.email}</div>
                  </div>
                  {(isManager || m.user.id === currentUser?.id) && (
                    <button
                      onClick={() => onRemoveMember(m.id)}
                      className="text-slate-400 hover:text-red-500"
                      aria-label="Remove member"
                    >
                      <Trash2 size={16} />
                    </button>
                  )}
                </div>
              ))}
            </div>
          )}
        </section>

        <section className="mt-10">
          <h2 className="mb-3 text-lg font-semibold">Recent activity</h2>
          <ActivityFeed projectId={projectId} />
        </section>

        <section className="mt-10">
          <div className="mb-3 flex items-center justify-between">
            <h2 className="text-lg font-semibold">Sprints</h2>
            {isManager && (
              <button
                onClick={() => setSprintModalOpen(true)}
                className="flex items-center gap-1 rounded-lg border border-slate-300 px-3 py-1.5 text-sm hover:bg-slate-50 dark:border-slate-700 dark:hover:bg-slate-800"
              >
                <Plus size={14} /> New sprint
              </button>
            )}
          </div>

          {sprintsLoading ? (
            <Skeleton className="h-16 w-full" />
          ) : sprints.length === 0 ? (
            <p className="text-sm text-slate-500 dark:text-slate-400">No sprints yet.</p>
          ) : (
            <div className="flex flex-col gap-3">
              {sprints.map((sprint) => {
                const percent = sprint.task_count
                  ? Math.round((sprint.completed_task_count / sprint.task_count) * 100)
                  : 0;
                return (
                  <div key={sprint.id} className="rounded-xl border border-slate-200 p-4 dark:border-slate-800">
                    <div className="flex items-center justify-between">
                      <span className="font-medium">{sprint.name}</span>
                      <span className="rounded-full bg-slate-100 px-2 py-0.5 text-xs dark:bg-slate-800">
                        {sprint.status}
                      </span>
                    </div>
                    {sprint.goal && (
                      <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">{sprint.goal}</p>
                    )}
                    <div className="mt-2 flex items-center gap-2">
                      <div className="h-1.5 flex-1 overflow-hidden rounded-full bg-slate-100 dark:bg-slate-800">
                        <div className="h-full bg-brand-500" style={{ width: `${percent}%` }} />
                      </div>
                      <span className="text-xs text-slate-400">
                        {sprint.completed_task_count}/{sprint.task_count}
                      </span>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </section>

        <p className="mt-10 text-xs text-slate-400">
          Comments and attachments live inside each task — open a task from
          the board to add them.
        </p>
      </div>

      <Modal open={modalOpen} onClose={() => setModalOpen(false)} title="Add project member">
        <form onSubmit={addForm.handleSubmit(onAddMember)} className="flex flex-col gap-4">
          <div className="flex flex-col gap-1.5">
            <label className="text-sm font-medium text-slate-700 dark:text-slate-300">
              Organization member email
            </label>
            <input
              type="email"
              className="rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-800"
              {...addForm.register("email", { required: true })}
            />
          </div>
          <button
            type="submit"
            disabled={addForm.formState.isSubmitting}
            className="rounded-lg bg-brand-600 px-4 py-2 text-sm font-medium text-white hover:bg-brand-700 disabled:opacity-60"
          >
            Add
          </button>
        </form>
      </Modal>

      <Modal open={sprintModalOpen} onClose={() => setSprintModalOpen(false)} title="New sprint">
        <form onSubmit={sprintForm.handleSubmit(onCreateSprint)} className="flex flex-col gap-4">
          <div className="flex flex-col gap-1.5">
            <label className="text-sm font-medium text-slate-700 dark:text-slate-300">Name</label>
            <input
              className="rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-800"
              {...sprintForm.register("name", { required: true })}
            />
          </div>
          <div className="flex flex-col gap-1.5">
            <label className="text-sm font-medium text-slate-700 dark:text-slate-300">Goal (optional)</label>
            <textarea
              rows={2}
              className="rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-800"
              {...sprintForm.register("goal")}
            />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div className="flex flex-col gap-1.5">
              <label className="text-sm font-medium text-slate-700 dark:text-slate-300">Start date</label>
              <input
                type="date"
                className="rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-800"
                {...sprintForm.register("start_date")}
              />
            </div>
            <div className="flex flex-col gap-1.5">
              <label className="text-sm font-medium text-slate-700 dark:text-slate-300">End date</label>
              <input
                type="date"
                className="rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-800"
                {...sprintForm.register("end_date")}
              />
            </div>
          </div>
          <button
            type="submit"
            disabled={sprintForm.formState.isSubmitting}
            className="rounded-lg bg-brand-600 px-4 py-2 text-sm font-medium text-white hover:bg-brand-700 disabled:opacity-60"
          >
            Create sprint
          </button>
        </form>
      </Modal>
    </AppLayout>
  );
}
