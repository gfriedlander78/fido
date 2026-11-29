import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { api, Catalog, CommandInfo } from "./api";
import { useDaemon } from "./useDaemon";
import { useToast } from "./toast";
import { Joystick } from "./components/Joystick";
import { StatusPill } from "./components/StatusPill";
import { TrickGrid } from "./components/TrickGrid";
import { PushToTalk } from "./components/PushToTalk";
import { ShowsPanel } from "./components/ShowsPanel";
import { SettingsPanel } from "./components/SettingsPanel";

const QUICK = ["stand", "sit", "down", "recover"];
const EXTRA_TABS = [
  { key: "shows", label: "Shows" },
  { key: "settings", label: "Settings" },
];
const MOVE_HZ = 10;

export default function App() {
  const toast = useToast();
  const { status, link, sendMove } = useDaemon();
  const [catalog, setCatalog] = useState<Catalog | null>(null);
  const [routines, setRoutines] = useState<string[]>([]);
  const [tab, setTab] = useState("greetings");
  const [busy, setBusy] = useState<string | null>(null);

  const loadCatalog = useCallback(() => {
    api.commands().then(setCatalog).catch(() => undefined);
  }, []);

  // Refetch the catalog whenever the daemon's command map changes or we reconnect.
  useEffect(() => {
    if (link === "up") loadCatalog();
  }, [link, status?.sport_mode, loadCatalog]);

  useEffect(() => {
    if (link === "up") api.routines().then((r) => setRoutines(r.routines)).catch(() => undefined);
  }, [link]);

  const byKey = useMemo(() => {
    const m: Record<string, CommandInfo> = {};
    catalog?.commands.forEach((c) => (m[c.key] = c));
    return m;
  }, [catalog]);

  const run = async (c: CommandInfo) => {
    setBusy(c.key);
    try {
      await api.command(c.key);
      toast(`${c.icon} ${c.label}`, "ok");
    } catch (e: any) {
      toast(e.message ?? String(e), "error");
    } finally {
      setBusy(null);
    }
  };

  const stop = async () => {
    stick.current = { x: 0, y: 0, yaw: 0 };
    try {
      await api.stop();
      toast("✋ Stopped", "ok");
    } catch (e: any) {
      toast(e.message ?? String(e), "error");
    }
  };

  // ── joystick: two sticks feed one 10 Hz sender ──────────────────────────
  const stick = useRef({ x: 0, y: 0, yaw: 0 });
  const wasMoving = useRef(false);
  useEffect(() => {
    const id = window.setInterval(() => {
      const { x, y, yaw } = stick.current;
      const moving = x !== 0 || y !== 0 || yaw !== 0;
      if (moving || wasMoving.current) sendMove(x, y, yaw);
      wasMoving.current = moving;
    }, 1000 / MOVE_HZ);
    return () => window.clearInterval(id);
  }, [sendMove]);

  const canDrive = link === "up" && !!status && (status.connected || status.simulated);
  const groups = catalog?.groups ?? [];
  const tabs = [...groups.filter((g) => g.key !== "posture"), { key: "posture", label: "Basics" }, ...EXTRA_TABS];
  const tabCommands = catalog?.commands.filter((c) => c.group === tab) ?? [];

  return (
    <div className="app">
      <header className="topbar">
        <div className="brand">🐕 Fido</div>
        <StatusPill status={status} link={link} />
        {status?.routine && <div className="now-playing">🎵 {status.routine}</div>}
        <div className="spacer" />
        <button className="stop-btn" onClick={stop}>STOP</button>
      </header>

      <main className="layout">
        <aside className="side left">
          <div className="quick">
            {QUICK.map((k) => byKey[k]).filter(Boolean).map((c) => (
              <button key={c.key} className={`quick-btn ${busy === c.key ? "busy" : ""}`}
                      disabled={!c.available} onClick={() => run(c)}>
                <span className="icon">{c.icon}</span>
                <span>{c.label}</span>
              </button>
            ))}
          </div>
          <Joystick
            label="Move"
            disabled={!canDrive}
            onChange={(dx, dy) => {
              stick.current = { ...stick.current, x: dy, y: -dx };
            }}
          />
        </aside>

        <section className="center">
          <nav className="tabs">
            {tabs.map((t) => (
              <button key={t.key} className={tab === t.key ? "active" : ""} onClick={() => setTab(t.key)}>
                {t.label}
              </button>
            ))}
          </nav>
          <div className="panel">
            {tab === "shows" ? (
              <ShowsPanel
                routines={routines}
                current={status?.routine ?? null}
                onStart={(name) =>
                  api.routine(name).then(() => toast(`🎵 Starting ${name}`, "ok"))
                    .catch((e) => toast(e.message, "error"))
                }
              />
            ) : tab === "settings" ? (
              <SettingsPanel status={status} onCatalogChange={loadCatalog} />
            ) : catalog ? (
              <TrickGrid
                commands={tabCommands}
                busyKey={busy}
                onRun={run}
                onCautionArmed={(c) => toast(`Make sure there's room. Tap ${c.label} again to go.`, "info")}
              />
            ) : (
              <p className="empty">{link === "down" ? "Waiting for the daemon…" : "Loading…"}</p>
            )}
          </div>
        </section>

        <aside className="side right">
          <PushToTalk active={status?.voice.ptt === "listening"} />
          <Joystick
            label="Turn"
            axes="x"
            disabled={!canDrive}
            onChange={(dx) => {
              stick.current = { ...stick.current, yaw: -dx };
            }}
          />
        </aside>
      </main>
    </div>
  );
}
