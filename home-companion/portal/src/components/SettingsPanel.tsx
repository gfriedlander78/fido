import { useState } from "react";
import { api, Status } from "../api";
import { useToast } from "../toast";

interface Props {
  status: Status | null;
  onCatalogChange: () => void;
}

export function SettingsPanel({ status, onCatalogChange }: Props) {
  const toast = useToast();
  const [volume, setVolume] = useState(70);
  const [avoid, setAvoid] = useState(false);

  const setMap = (mode: "auto" | "normal" | "mcf") =>
    api
      .sportMap(mode)
      .then(() => {
        onCatalogChange();
        toast(`Command map: ${mode}`, "ok");
      })
      .catch((e) => toast(e.message, "error"));

  return (
    <div className="settings">
      <section>
        <h3>Firmware command map</h3>
        <p className="note">
          Firmware 1.1.7+ uses the MCF ids for a few tricks. Currently{" "}
          <b>{status?.sport_mode ?? "?"}</b> ({status?.sport_mode_source ?? "?"}).
        </p>
        <div className="seg">
          {(["auto", "mcf", "normal"] as const).map((m) => (
            <button key={m} className={status?.sport_mode === m ? "active" : ""} onClick={() => setMap(m)}>
              {m === "auto" ? "Detect" : m.toUpperCase()}
            </button>
          ))}
        </div>
      </section>

      <section>
        <h3>Volume</h3>
        <div className="row">
          <input type="range" min={0} max={100} value={volume}
                 onChange={(e) => setVolume(Number(e.target.value))}
                 onPointerUp={() => api.setting("volume", volume).catch((e) => toast(e.message, "error"))} />
          <span className="val">{volume}%</span>
        </div>
      </section>

      <section>
        <h3>Obstacle avoidance</h3>
        <div className="seg">
          {[true, false].map((v) => (
            <button key={String(v)} className={avoid === v ? "active" : ""}
                    onClick={() =>
                      api.setting("obstacle_avoidance", v)
                        .then(() => setAvoid(v))
                        .catch((e) => toast(e.message, "error"))
                    }>
              {v ? "On" : "Off"}
            </button>
          ))}
        </div>
      </section>

      {status?.last_error && (
        <section>
          <h3>Last error</h3>
          <p className="note mono">{status.last_error}</p>
        </section>
      )}
    </div>
  );
}
