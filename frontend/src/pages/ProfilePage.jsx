import { useEffect } from "react";
import { useForm } from "react-hook-form";
import toast from "react-hot-toast";
import { Laptop, Moon, Sun } from "lucide-react";

import FormInput from "../components/FormInput";
import AppLayout from "../layouts/AppLayout";
import * as authService from "../services/authService";
import { useAuthStore } from "../store/authStore";
import { useThemeStore } from "../store/themeStore";

export default function ProfilePage() {
  const user = useAuthStore((s) => s.user);
  const setUser = useAuthStore((s) => s.setUser);
  const theme = useThemeStore((s) => s.theme);
  const setTheme = useThemeStore((s) => s.setTheme);

  const profileForm = useForm({
    defaultValues: { name: "", username: "", bio: "", timezone: "" },
  });
  const passwordForm = useForm();

  useEffect(() => {
    if (user) {
      profileForm.reset({
        name: user.name || "",
        username: user.username || "",
        bio: user.bio || "",
        timezone: user.timezone || "UTC",
      });
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [user]);

  const onSaveProfile = async (values) => {
    try {
      const updated = await authService.updateProfile(values);
      setUser(updated);
      toast.success("Profile updated.");
    } catch {
      toast.error("Unable to update profile. Please check your information and try again.");
    }
  };

  const onChangePassword = async (values) => {
    try {
      await authService.changePassword({
        currentPassword: values.currentPassword,
        newPassword: values.newPassword,
        newPasswordConfirm: values.newPasswordConfirm,
      });
      toast.success("Password updated.");
      passwordForm.reset();
    } catch (err) {
      const data = err?.response?.data;
      const message = data?.detail || "Unable to change password.";
      toast.error(message);
    }
  };

  const newPassword = passwordForm.watch("newPassword");

  return (
    <AppLayout>
      <div className="mx-auto max-w-2xl px-4 py-10">
        <h1 className="mb-8 text-2xl font-bold">Profile Settings</h1>

        <section className="mb-10 rounded-xl border border-slate-200 p-6 dark:border-slate-800">
          <h2 className="mb-4 text-lg font-semibold">Appearance</h2>
          <div className="flex gap-2">
            {[
              { value: "light", label: "Light", icon: Sun },
              { value: "dark", label: "Dark", icon: Moon },
              { value: "system", label: "System", icon: Laptop },
            ].map(({ value, label, icon: Icon }) => (
              <button
                key={value}
                onClick={() => setTheme(value)}
                className={`flex flex-1 flex-col items-center gap-1.5 rounded-lg border px-4 py-3 text-sm transition ${
                  theme === value
                    ? "border-brand-500 bg-brand-50 text-brand-700 dark:bg-brand-900/20 dark:text-brand-300"
                    : "border-slate-200 text-slate-600 hover:bg-slate-50 dark:border-slate-700 dark:text-slate-300 dark:hover:bg-slate-800"
                }`}
              >
                <Icon size={18} />
                {label}
              </button>
            ))}
          </div>
        </section>

        <section className="mb-10 rounded-xl border border-slate-200 p-6 dark:border-slate-800">
          <h2 className="mb-4 text-lg font-semibold">Your info</h2>
          <form
            onSubmit={profileForm.handleSubmit(onSaveProfile)}
            className="flex flex-col gap-4"
          >
            <FormInput label="Full name" {...profileForm.register("name", { required: true })} />
            <FormInput label="Username" {...profileForm.register("username", { required: true })} />
            <FormInput label="Bio" {...profileForm.register("bio")} />
            <FormInput label="Timezone" {...profileForm.register("timezone")} />
            <button
              type="submit"
              disabled={profileForm.formState.isSubmitting}
              className="self-start rounded-lg bg-brand-600 px-4 py-2 text-sm font-medium text-white hover:bg-brand-700 disabled:opacity-60"
            >
              Save changes
            </button>
          </form>
        </section>

        <section className="rounded-xl border border-slate-200 p-6 dark:border-slate-800">
          <h2 className="mb-4 text-lg font-semibold">Change password</h2>
          <form
            onSubmit={passwordForm.handleSubmit(onChangePassword)}
            className="flex flex-col gap-4"
          >
            <FormInput
              label="Current password"
              type="password"
              error={passwordForm.formState.errors.currentPassword?.message}
              {...passwordForm.register("currentPassword", { required: "Required" })}
            />
            <FormInput
              label="New password"
              type="password"
              error={passwordForm.formState.errors.newPassword?.message}
              {...passwordForm.register("newPassword", {
                required: "Required",
                minLength: { value: 8, message: "At least 8 characters" },
              })}
            />
            <FormInput
              label="Confirm new password"
              type="password"
              error={passwordForm.formState.errors.newPasswordConfirm?.message}
              {...passwordForm.register("newPasswordConfirm", {
                required: "Required",
                validate: (v) => v === newPassword || "Passwords do not match",
              })}
            />
            <button
              type="submit"
              disabled={passwordForm.formState.isSubmitting}
              className="self-start rounded-lg bg-slate-800 px-4 py-2 text-sm font-medium text-white hover:bg-slate-700 disabled:opacity-60 dark:bg-slate-700 dark:hover:bg-slate-600"
            >
              Update password
            </button>
          </form>
        </section>
      </div>
    </AppLayout>
  );
}
