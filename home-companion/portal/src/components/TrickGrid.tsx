import { useRef, useState } from "react";
import { CommandInfo } from "../api";

interface Props {
  commands: CommandInfo[];
  busyKey: string | null;
  onRun: (cmd: CommandInfo) => void;
  onCautionArmed: (cmd: CommandInfo) => void;
}

// Caution tricks (flips, jumps, limp) need a second tap within 3 s.
export function TrickGrid({ commands, busyKey, onRun, onCautionArmed }: Props) {
  const [armed, setArmed] = useState<string | null>(null);
  const timer = useRef<number>();

  const tap = (c: CommandInfo) => {
    if (!c.available) return;
    if (c.caution && armed !== c.key) {
      setArmed(c.key);
      window.clearTimeout(timer.current);
      timer.current = window.setTimeout(() => setArmed(null), 3000);
      onCautionArmed(c);
      return;
    }
    setArmed(null);
    onRun(c);
  };

  return (
    <div className="trick-grid">
      {commands.map((c) => (
        <button
          key={c.key}
          className={[
            "trick",
            `g-${c.group}`,
            c.caution ? "caution" : "",
            armed === c.key ? "armed" : "",
            busyKey === c.key ? "busy" : "",
          ].join(" ")}
          disabled={!c.available}
          title={c.available ? undefined : "Not available in this firmware mode"}
          onClick={() => tap(c)}
        >
          <span className="icon">{c.icon}</span>
          <span className="label">{armed === c.key ? "Tap again" : c.label}</span>
        </button>
      ))}
    </div>
  );
}
