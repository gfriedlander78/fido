import { useState } from "react";
import { api } from "../api";
import { useToast } from "../toast";

// Hold to talk. The voice loop isn't built yet: this just tells the daemon
// start/stop so the wiring and the UI are in place for the next phase.
export function PushToTalk({ active }: { active: boolean }) {
  const toast = useToast();
  const [held, setHeld] = useState(false);
  const on = held || active;

  const start = () => {
    setHeld(true);
    api.ptt("start").catch((e) => toast(String(e.message ?? e), "error"));
  };
  const stop = () => {
    if (!held) return;
    setHeld(false);
    api
      .ptt("stop")
      .then(() => toast("Voice control is coming in the next phase", "info"))
      .catch(() => undefined);
  };

  return (
    <button
      className={`ptt ${on ? "on" : ""}`}
      onPointerDown={(e) => {
        e.currentTarget.setPointerCapture(e.pointerId);
        start();
      }}
      onPointerUp={stop}
      onPointerCancel={stop}
      onContextMenu={(e) => e.preventDefault()}
    >
      <span className="mic">🎙️</span>
      <span>{on ? "Listening…" : "Hold to talk"}</span>
    </button>
  );
}
