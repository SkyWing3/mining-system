import { Easing, Img, Interactive, OffthreadVideo, Sequence, interpolate, staticFile, useCurrentFrame } from "remotion";
import { Scene } from "./Elements";
import { Action, Walkthrough, recording } from "./Walkthrough";
import timing from "./live-timing.json";

const states = [
  { label: "Normal", range: "Menos de 32 °C", value: "29,4 °C", detail: "Todavía está por debajo del primer umbral.", color: "#9dd9d0" },
  { label: "Precaución", range: "De 32 a menos de 38 °C", value: "35,8 °C", detail: "Supera 32 °C y sigue por debajo de 38 °C.", color: "#f4c283" },
  { label: "Peligro", range: "Desde 38 °C", value: "39,5 °C", detail: "Supera 38 °C. Por eso la central muestra la franja roja.", color: "#ff9eac" },
];

const appearance = (frame: number, start: number) => interpolate(frame, [start, start + 14], [0, 1], {
  easing: Easing.out(Easing.cubic),
  extrapolateLeft: "clamp",
  extrapolateRight: "clamp",
});

function LiveDetail() {
  const frame = useCurrentFrame() + timing.focus;
  const index = frame >= timing.danger ? 2 : frame >= timing.caution ? 1 : frame >= timing.normal ? 0 : -1;
  const state = index >= 0 ? states[index] : undefined;
  const start = [timing.normal, timing.caution, timing.danger][index] ?? timing.thresholds;
  const shift = appearance(frame, start);
  const dangerShift = appearance(frame, timing.danger);
  const enter = appearance(frame, timing.focus);
  const gas = appearance(frame, timing.gas);
  return (
    <div style={{ position: "absolute", inset: "145px 100px 100px", opacity: enter }}>
      <div style={{ position: "absolute", width: 836 }}>
        <Interactive.Div name="Tarjeta real de monitoreo" style={{ color: "#b2c4cf", fontSize: 24, fontWeight: 700, marginBottom: 18 }}>
          Manilla 01 · Galería norte
        </Interactive.Div>
        <div style={{
          position: "relative", overflow: "hidden", width: 836, height: 577,
          borderRadius: 14, background: "#f3efec", outline: "1px solid #728894",
        }}>
          <OffthreadVideo
            name="Detalle de la tarjeta en la grabación"
            src={recording("live-levels")}
            trimBefore={timing.focus}
            muted
            style={{
              position: "absolute", left: -448, top: index === 2 ? -467 : -368,
              width: 2944, height: 1582.4, maxWidth: "none",
            }}
          />
          <div style={{
            position: "absolute", top: frame >= timing.gas ? 161 : 258, left: 31, right: 17, height: 91,
            border: `2px solid ${frame >= timing.gas ? "#ad743b" : index === 2 ? "#a64758" : index === 1 ? "#ad743b" : "#45877f"}`,
            borderRadius: 8, opacity: enter * 0.85, pointerEvents: "none",
          }} />
        </div>
      </div>
      <div style={{ position: "absolute", left: 894, width: 826 }}>
        <Interactive.Div name="Variable observada" style={{ color: "#f3f6f7", fontSize: 47, fontWeight: 700, letterSpacing: -1, marginBottom: 24 }}>Temperatura ambiente</Interactive.Div>
        <div style={{ display: "flex", flexDirection: "column", gap: 9 }}>
          {states.map((rule, i) => {
            const selected = i === index;
            const shown = appearance(frame, timing.thresholds + [0, 21, 74][i]);
            return (
              <div key={rule.label} style={{
                display: "flex", justifyContent: "space-between", alignItems: "center", minHeight: 65,
                boxSizing: "border-box", padding: "10px 20px", gap: 16, borderRadius: 9,
                background: selected ? "#2b414b" : "#182730",
                border: `1px solid ${selected ? rule.color : "#354d58"}`,
                fontSize: 28, opacity: shown, transform: `translateY(${(1 - shown) * 10}px)`,
              }}>
                <span style={{ fontWeight: 700, color: rule.color }}>{rule.label}</span>
                <span style={{ color: "#eaf0f3" }}>{rule.range}</span>
              </div>
            );
          })}
        </div>
        {state ? (
          <div style={{ opacity: shift, transform: `translateY(${(1 - shift) * 15}px)`, marginTop: 28 }}>
            <div style={{ color: state.color, fontSize: 94, fontWeight: 800, letterSpacing: -4, lineHeight: 1.03 }}>{state.value}</div>
            <Interactive.Div name="Motivo del cambio" style={{ color: "#eef3f5", fontSize: 32, lineHeight: 1.28, marginTop: 12 }}>
              {state.detail}
            </Interactive.Div>
          </div>
        ) : (
          <div style={{
            position: "absolute", top: 125 + 195 * appearance(frame, timing.thresholds), left: 0, right: 0,
            fontSize: 32, color: "#c6d5dc", lineHeight: 1.35,
          }}>
            <Interactive.Div name="Origen del nivel" style={{ fontWeight: 700, color: "#9dd9d0", marginBottom: 12 }}>
              La manilla clasifica. La central muestra el nivel.
            </Interactive.Div>
            <Interactive.Div name="Regla de prioridad">
              Si los sensores informan estados distintos, prevalece el nivel más alto confirmado.
            </Interactive.Div>
            <div style={{ color: "#a9bcc7", fontSize: 26, marginTop: 12 }}>
              La configuración de ejemplo confirma el cambio tras 3 muestras consecutivas.
            </div>
          </div>
        )}
        {frame >= timing.gas && (
          <div style={{
            marginTop: 24, borderTop: "1px solid #58717c", paddingTop: 16, color: "#c6d5dc",
            fontSize: 27, lineHeight: 1.25, opacity: gas,
          }}>
            <span style={{ fontWeight: 700, color: "#f4c283" }}>CO · 48 ppm</span> · Supera 35 ppm, pero queda por debajo del límite de Peligro de 200 ppm.
          </div>
        )}
      </div>
      {frame >= timing.danger && (
        <div style={{ position: "absolute", top: 706, left: 0, right: 0, opacity: dangerShift }}>
          <Interactive.Div name="Alerta visible en el panel" style={{ color: "#ffbbc4", fontSize: 25, fontWeight: 700, marginBottom: 10 }}>Franja de peligro en la central</Interactive.Div>
          <Img name="Franja real de peligro grabada" src={staticFile("technical/recordings/live-band.png")} style={{ display: "block", width: "100%", borderRadius: 6 }} />
        </div>
      )}
      <div style={{ position: "absolute", left: 0, top: 878, color: "#b2c4cf", fontSize: 21 }}>
        Umbrales de subida · Valores configurables de settings.example.json
      </div>
    </div>
  );
}

function LiveOpening() {
  const frame = useCurrentFrame();
  return (
    <div style={{ position: "absolute", inset: 0, opacity: 1 - appearance(frame, timing.focus) }}>
      <Walkthrough clip="live-levels">
        <Action from={0} duration={timing.focus}>Seguir las lecturas de Manilla 01</Action>
      </Walkthrough>
    </div>
  );
}

export function LiveLevels() {
  return (
    <Scene chapter="FRONTEND" title="Qué activa Precaución y Peligro" note="Interfaz del proyecto · Datos simulados" walkthrough>
      <Sequence name="Abrir el monitoreo en vivo" durationInFrames={timing.focus + 14} layout="none">
        <LiveOpening />
      </Sequence>
      <Sequence name="Umbrales y cambios de la tarjeta" from={timing.focus} layout="none">
        <LiveDetail />
      </Sequence>
    </Scene>
  );
}
