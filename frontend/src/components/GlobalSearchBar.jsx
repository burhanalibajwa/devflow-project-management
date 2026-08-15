import { useQuery } from "@tanstack/react-query";
import { FolderKanban, ListTodo, Search, User, Users } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";

import apiClient from "../services/apiClient";

async function globalSearch(query) {
  const { data } = await apiClient.get("/search/", { params: { q: query } });
  return data;
}

export default function GlobalSearchBar() {
  const [query, setQuery] = useState("");
  const [debounced, setDebounced] = useState("");
  const [open, setOpen] = useState(false);
  const containerRef = useRef(null);
  const navigate = useNavigate();

  useEffect(() => {
    const timeout = setTimeout(() => setDebounced(query.trim()), 300);
    return () => clearTimeout(timeout);
  }, [query]);

  const { data } = useQuery({
    queryKey: ["global-search", debounced],
    queryFn: () => globalSearch(debounced),
    enabled: debounced.length >= 2,
  });

  useEffect(() => {
    const onClickOutside = (e) => {
      if (containerRef.current && !containerRef.current.contains(e.target)) {
        setOpen(false);
      }
    };
    document.addEventListener("mousedown", onClickOutside);
    return () => document.removeEventListener("mousedown", onClickOutside);
  }, []);

  const hasResults =
    data && (data.projects.length || data.tasks.length || data.teams.length || data.users.length);

  const goTo = (path) => {
    navigate(path);
    setOpen(false);
    setQuery("");
  };

  return (
    <div ref={containerRef} className="relative w-full max-w-xs">
      <div className="relative">
        <Search size={15} className="pointer-events-none absolute left-2.5 top-1/2 -translate-y-1/2 text-slate-400" />
        <input
          value={query}
          onChange={(e) => {
            setQuery(e.target.value);
            setOpen(true);
          }}
          onFocus={() => setOpen(true)}
          placeholder="Search projects, tasks, people…"
          className="w-full rounded-lg border border-slate-300 bg-white py-1.5 pl-8 pr-3 text-sm dark:border-slate-700 dark:bg-slate-800"
        />
      </div>

      {open && debounced.length >= 2 && (
        <div className="absolute left-0 right-0 z-50 mt-2 max-h-96 overflow-y-auto rounded-xl border border-slate-200 bg-white shadow-lg dark:border-slate-800 dark:bg-slate-900">
          {!hasResults && <p className="p-4 text-xs text-slate-400">No results for "{debounced}".</p>}

          {data?.projects.length > 0 && (
            <div className="border-b border-slate-100 p-2 dark:border-slate-800">
              <p className="px-2 py-1 text-[11px] font-semibold uppercase text-slate-400">Projects</p>
              {data.projects.map((p) => (
                <button
                  key={p.id}
                  onClick={() => goTo(`/projects/${p.id}`)}
                  className="flex w-full items-center gap-2 rounded-lg px-2 py-1.5 text-left text-sm hover:bg-slate-50 dark:hover:bg-slate-800"
                >
                  <FolderKanban size={14} className="text-slate-400" />
                  {p.name}
                </button>
              ))}
            </div>
          )}

          {data?.tasks.length > 0 && (
            <div className="border-b border-slate-100 p-2 dark:border-slate-800">
              <p className="px-2 py-1 text-[11px] font-semibold uppercase text-slate-400">Tasks</p>
              {data.tasks.map((t) => (
                <button
                  key={t.id}
                  onClick={() => goTo(`/projects/${t.project}/board`)}
                  className="flex w-full items-center gap-2 rounded-lg px-2 py-1.5 text-left text-sm hover:bg-slate-50 dark:hover:bg-slate-800"
                >
                  <ListTodo size={14} className="text-slate-400" />
                  {t.title}
                </button>
              ))}
            </div>
          )}

          {data?.teams.length > 0 && (
            <div className="border-b border-slate-100 p-2 dark:border-slate-800">
              <p className="px-2 py-1 text-[11px] font-semibold uppercase text-slate-400">Teams</p>
              {data.teams.map((t) => (
                <button
                  key={t.id}
                  onClick={() => goTo(`/teams/${t.id}`)}
                  className="flex w-full items-center gap-2 rounded-lg px-2 py-1.5 text-left text-sm hover:bg-slate-50 dark:hover:bg-slate-800"
                >
                  <Users size={14} className="text-slate-400" />
                  {t.name}
                </button>
              ))}
            </div>
          )}

          {data?.users.length > 0 && (
            <div className="p-2">
              <p className="px-2 py-1 text-[11px] font-semibold uppercase text-slate-400">People</p>
              {data.users.map((u) => (
                <div key={u.id} className="flex items-center gap-2 rounded-lg px-2 py-1.5 text-sm">
                  <User size={14} className="text-slate-400" />
                  {u.name}
                  <span className="text-xs text-slate-400">@{u.username}</span>
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
