import clsx from "clsx";
import { forwardRef } from "react";

const FormInput = forwardRef(function FormInput(
  { label, error, className, ...props },
  ref
) {
  return (
    <div className="flex flex-col gap-1.5">
      {label && (
        <label className="text-sm font-medium text-slate-700 dark:text-slate-300">
          {label}
        </label>
      )}
      <input
        ref={ref}
        className={clsx(
          "rounded-lg border px-3 py-2 text-sm outline-none transition",
          "bg-white dark:bg-slate-900 text-slate-900 dark:text-slate-100",
          "focus:ring-2 focus:ring-brand-500 focus:border-brand-500",
          error
            ? "border-red-500"
            : "border-slate-300 dark:border-slate-700",
          className
        )}
        {...props}
      />
      {error && <span className="text-xs text-red-500">{error}</span>}
    </div>
  );
});

export default FormInput;
