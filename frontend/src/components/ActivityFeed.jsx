import { useQuery } from "@tanstack/react-query";

import Skeleton from "./Skeleton";
import * as activityService from "../services/activityService";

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

export default function ActivityFeed({ projectId, limit = 10 }) {
  const { data, isLoading } = useQuery({
    queryKey: ["activity", projectId],
    queryFn: () => activityService.listActivity({ project: projectId }),
    enabled: !!projectId,
  });

  const entries = (data?.results || data || []).slice(0, limit);

  if (isLoading) {
    return (
      <div className="flex flex-col gap-2">
        <Skeleton className="h-10 w-full" />
        <Skeleton className="h-10 w-full" />
      </div>
    );
  }

  if (entries.length === 0) {
    return <p className="text-sm text-slate-500 dark:text-slate-400">No activity yet.</p>;
  }

  return (
    <ol className="relative border-l border-slate-200 pl-4 dark:border-slate-800">
      {entries.map((entry) => (
        <li key={entry.id} className="mb-4 last:mb-0">
          <div className="absolute -ml-[21px] mt-1.5 h-2 w-2 rounded-full bg-brand-500" />
          <p className="text-sm text-slate-700 dark:text-slate-200">{entry.description}</p>
          <p className="text-xs text-slate-400">{timeAgo(entry.created_at)}</p>
        </li>
      ))}
    </ol>
  );
}
