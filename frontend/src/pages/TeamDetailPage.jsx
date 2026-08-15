import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Plus, Trash2 } from "lucide-react";
import { useState } from "react";
import { useForm } from "react-hook-form";
import toast from "react-hot-toast";
import { useParams } from "react-router-dom";

import Modal from "../components/Modal";
import Skeleton from "../components/Skeleton";
import AppLayout from "../layouts/AppLayout";
import * as teamService from "../services/teamService";
import { useAuthStore } from "../store/authStore";

export default function TeamDetailPage() {
  const { teamId } = useParams();
  const queryClient = useQueryClient();
  const currentUser = useAuthStore((s) => s.user);
  const [modalOpen, setModalOpen] = useState(false);

  const { data: team, isLoading: teamLoading } = useQuery({
    queryKey: ["team", teamId],
    queryFn: () => teamService.getTeam(teamId),
  });

  const { data: members, isLoading: membersLoading } = useQuery({
    queryKey: ["team-members", teamId],
    queryFn: () => teamService.listTeamMembers(teamId),
  });

  const isLeader = team?.team_leader?.id === currentUser?.id;

  const addForm = useForm();

  const onAddMember = async ({ email }) => {
    try {
      await teamService.addTeamMember(teamId, email);
      toast.success("Member added.");
      queryClient.invalidateQueries({ queryKey: ["team-members", teamId] });
      queryClient.invalidateQueries({ queryKey: ["team", teamId] });
      addForm.reset();
      setModalOpen(false);
    } catch (err) {
      const message = err?.response?.data?.errors?.email?.[0] || "Unable to add member.";
      toast.error(message);
    }
  };

  const onRemoveMember = async (memberId) => {
    try {
      await teamService.removeTeamMember(teamId, memberId);
      toast.success("Member removed.");
      queryClient.invalidateQueries({ queryKey: ["team-members", teamId] });
      queryClient.invalidateQueries({ queryKey: ["team", teamId] });
    } catch {
      toast.error("Unable to remove member.");
    }
  };

  if (teamLoading) {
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
        <h1 className="text-2xl font-bold">{team?.name}</h1>
        {team?.description && (
          <p className="mt-1 text-slate-500 dark:text-slate-400">{team.description}</p>
        )}
        <p className="mt-2 text-sm text-slate-500 dark:text-slate-400">
          Team leader: {team?.team_leader ? team.team_leader.name : "Unassigned"}
        </p>

        <section className="mt-8">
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
                  {(isLeader || m.user.id === currentUser?.id) && (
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
      </div>

      <Modal open={modalOpen} onClose={() => setModalOpen(false)} title="Add team member">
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
    </AppLayout>
  );
}
