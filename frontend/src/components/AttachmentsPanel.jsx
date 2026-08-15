import { useQuery, useQueryClient } from "@tanstack/react-query";
import { FileText, Trash2, Upload } from "lucide-react";
import { useRef, useState } from "react";
import toast from "react-hot-toast";

import * as attachmentService from "../services/attachmentService";
import { useAuthStore } from "../store/authStore";

function formatBytes(bytes) {
  if (!bytes) return "0 B";
  const units = ["B", "KB", "MB", "GB"];
  const i = Math.floor(Math.log(bytes) / Math.log(1024));
  return `${(bytes / Math.pow(1024, i)).toFixed(1)} ${units[i]}`;
}

export default function AttachmentsPanel({ taskId }) {
  const queryClient = useQueryClient();
  const currentUser = useAuthStore((s) => s.user);
  const fileInputRef = useRef(null);
  const [uploadProgress, setUploadProgress] = useState(null);

  const { data: attachments, isLoading } = useQuery({
    queryKey: ["attachments", taskId],
    queryFn: () => attachmentService.listAttachments(taskId),
    enabled: !!taskId,
  });

  const onFileChange = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;

    setUploadProgress(0);
    try {
      await attachmentService.uploadAttachment(taskId, file, setUploadProgress);
      toast.success("File uploaded.");
      queryClient.invalidateQueries({ queryKey: ["attachments", taskId] });
    } catch (err) {
      const message = err?.response?.data?.errors?.file?.[0] || "Unable to upload file.";
      toast.error(message);
    } finally {
      setUploadProgress(null);
      if (fileInputRef.current) fileInputRef.current.value = "";
    }
  };

  const onDelete = async (attachmentId) => {
    try {
      await attachmentService.deleteAttachment(attachmentId);
      queryClient.invalidateQueries({ queryKey: ["attachments", taskId] });
    } catch {
      toast.error("Unable to delete file.");
    }
  };

  return (
    <div>
      <div className="mb-2 flex items-center justify-between">
        <h3 className="text-sm font-semibold text-slate-700 dark:text-slate-300">Attachments</h3>
        <button
          onClick={() => fileInputRef.current?.click()}
          className="flex items-center gap-1 text-xs text-brand-600 hover:underline dark:text-brand-400"
        >
          <Upload size={13} /> Upload
        </button>
        <input ref={fileInputRef} type="file" onChange={onFileChange} className="hidden" />
      </div>

      {uploadProgress !== null && (
        <div className="mb-2 h-1.5 w-full overflow-hidden rounded-full bg-slate-200 dark:bg-slate-700">
          <div
            className="h-full bg-brand-500 transition-all"
            style={{ width: `${uploadProgress}%` }}
          />
        </div>
      )}

      {isLoading ? (
        <p className="text-xs text-slate-400">Loading…</p>
      ) : attachments?.length === 0 ? (
        <p className="text-xs text-slate-400">No files attached.</p>
      ) : (
        <div className="flex flex-col gap-1.5">
          {attachments?.map((a) => (
            <div
              key={a.id}
              className="flex items-center justify-between rounded-lg bg-slate-50 px-2.5 py-2 text-sm dark:bg-slate-800/60"
            >
              <a
                href={a.file}
                target="_blank"
                rel="noopener noreferrer"
                className="flex items-center gap-2 truncate text-brand-600 hover:underline dark:text-brand-400"
              >
                <FileText size={14} className="flex-shrink-0" />
                <span className="truncate">{a.original_filename}</span>
              </a>
              <div className="flex items-center gap-2 pl-2">
                <span className="whitespace-nowrap text-[11px] text-slate-400">
                  {formatBytes(a.file_size)}
                </span>
                {a.uploaded_by?.id === currentUser?.id && (
                  <button
                    onClick={() => onDelete(a.id)}
                    className="text-slate-400 hover:text-red-500"
                    aria-label="Delete attachment"
                  >
                    <Trash2 size={13} />
                  </button>
                )}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
