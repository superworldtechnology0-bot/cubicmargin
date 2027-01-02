"use client";

import { useState } from "react";
import { OrthographicCamera, Vector3 } from "three";
import { Rotate3D, RotateCcw } from "lucide-react";
import { Button } from "./ui/button";
import { Slider } from "./ui/slider";

// Only the projection and relative height are visual. All bid values come from the engine.
export function SlabModel({
  before,
  after,
}: {
  before: number;
  after: number;
}) {
  const [angle, rotate] = useState(34);
  const [drag, track] = useState<{ x: number; start: number }>();
  const a = (angle * Math.PI) / 180;
  const camera = new OrthographicCamera(-320, 320, 196, -196, 1, 2000);
  camera.position.set(Math.sin(a) * 900, 485, Math.cos(a) * 900);
  camera.lookAt(0, 0, 0);
  camera.updateMatrixWorld();
  const v = (x: number, y: number, z: number) => new Vector3(x, y, z);
  const screen = (p: Vector3) => {
    const n = p.clone().project(camera);
    return [(320 + n.x * 320).toFixed(3), (196 - n.y * 196).toFixed(3)];
  };
  const points = (list: Vector3[]) =>
    list.map((p) => screen(p).join(",")).join(" ");
  const plane = (y: number) => [
    v(-194, y, -116),
    v(194, y, -116),
    v(194, y, 116),
    v(-194, y, 116),
  ];
  const split = before !== after;
  const top = Math.max(before, after, 0.01);
  const depth = split
    ? Math.max(9, 92 * (1 - Math.min(before, after) / top))
    : 0;
  const lower = -66,
    cap = lower + 92 - depth,
    lift = split ? 54 : 0;
  function layer(lo: number, hi: number, accent = false) {
    const b = plane(lo),
      t = plane(hi);
    return (
      <g
        stroke={accent ? "#99c4ff" : "#dce7fa"}
        strokeWidth="1"
        strokeLinejoin="round"
      >
        {b.map((p, i) => {
          const j = (i + 1) % 4;
          const normal = b[j]
            .clone()
            .sub(p)
            .cross(t[i].clone().sub(p))
            .normalize();
          if (normal.dot(camera.position) >= 0) return null;
          return (
            <polygon
              key={i}
              fill={
                accent
                  ? i % 2
                    ? "#1235b3"
                    : "#2054e1"
                  : i % 2
                    ? "#8493ab"
                    : "#afbdd4"
              }
              points={points([p, b[j], t[j], t[i]])}
            />
          );
        })}
        <polygon points={points(t)} fill={accent ? "#386af1" : "#e1e9f4"} />
        <g stroke={accent ? "#8fb9ff" : "#a2b1ca"} strokeWidth=".82">
          {Array.from({ length: 9 }, (_, i) => (
            <polyline
              key={i}
              points={points([
                v(-160 + i * 40, hi, -116),
                v(-160 + i * 40, hi, 116),
              ])}
            />
          ))}
          {[-80, -40, 0, 40, 80].map((z) => (
            <polyline
              key={z}
              points={points([v(-194, hi, z), v(194, hi, z)])}
            />
          ))}
        </g>
        <polygon
          points={points(t)}
          fill="url(#slab-grain)"
          stroke="none"
          opacity=".13"
        />
      </g>
    );
  }
  return (
    <div className="interactive-slab">
      <svg
        className="section-model"
        viewBox="0 0 640 392"
        role="img"
        aria-label="Rotatable slab section. Blue shows the thickness difference. Vertical scale exaggerated."
        onPointerDown={(e) => {
          e.currentTarget.setPointerCapture(e.pointerId);
          track({ x: e.clientX, start: angle });
        }}
        onPointerMove={(e) => {
          if (drag)
            rotate(
              Math.round(((drag.start + e.clientX - drag.x) % 360) + 360) % 360,
            );
        }}
        onLostPointerCapture={() => track(undefined)}
        onPointerUp={() => track(undefined)}
        onPointerCancel={() => track(undefined)}
      >
        <defs>
          <pattern
            id="slab-grain"
            width="37"
            height="31"
            patternUnits="userSpaceOnUse"
          >
            <path
              d="M3 4h1m12 7h2m10 9h1m-21 6h1m12-20h1m10 1h2m-16 19h2"
              stroke="#112445"
              strokeWidth="1.4"
            />
          </pattern>
        </defs>
        <g
          fill="none"
          stroke="#779ccd"
          strokeOpacity=".55"
          strokeDasharray="4 5"
        >
          {[-154, 154].map((x) => (
            <polyline
              key={x}
              points={points([v(x, lower, -330), v(x, lower, 330)])}
            />
          ))}
          {[-86, 86].map((z) => (
            <polyline
              key={z}
              points={points([v(-370, lower, z), v(370, lower, z)])}
            />
          ))}
        </g>
        {layer(lower, cap)}
        {split && (
          <>
            {plane(cap).map((p, i) => (
              <polyline
                stroke="#8ebcff"
                key={i}
                strokeWidth="1.4"
                strokeDasharray="4 5"
                points={points([p, plane(cap + lift)[i]])}
              />
            ))}
            {layer(cap + lift, cap + lift + depth, true)}
          </>
        )}
      </svg>
      <div className="model-range">
        <Rotate3D size={19} aria-hidden />
        <Slider
          aria-label="Rotate slab"
          min={0}
          max={360}
          step={1}
          value={[angle]}
          onValueChange={([val]) => rotate(val)}
        />
        <code>{angle}°</code>
        <Button
          type="button"
          variant="ghost"
          aria-label="Reset slab view"
          size="icon"
          onClick={() => rotate(34)}
        >
          <RotateCcw />
        </Button>
      </div>
    </div>
  );
}
