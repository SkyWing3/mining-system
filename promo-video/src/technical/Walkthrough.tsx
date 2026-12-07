import type { ReactNode } from "react";
import { Easing, Interactive, OffthreadVideo, Sequence, interpolate, staticFile, useCurrentFrame } from "remotion";

export const recording = (name: string) => staticFile(`technical/recordings/${name}.mp4`);

export function Walkthrough({ clip, children }: { clip: string; children: ReactNode }) {
  return (
    <>
      <div style={{
        position: "absolute", top: 108, left: 130, width: 1660, height: 892,
        overflow: "hidden", borderRadius: 12, boxShadow: "0 0 0 1px #728894, 0 18px 56px #0008",
        background: "#f3efec",
      }}>
        <OffthreadVideo name="Grabación continua del navegador" src={recording(clip)} muted style={{ width: "100%", height: "100%" }} />
      </div>
      {children}
    </>
  );
}

export function Action({ from, duration, children }: { from: number; duration: number; children: string }) {
  return (
    <Sequence name={children} from={from} durationInFrames={duration} layout="none">
      <ActionLabel>{children}</ActionLabel>
    </Sequence>
  );
}

function ActionLabel({ children }: { children: string }) {
  const frame = useCurrentFrame();
  const opacity = interpolate(frame, [0, 9], [0, 1], { extrapolateRight: "clamp" });
  const shift = interpolate(frame, [0, 12], [10, 0], {
    easing: Easing.out(Easing.cubic), extrapolateRight: "clamp",
  });
  return (
    <div style={{
      position: "absolute", left: 130, bottom: 24, display: "flex", gap: 14, alignItems: "center",
      opacity, transform: `translateY(${shift}px)`,
    }}>
      <span style={{ width: 9, height: 9, borderRadius: "50%", background: "#82d7d2", boxShadow: "0 0 0 5px #82d7d228" }} />
      <Interactive.Div name="Acción en pantalla" style={{ fontSize: 24, color: "#eef3f5", fontWeight: 600 }}>
        {children}
      </Interactive.Div>
    </div>
  );
}
