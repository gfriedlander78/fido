import { useCallback, useEffect, useRef, useState } from "react";
import { api, Status } from "./api";

// One WebSocket to the daemon: status pushes in, joystick moves out.
// Reconnects with backoff; `link` says whether the portal can reach the daemon.
export function useDaemon() {
  const [status, setStatus] = useState<Status | null>(null);
  const [link, setLink] = useState<"connecting" | "up" | "down">("connecting");
  const wsRef = useRef<WebSocket | null>(null);
  const lastMsg = useRef(0);

  useEffect(() => {
    let closed = false;
    let retry = 500;
    let timer: number | undefined;

    const open = () => {
      const proto = location.protocol === "https:" ? "wss" : "ws";
      const ws = new WebSocket(`${proto}://${location.host}/ws`);
      wsRef.current = ws;
      ws.onopen = () => {
        retry = 500;
        setLink("up");
      };
      ws.onmessage = (ev) => {
        lastMsg.current = Date.now();
        try {
          const msg = JSON.parse(ev.data);
          if (msg.type === "status") setStatus(msg.status);
        } catch {
          /* ignore */
        }
      };
      ws.onclose = () => {
        wsRef.current = null;
        setLink("down");
        if (!closed) {
          timer = window.setTimeout(open, retry);
          retry = Math.min(retry * 2, 5000);
        }
      };
      ws.onerror = () => ws.close();
    };
    open();

    // Server heartbeats every 5 s; if we hear nothing for 12 s, force a reconnect.
    const watchdog = window.setInterval(() => {
      if (wsRef.current && lastMsg.current && Date.now() - lastMsg.current > 12000) {
        wsRef.current.close();
      }
    }, 3000);

    return () => {
      closed = true;
      window.clearTimeout(timer);
      window.clearInterval(watchdog);
      wsRef.current?.close();
    };
  }, []);

  const sendMove = useCallback((x: number, y: number, yaw: number) => {
    const ws = wsRef.current;
    if (ws && ws.readyState === WebSocket.OPEN) {
      ws.send(JSON.stringify({ type: "move", x, y, yaw }));
    } else {
      api.move(x, y, yaw).catch(() => undefined);
    }
  }, []);

  return { status, link, sendMove };
}
