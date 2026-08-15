import { useQueryClient } from "@tanstack/react-query";
import { useEffect } from "react";
import toast from "react-hot-toast";

const WS_BASE_URL = import.meta.env.VITE_WS_BASE_URL || "ws://localhost:8000/ws";

export function useNotificationSocket(enabled) {
  const queryClient = useQueryClient();

  useEffect(() => {
    if (!enabled) return undefined;

    const token = localStorage.getItem("devflow_access_token");
    if (!token) return undefined;

    let socket;
    try {
      socket = new WebSocket(`${WS_BASE_URL}/notifications/?token=${token}`);
    } catch {
      // WebSocket construction can throw synchronously on some browsers for
      // malformed URLs — the app still works fine via polling in that case.
      return undefined;
    }

    socket.onmessage = (event) => {
      try {
        const notification = JSON.parse(event.data);
        toast(notification.title, { icon: "🔔" });
        queryClient.invalidateQueries({ queryKey: ["notifications"] });
        queryClient.invalidateQueries({ queryKey: ["notifications-unread-count"] });
      } catch {
        // ignore malformed payloads
      }
    };

    // Silent on error/close — the bell still works via the polled
    // unread-count query if Channels/Redis isn't reachable locally.
    socket.onerror = () => {};

    return () => {
      socket.close();
    };
  }, [enabled, queryClient]);
}
