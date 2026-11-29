import { useRef, useState } from "react";

interface Props {
  label: string;
  /** "xy" = free 2-D stick, "x" = horizontal only (turning). */
  axes?: "xy" | "x";
  /** Normalized deflection, right/up positive, each in [-1, 1]. */
  onChange: (dx: number, dy: number) => void;
  disabled?: boolean;
}

const DEADZONE = 0.08;

export function Joystick({ label, axes = "xy", onChange, disabled }: Props) {
  const zone = useRef<HTMLDivElement>(null);
  const pointer = useRef<number | null>(null);
  const [knob, setKnob] = useState({ x: 0, y: 0 });

  const update = (clientX: number, clientY: number) => {
    const el = zone.current;
    if (!el) return;
    const r = el.getBoundingClientRect();
    const radius = r.width / 2;
    let dx = (clientX - (r.left + radius)) / radius;
    let dy = (clientY - (r.top + radius)) / radius;
    if (axes === "x") dy = 0;
    const mag = Math.hypot(dx, dy);
    if (mag > 1) {
      dx /= mag;
      dy /= mag;
    }
    setKnob({ x: dx, y: dy });
    const dz = (v: number) => (Math.abs(v) < DEADZONE ? 0 : v);
    onChange(dz(dx), dz(-dy)); // screen y grows downward; up = positive
  };

  const release = () => {
    pointer.current = null;
    setKnob({ x: 0, y: 0 });
    onChange(0, 0);
  };

  return (
    <div className="joystick">
      <div
        ref={zone}
        className={`joystick-zone ${axes === "x" ? "horizontal" : ""} ${disabled ? "disabled" : ""}`}
        onPointerDown={(e) => {
          if (disabled || pointer.current !== null) return;
          pointer.current = e.pointerId;
          e.currentTarget.setPointerCapture(e.pointerId);
          update(e.clientX, e.clientY);
        }}
        onPointerMove={(e) => {
          if (e.pointerId === pointer.current) update(e.clientX, e.clientY);
        }}
        onPointerUp={(e) => e.pointerId === pointer.current && release()}
        onPointerCancel={(e) => e.pointerId === pointer.current && release()}
      >
        <div
          className="joystick-knob"
          style={{ transform: `translate(calc(-50% + ${knob.x * 60}%), calc(-50% + ${knob.y * 60}%))` }}
        />
      </div>
      <div className="joystick-label">{label}</div>
    </div>
  );
}
