import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Trash2 } from "lucide-react";
import { useState } from "react";
import toast from "react-hot-toast";

import * as commentService from "../services/commentService";
import { useAuthStore } from "../store/authStore";

function timeAgo(dateString) {
  const seconds = Math.floor((Date.now() - new Date(dateString).getTime()) / 1000);
  if (seconds < 60) return "just now";
  const minutes = Math.floor(seconds / 60);
  if (minutes < 60) return `${minutes}m ago`;
  const hours = Math.floor(minutes / 60);
  if (hours < 24) return `${hours}h ago`;
  const days = Math.floor(hours / 24);
  return `${days}d ago`;
}

export default function CommentsPanel({ taskId }) {
  const queryClient = useQueryClient();
  const currentUser = useAuthStore((s) => s.user);
  const [draft, setDraft] = useState("");
  const [posting, setPosting] = useState(false);

  const { data: comments, isLoading } = useQuery({
    queryKey: ["comments", taskId],
    queryFn: () => commentService.listComments(taskId),
    enabled: !!taskId,
  });

  const onSubmit = async (e) => {
    e.preventDefault();
    if (!draft.trim()) return;
    setPosting(true);
    try {
      await commentService.addComment(taskId, draft);
      setDraft("");
      queryClient.invalidateQueries({ queryKey: ["comments", taskId] });
    } catch {
      toast.error("Unable to post comment.");
    } finally {
      setPosting(false);
    }
  };

  const onDelete = async (commentId) => {
    try {
      await commentService.deleteComment(commentId);
      queryClient.invalidateQueries({ queryKey: ["comments", taskId] });
    } catch {
      toast.error("Unable to delete comment.");
    }
  };

  return (
    <div>
      <h3 className="mb-2 text-sm font-semibold text-slate-700 dark:text-slate-300">Comments</h3>

      {isLoading ? (
        <p className="text-xs text-slate-400">Loading…</p>
      ) : (
        <div className="mb-3 flex flex-col gap-3">
          {comments?.length === 0 && (
            <p className="text-xs text-slate-400">No comments yet.</p>
          )}
          {comments?.map((c) => (
            <div key={c.id} className="rounded-lg bg-slate-50 p-2.5 text-sm dark:bg-slate-800/60">
              <div className="mb-1 flex items-center justify-between">
                <span className="font-medium">{c.author.name}</span>
                <div className="flex items-center gap-2">
                  <span className="text-[11px] text-slate-400">
                    {timeAgo(c.created_at)}
                    {c.is_edited && " (edited)"}
                  </span>
                  {c.author.id === currentUser?.id && (
                    <button
                      onClick={() => onDelete(c.id)}
                      className="text-slate-400 hover:text-red-500"
                      aria-label="Delete comment"
                    >
                      <Trash2 size={13} />
                    </button>
                  )}
                </div>
              </div>
              <p className="whitespace-pre-wrap text-slate-700 dark:text-slate-200">{c.content}</p>
            </div>
          ))}
        </div>
      )}

      <form onSubmit={onSubmit} className="flex gap-2">
        <input
          value={draft}
          onChange={(e) => setDraft(e.target.value)}
          placeholder="Write a comment… use @username to mention"
          className="flex-1 rounded-lg border border-slate-300 px-3 py-1.5 text-sm dark:border-slate-700 dark:bg-slate-800"
        />
        <button
          type="submit"
          disabled={posting}
          className="rounded-lg bg-brand-600 px-3 py-1.5 text-sm font-medium text-white hover:bg-brand-700 disabled:opacity-60"
        >
          Post
        </button>
      </form>
    </div>
  );
}
