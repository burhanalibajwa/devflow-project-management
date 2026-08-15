import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Plus, Trash2 } from "lucide-react";
import { useState } from "react";
import { useForm } from "react-hook-form";
import toast from "react-hot-toast";
import { Link, useParams } from "react-router-dom";

import Modal from "../components/Modal";
import Skeleton from "../components/Skeleton";
import AppLayout from "../layouts/AppLayout";
import * as orgService from "../services/organizationService";
import * as projectService from "../services/projectService";
import * as teamService from "../services/teamService";
import { useAuthStore } from "../store/authStore";

const MANAGE_ROLES = ["OWNER", "ADMIN"];
const ROLE_OPTIONS = ["OWNER", "ADMIN", "PROJECT_MANAGER", "MEMBER", "VIEWER"];

export default function OrganizationDetailPage() {
  const { orgId } = useParams();
  const queryClient = useQueryClient();
  const currentUser = useAuthStore((s) => s.user);

  const [memberModalOpen, setMemberModalOpen] = useState(false);
  const [teamModalOpen, setTeamModalOpen] = useState(false);
  const [projectModalOpen, setProjectModalOpen] = useState(false);

  const { data: org, isLoading: orgLoading } = useQuery({
    queryKey: ["organization", orgId],
    queryFn: () => orgService.getOrganization(orgId),
  });

  const { data: members, isLoading: membersLoading } = useQuery({
    queryKey: ["organization-members", orgId],
    queryFn: () => orgService.listOrganizationMembers(orgId),
  });

  const { data: teams, isLoading: teamsLoading } = useQuery({
    queryKey: ["teams", orgId],
    queryFn: () => teamService.listTeams(orgId),
  });

  const { data: projects, isLoading: projectsLoading } = useQuery({
    queryKey: ["projects", orgId],
    queryFn: () => projectService.listProjects({ organization: orgId }),
  });

  const canManage = MANAGE_ROLES.includes(org?.my_role);

  const memberForm = useForm({ defaultValues: { email: "", role: "MEMBER" } });
  const teamForm = useForm();
  const projectForm = useForm({ defaultValues: { status: "PLANNING", priority: "MEDIUM" } });

  const onAddMember = async (values) => {
    try {
      await orgService.addOrganizationMember(orgId, values);
      toast.success("Member added.");
      queryClient.invalidateQueries({ queryKey: ["organization-members", orgId] });
      queryClient.invalidateQueries({ queryKey: ["organization", orgId] });
      memberForm.reset({ email: "", role: "MEMBER" });
      setMemberModalOpen(false);
    } catch (err) {
      const message = err?.response?.data?.errors?.email?.[0] || "Unable to add member.";
      toast.error(message);
    }
  };

  const onRemoveMember = async (memberId) => {
    try {
      await orgService.removeOrganizationMember(orgId, memberId);
      toast.success("Member removed.");
      queryClient.invalidateQueries({ queryKey: ["organization-members", orgId] });
    } catch {
      toast.error("Unable to remove member.");
    }
  };

  const onChangeRole = async (memberId, role) => {
    try {
      await orgService.updateOrganizationMemberRole(orgId, memberId, role);
      toast.success("Role updated.");
      queryClient.invalidateQueries({ queryKey: ["organization-members", orgId] });
    } catch {
      toast.error("Unable to update role.");
    }
  };

  const onCreateTeam = async (values) => {
    try {
      await teamService.createTeam({ organization: orgId, ...values });
      toast.success("Team created.");
      queryClient.invalidateQueries({ queryKey: ["teams", orgId] });
      teamForm.reset();
      setTeamModalOpen(false);
    } catch {
      toast.error("Unable to create team.");
    }
  };

  const onCreateProject = async (values) => {
    try {
      await projectService.createProject({ organization: orgId, ...values });
      toast.success("Project created.");
      queryClient.invalidateQueries({ queryKey: ["projects", orgId] });
      projectForm.reset({ status: "PLANNING", priority: "MEDIUM" });
      setProjectModalOpen(false);
    } catch {
      toast.error("Unable to create project. Please check your information and try again.");
    }
  };

  if (orgLoading) {
    return (
      <AppLayout>
        <div className="mx-auto max-w-4xl px-4 py-10">
          <Skeleton className="h-10 w-64" />
        </div>
      </AppLayout>
    );
  }

  return (
    <AppLayout>
      <div className="mx-auto max-w-4xl px-4 py-10">
        <div className="mb-2 flex items-center justify-between">
          <div>
            <h1 className="text-2xl font-bold">{org?.name}</h1>
            {org?.description && (
              <p className="mt-1 text-slate-500 dark:text-slate-400">{org.description}</p>
            )}
          </div>
          <div className="flex gap-2">
            <Link
              to={`/organizations/${orgId}/calendar`}
              className="rounded-lg border border-slate-300 px-3 py-1.5 text-sm hover:bg-slate-50 dark:border-slate-700 dark:hover:bg-slate-800"
            >
              Calendar
            </Link>
            <Link
              to={`/organizations/${orgId}/reports`}
              className="rounded-lg border border-slate-300 px-3 py-1.5 text-sm hover:bg-slate-50 dark:border-slate-700 dark:hover:bg-slate-800"
            >
              Reports
            </Link>
          </div>
        </div>

        {/* Members */}
        <section className="mt-10">
          <div className="mb-3 flex items-center justify-between">
            <h2 className="text-lg font-semibold">Members</h2>
            {canManage && (
              <button
                onClick={() => setMemberModalOpen(true)}
                className="flex items-center gap-1 rounded-lg border border-slate-300 px-3 py-1.5 text-sm hover:bg-slate-50 dark:border-slate-700 dark:hover:bg-slate-800"
              >
                <Plus size={14} /> Add
              </button>
            )}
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
                  <div className="flex items-center gap-2">
                    {canManage && m.user.id !== org.owner.id ? (
                      <select
                        value={m.role}
                        onChange={(e) => onChangeRole(m.id, e.target.value)}
                        className="rounded-lg border border-slate-300 bg-white px-2 py-1 text-xs dark:border-slate-700 dark:bg-slate-800"
                      >
                        {ROLE_OPTIONS.map((r) => (
                          <option key={r} value={r}>
                            {r}
                          </option>
                        ))}
                      </select>
                    ) : (
                      <span className="rounded-full bg-slate-100 px-2 py-0.5 text-xs font-medium dark:bg-slate-800">
                        {m.role}
                      </span>
                    )}
                    {(canManage || m.user.id === currentUser?.id) && m.user.id !== org.owner.id && (
                      <button
                        onClick={() => onRemoveMember(m.id)}
                        className="text-slate-400 hover:text-red-500"
                        aria-label="Remove member"
                      >
                        <Trash2 size={16} />
                      </button>
                    )}
                  </div>
                </div>
              ))}
            </div>
          )}
        </section>

        {/* Teams */}
        <section className="mt-10">
          <div className="mb-3 flex items-center justify-between">
            <h2 className="text-lg font-semibold">Teams</h2>
            {canManage && (
              <button
                onClick={() => setTeamModalOpen(true)}
                className="flex items-center gap-1 rounded-lg border border-slate-300 px-3 py-1.5 text-sm hover:bg-slate-50 dark:border-slate-700 dark:hover:bg-slate-800"
              >
                <Plus size={14} /> New team
              </button>
            )}
          </div>

          {teamsLoading ? (
            <Skeleton className="h-16 w-full" />
          ) : teams?.length === 0 ? (
            <p className="text-sm text-slate-500 dark:text-slate-400">No teams yet.</p>
          ) : (
            <div className="grid gap-3 sm:grid-cols-2">
              {teams?.map((team) => (
                <Link
                  key={team.id}
                  to={`/teams/${team.id}`}
                  className="rounded-xl border border-slate-200 p-4 hover:border-brand-400 dark:border-slate-800"
                >
                  <div className="font-medium">{team.name}</div>
                  <div className="mt-1 text-xs text-slate-500 dark:text-slate-400">
                    {team.member_count} member{team.member_count === 1 ? "" : "s"}
                    {team.team_leader && ` · Led by ${team.team_leader.name}`}
                  </div>
                </Link>
              ))}
            </div>
          )}
        </section>

        {/* Projects */}
        <section className="mt-10">
          <div className="mb-3 flex items-center justify-between">
            <h2 className="text-lg font-semibold">Projects</h2>
            <button
              onClick={() => setProjectModalOpen(true)}
              className="flex items-center gap-1 rounded-lg border border-slate-300 px-3 py-1.5 text-sm hover:bg-slate-50 dark:border-slate-700 dark:hover:bg-slate-800"
            >
              <Plus size={14} /> New project
            </button>
          </div>

          {projectsLoading ? (
            <Skeleton className="h-16 w-full" />
          ) : projects?.length === 0 ? (
            <p className="text-sm text-slate-500 dark:text-slate-400">No projects yet.</p>
          ) : (
            <div className="grid gap-3 sm:grid-cols-2">
              {(projects?.results || projects)?.map((project) => (
                <Link
                  key={project.id}
                  to={`/projects/${project.id}`}
                  className="rounded-xl border border-slate-200 p-4 hover:border-brand-400 dark:border-slate-800"
                >
                  <div className="font-medium">{project.name}</div>
                  <div className="mt-1 flex gap-2 text-xs text-slate-500 dark:text-slate-400">
                    <span className="rounded-full bg-slate-100 px-2 py-0.5 dark:bg-slate-800">
                      {project.status}
                    </span>
                    <span className="rounded-full bg-slate-100 px-2 py-0.5 dark:bg-slate-800">
                      {project.priority}
                    </span>
                  </div>
                </Link>
              ))}
            </div>
          )}
        </section>
      </div>

      {/* Add member modal */}
      <Modal open={memberModalOpen} onClose={() => setMemberModalOpen(false)} title="Add member">
        <form onSubmit={memberForm.handleSubmit(onAddMember)} className="flex flex-col gap-4">
          <div className="flex flex-col gap-1.5">
            <label className="text-sm font-medium text-slate-700 dark:text-slate-300">Email</label>
            <input
              type="email"
              className="rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-800"
              {...memberForm.register("email", { required: true })}
            />
          </div>
          <div className="flex flex-col gap-1.5">
            <label className="text-sm font-medium text-slate-700 dark:text-slate-300">Role</label>
            <select
              className="rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-800"
              {...memberForm.register("role")}
            >
              {ROLE_OPTIONS.map((r) => (
                <option key={r} value={r}>
                  {r}
                </option>
              ))}
            </select>
          </div>
          <button
            type="submit"
            disabled={memberForm.formState.isSubmitting}
            className="rounded-lg bg-brand-600 px-4 py-2 text-sm font-medium text-white hover:bg-brand-700 disabled:opacity-60"
          >
            Add member
          </button>
        </form>
      </Modal>

      {/* New team modal */}
      <Modal open={teamModalOpen} onClose={() => setTeamModalOpen(false)} title="New team">
        <form onSubmit={teamForm.handleSubmit(onCreateTeam)} className="flex flex-col gap-4">
          <div className="flex flex-col gap-1.5">
            <label className="text-sm font-medium text-slate-700 dark:text-slate-300">Name</label>
            <input
              className="rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-800"
              {...teamForm.register("name", { required: true })}
            />
          </div>
          <div className="flex flex-col gap-1.5">
            <label className="text-sm font-medium text-slate-700 dark:text-slate-300">
              Description (optional)
            </label>
            <textarea
              rows={3}
              className="rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-800"
              {...teamForm.register("description")}
            />
          </div>
          <button
            type="submit"
            disabled={teamForm.formState.isSubmitting}
            className="rounded-lg bg-brand-600 px-4 py-2 text-sm font-medium text-white hover:bg-brand-700 disabled:opacity-60"
          >
            Create team
          </button>
        </form>
      </Modal>

      {/* New project modal */}
      <Modal open={projectModalOpen} onClose={() => setProjectModalOpen(false)} title="New project">
        <form onSubmit={projectForm.handleSubmit(onCreateProject)} className="flex flex-col gap-4">
          <div className="flex flex-col gap-1.5">
            <label className="text-sm font-medium text-slate-700 dark:text-slate-300">Name</label>
            <input
              className="rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-800"
              {...projectForm.register("name", { required: true })}
            />
          </div>
          <div className="flex flex-col gap-1.5">
            <label className="text-sm font-medium text-slate-700 dark:text-slate-300">
              Description (optional)
            </label>
            <textarea
              rows={3}
              className="rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-800"
              {...projectForm.register("description")}
            />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div className="flex flex-col gap-1.5">
              <label className="text-sm font-medium text-slate-700 dark:text-slate-300">Status</label>
              <select
                className="rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-800"
                {...projectForm.register("status")}
              >
                {["PLANNING", "ACTIVE", "ON_HOLD", "COMPLETED", "ARCHIVED"].map((s) => (
                  <option key={s} value={s}>
                    {s}
                  </option>
                ))}
              </select>
            </div>
            <div className="flex flex-col gap-1.5">
              <label className="text-sm font-medium text-slate-700 dark:text-slate-300">Priority</label>
              <select
                className="rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-800"
                {...projectForm.register("priority")}
              >
                {["LOW", "MEDIUM", "HIGH", "CRITICAL"].map((p) => (
                  <option key={p} value={p}>
                    {p}
                  </option>
                ))}
              </select>
            </div>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div className="flex flex-col gap-1.5">
              <label className="text-sm font-medium text-slate-700 dark:text-slate-300">Start date</label>
              <input
                type="date"
                className="rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-800"
                {...projectForm.register("start_date")}
              />
            </div>
            <div className="flex flex-col gap-1.5">
              <label className="text-sm font-medium text-slate-700 dark:text-slate-300">Deadline</label>
              <input
                type="date"
                className="rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-800"
                {...projectForm.register("deadline")}
              />
            </div>
          </div>
          <button
            type="submit"
            disabled={projectForm.formState.isSubmitting}
            className="rounded-lg bg-brand-600 px-4 py-2 text-sm font-medium text-white hover:bg-brand-700 disabled:opacity-60"
          >
            Create project
          </button>
        </form>
      </Modal>
    </AppLayout>
  );
}
