import { Status } from "../api";

interface Props {
  status: Status | null;
  link: "connecting" | "up" | "down";
}

export function StatusPill({ status, link }: Props) {
  let tone = "warn";
  let text = "Connecting…";
  if (link === "down") {
    tone = "bad";
    text = "Can't reach Fido";
  } else if (status) {
    if (status.simulated) {
      tone = "sim";
      text = "Simulated";
    } else if (status.state === "connected") {
      tone = "good";
      text = "Connected";
    } else if (status.state === "connecting") {
      text = "Connecting to dog…";
    } else {
      tone = "bad";
      text = "Dog offline";
    }
  }
  const mode = status?.sport_mode;
  return (
    <div className={`status-pill ${tone}`} title={status?.last_error ?? undefined}>
      <span className="dot" />
      <span>{text}</span>
      {mode && link === "up" && (
        <span className={`mode-tag ${mode}`}>{mode === "unknown" ? "mode ?" : mode.toUpperCase()}</span>
      )}
    </div>
  );
}
