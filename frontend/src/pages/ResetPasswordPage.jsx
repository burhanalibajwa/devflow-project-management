import { useForm } from "react-hook-form";
import toast from "react-hot-toast";
import { Link, useNavigate, useSearchParams } from "react-router-dom";

import FormInput from "../components/FormInput";
import * as authService from "../services/authService";

export default function ResetPasswordPage() {
  const [searchParams] = useSearchParams();
  const token = searchParams.get("token") || "";
  const navigate = useNavigate();

  const {
    register,
    handleSubmit,
    watch,
    formState: { errors, isSubmitting },
  } = useForm();

  const newPassword = watch("newPassword");

  const onSubmit = async (values) => {
    try {
      await authService.resetPassword({
        token,
        newPassword: values.newPassword,
        newPasswordConfirm: values.newPasswordConfirm,
      });
      toast.success("Password reset. You can log in now.");
      navigate("/login", { replace: true });
    } catch (err) {
      const data = err?.response?.data;
      const message = data?.detail || "Invalid or expired reset link.";
      toast.error(message);
    }
  };

  if (!token) {
    return (
      <div className="flex min-h-screen items-center justify-center px-4 text-center">
        <p className="text-sm text-slate-600 dark:text-slate-300">
          Missing reset token. Please use the link from your email, or{" "}
          <Link to="/forgot-password" className="text-brand-600 hover:underline dark:text-brand-400">
            request a new one
          </Link>
          .
        </p>
      </div>
    );
  }

  return (
    <div className="flex min-h-screen items-center justify-center bg-slate-50 px-4 dark:bg-slate-950">
      <div className="w-full max-w-sm rounded-xl border border-slate-200 bg-white p-8 shadow-sm dark:border-slate-800 dark:bg-slate-900">
        <h1 className="mb-1 text-2xl font-bold text-brand-600 dark:text-brand-400">DevFlow</h1>
        <p className="mb-6 text-sm text-slate-500 dark:text-slate-400">Choose a new password</p>

        <form onSubmit={handleSubmit(onSubmit)} className="flex flex-col gap-4">
          <FormInput
            label="New password"
            type="password"
            error={errors.newPassword?.message}
            {...register("newPassword", {
              required: "New password is required",
              minLength: { value: 8, message: "At least 8 characters" },
            })}
          />
          <FormInput
            label="Confirm new password"
            type="password"
            error={errors.newPasswordConfirm?.message}
            {...register("newPasswordConfirm", {
              required: "Please confirm your new password",
              validate: (value) => value === newPassword || "Passwords do not match",
            })}
          />
          <button
            type="submit"
            disabled={isSubmitting}
            className="rounded-lg bg-brand-600 px-4 py-2 text-sm font-medium text-white transition hover:bg-brand-700 disabled:opacity-60"
          >
            {isSubmitting ? "Resetting…" : "Reset password"}
          </button>
        </form>
      </div>
    </div>
  );
}
