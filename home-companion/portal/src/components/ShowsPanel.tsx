const LABELS: Record<string, { label: string; icon: string; desc: string }> = {
  ymca: { label: "YMCA", icon: "🏗️", desc: "2 min dance routine" },
  yakkos_world: { label: "Yakko's World", icon: "🌍", desc: "Nations of the World" },
};

interface Props {
  routines: string[];
  current: string | null;
  onStart: (name: string) => void;
}

export function ShowsPanel({ routines, current, onStart }: Props) {
  if (!routines.length) return <p className="empty">No routines available.</p>;
  return (
    <div className="shows">
      {routines.map((r) => {
        const meta = LABELS[r] ?? { label: r, icon: "🎵", desc: "" };
        return (
          <button key={r} className={`show ${current === r ? "playing" : ""}`}
                  disabled={!!current} onClick={() => onStart(r)}>
            <span className="icon">{meta.icon}</span>
            <span className="label">{meta.label}</span>
            <span className="desc">{current === r ? "Performing… (Stop to end)" : meta.desc}</span>
          </button>
        );
      })}
      <p className="note">Shows need their songs in the media folder on the Jetson.</p>
    </div>
  );
}
