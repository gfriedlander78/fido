// Thin client for the Fido daemon (home-companion/web_server.py).

export type SportMode = "normal" | "mcf" | "unknown";

export interface Status {
  state: "idle" | "connecting" | "connected" | "disconnected" | "simulated" | "error";
  connected: boolean;
  simulated: boolean;
  robot_ip: string;
  sport_mode: SportMode;
  sport_mode_source: string;
  moving: boolean;
  last_error: string | null;
  routine: string | null;
  voice: { ptt: "idle" | "listening"; implemented: boolean };
}

export interface CommandInfo {
  key: string;
  label: string;
  icon: string;
  group: string;
  caution: boolean;
  available: boolean;
}

export interface Catalog {
  sport_mode: SportMode;
  groups: { key: string; label: string }[];
  commands: CommandInfo[];
}

export class ApiError extends Error {}

async function call<T>(method: string, path: string, body?: unknown): Promise<T> {
  const res = await fetch(path, {
    method,
    headers: body === undefined ? undefined : { "Content-Type": "application/json" },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  let data: any = null;
  try {
    data = await res.json();
  } catch {
    /* empty body */
  }
  if (!res.ok) {
    const msg = data?.error ?? data?.detail ?? `${res.status} ${res.statusText}`;
    throw new ApiError(typeof msg === "string" ? msg : JSON.stringify(msg));
  }
  return data as T;
}

export const api = {
  status: () => call<Status>("GET", "/api/status"),
  commands: () => call<Catalog>("GET", "/api/commands"),
  command: (key: string) => call<{ ok: boolean; api_id: number }>("POST", `/api/command/${key}`),
  stop: () => call("POST", "/api/stop"),
  move: (x: number, y: number, yaw: number) => call("POST", "/api/move", { x, y, yaw }),
  routines: () => call<{ routines: string[]; current: string | null }>("GET", "/api/routines"),
  routine: (name: string) => call("POST", "/api/routine", { name }),
  setting: (key: string, value: unknown) => call("POST", "/api/setting", { key, value }),
  sportMap: (mode: "auto" | "normal" | "mcf") => call("POST", "/api/sport-map", { mode }),
  ptt: (state: "start" | "stop") => call("POST", "/api/voice/ptt", { state }),
};
