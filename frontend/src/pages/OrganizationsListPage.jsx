import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Building2, Plus } from "lucide-react";
import { useState } from "react";
import { useForm } from "react-hook-form";
import toast from "react-hot-toast";
import { Link } from "react-router-dom";

import Modal from "../components/Modal";
import Skeleton from "../components/Skeleton";
import AppLayout from "../layouts/AppLayout";
import * as orgService from "../services/organizationService";

export default function OrganizationsListPage() {
  const [modalOpen, setModalOpen] = useState(false);
  const queryClient = useQueryClient();

  const { data: organizations, isLoading, isError } = useQuery({
    queryKey: ["organizations"],
    queryFn: orgService.listOrganizations,
  });

  const {
    register,
    handleSubmit,
    reset,
    formState: { isSubmitting },
  } = useForm();

  const onCreate = async (values) => {
    try {
      await orgService.createOrganization(values);
      toast.success("Organization created.");
      queryClient.invalidateQueries({ queryKey: ["organizations"] });
      reset();
      setModalOpen(false);
    } catch {
      toast.error("Unable to create organization. Please check your information and try again.");
    }
  };

  return (
    <AppLayout>
      <div className="mx-auto max-w-4xl px-4 py-10">
        <div className="mb-6 flex items-center justify-between">
          <h1 className="text-2xl font-bold">Organizations</h1>
          <button
            onClick={() => setModalOpen(true)}
            className="flex items-center gap-2 rounded-lg bg-brand-600 px-4 py-2 text-sm font-medium text-white hover:bg-brand-700"
          >
            <Plus size={16} /> New organization
          </button>
        </div>

        {isLoading && (
          <div className="flex flex-col gap-3">
            <Skeleton className="h-20 w-full" />
            <Skeleton className="h-20 w-full" />
          </div>
        )}

        {isError && (
          <p className="text-sm text-red-500">
            Unable to load organizations. Please try again.
          </p>
        )}

        {!isLoading && !isError && organizations?.length === 0 && (
          <div className="rounded-xl border border-dashed border-slate-300 p-10 text-center dark:border-slate-700">
            <Building2 className="mx-auto mb-3 text-slate-400" size={32} />
            <p className="text-slate-600 dark:text-slate-400">
              You're not part of any organization yet. Create one to get started.
            </p>
          </div>
        )}

        <div className="flex flex-col gap-3">
          {organizations?.map((org) => (
            <Link
              key={org.id}
              to={`/organizations/${org.id}`}
              className="flex items-center justify-between rounded-xl border border-slate-200 p-5 transition hover:border-brand-400 dark:border-slate-800"
            >
              <div>
                <h2 className="font-semibold">{org.name}</h2>
                {org.description && (
                  <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">{org.description}</p>
                )}
              </div>
              <div className="text-right text-sm text-slate-500 dark:text-slate-400">
                <div>{org.member_count} member{org.member_count === 1 ? "" : "s"}</div>
                <div className="mt-1 inline-block rounded-full bg-slate-100 px-2 py-0.5 text-xs font-medium dark:bg-slate-800">
                  {org.my_role}
                </div>
              </div>
            </Link>
          ))}
        </div>
      </div>

      <Modal open={modalOpen} onClose={() => setModalOpen(false)} title="New organization">
        <form onSubmit={handleSubmit(onCreate)} className="flex flex-col gap-4">
          <div className="flex flex-col gap-1.5">
            <label className="text-sm font-medium text-slate-700 dark:text-slate-300">Name</label>
            <input
              className="rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-800"
              {...register("name", { required: true })}
            />
          </div>
          <div className="flex flex-col gap-1.5">
            <label className="text-sm font-medium text-slate-700 dark:text-slate-300">
              Description (optional)
            </label>
            <textarea
              className="rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-800"
              rows={3}
              {...register("description")}
            />
          </div>
          <button
            type="submit"
            disabled={isSubmitting}
            className="rounded-lg bg-brand-600 px-4 py-2 text-sm font-medium text-white hover:bg-brand-700 disabled:opacity-60"
          >
            Create
          </button>
        </form>
      </Modal>
    </AppLayout>
  );
}
