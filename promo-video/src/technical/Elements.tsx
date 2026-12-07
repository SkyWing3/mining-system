import type { ReactNode } from "react";
import { Audio } from "@remotion/media";
import {
  AbsoluteFill,
  Easing,
  Interactive,
  OffthreadVideo,
  interpolate,
  interpolateColors,
  staticFile,
  useCurrentFrame,
} from "remotion";
import code from "./source-code.json";
import database from "./database.json";
import { recording } from "./Walkthrough";

const asset = (path: string) => staticFile(`technical/${path}`);
const mono = '"SFMono-Regular", Consolas, "Liberation Mono", monospace';
const ink = "#eaf0f3";
const muted = "#9baebc";
const accent = "#f4c283";
const cyan = "#82d7d2";
const panel = "#15232d";

export function Narration({ clip, from = 4, name = "Narración" }: { clip: string; from?: number; name?: string }) {
  return <Audio name={name} src={asset(`voice/${clip}.m4a`)} from={from} />;
}

function reveal(frame: number, start: number, duration: number) {
  return interpolate(frame, [start, start + duration], [0, 1], {
    easing: Easing.out(Easing.cubic),
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
}

export function Scene({
  chapter,
  title,
  children,
  note,
  walkthrough = false,
}: {
  chapter: string;
  title: string;
  children: ReactNode;
  note?: string;
  walkthrough?: boolean;
}) {
  const frame = useCurrentFrame();
  const entrance = reveal(frame, 0, 15);
  return (
    <AbsoluteFill style={{ background: "#101b23", color: ink, fontFamily: "Arial, sans-serif" }}>
      <div style={{ position: "absolute", inset: 0, background: "radial-gradient(ellipse at 100% 0%, #243842 0%, transparent 57%)" }} />
      <div style={{ position: "absolute", top: 31, left: 100, right: 100, display: "flex", alignItems: "baseline", gap: 27,
          opacity: entrance, transform: `translateX(${(1 - entrance) * -22}px)` }}>
        <Interactive.Div name="Capítulo" style={{ fontSize: 22, color: accent, fontWeight: 700, letterSpacing: 3, whiteSpace: "nowrap" }}>{chapter}</Interactive.Div>
        <div style={{ width: 46, height: 1, background: "#57707b", alignSelf: "center" }} />
        <Interactive.Div name="Título" style={{ fontSize: 47, fontWeight: 700, letterSpacing: -1.3 }}>{title}</Interactive.Div>
      </div>
      {children}
      <div style={{ position: "absolute", bottom: 28, left: 100, right: 100, display: "flex", justifyContent: walkthrough ? "flex-end" : "space-between", alignItems: "baseline" }}>
        {!walkthrough && <span style={{ fontSize: 21, fontWeight: 700, letterSpacing: 1, color: cyan }}>MINING SYSTEM</span>}
        {note && <Interactive.Div name="Procedencia" style={{ fontSize: 21, color: muted }}>{note}</Interactive.Div>}
      </div>
    </AbsoluteFill>
  );
}

const keywords = /("(?:[^"\\]|\\.)*"|'(?:[^'\\]|\\.)*'|\/\/.*|\b(?:public|async|await|return|throw|new|null|var|using|if|case|switch|break|export|const|false|true|SELECT|FROM|AS|WHERE|ORDER BY|LIMIT|SHOW TABLES|DESC|AND|IS NOT NULL)\b)/g;

function Highlight({ line }: { line: string }) {
  return <>{line.split(keywords).map((token, index) => {
    let color = "#dce7ee";
    if (index % 2 === 1) {
      color = token.startsWith("//") ? "#97b2b9" : /^["']/.test(token) ? "#efc58e" : "#98c9ff";
    }
    return <span key={index} style={{ color }}>{token}</span>;
  })}</>;
}

export function Code({
  snippet, block = 0, focus, label, detail,
}: {
  snippet: keyof typeof code;
  block?: number;
  focus: readonly number[];
  label: string;
  detail: string;
}) {
  const frame = useCurrentFrame();
  const { path, blocks } = code[snippet];
  const { start, lines } = blocks[block];
  const side = reveal(frame, 9, 23);
  return (
    <div style={{ position: "absolute", top: 127, left: 100, right: 100, bottom: 92, display: "grid", gridTemplateColumns: "1298px 1fr", gap: 28 }}>
      <div style={{ background: panel, border: "1px solid #3e535f", borderRadius: 14, alignSelf: "stretch", overflow: "hidden" }}>
        <div style={{
          padding: "19px 28px", color: cyan, background: "#22333e", font: `23px ${mono}`,
          display: "flex", justifyContent: "space-between", gap: 20,
        }}>
          <span>{path}</span><span style={{ color: muted }}>{start}–{start + lines.length - 1}</span>
        </div>
        <div style={{ padding: "22px 23px", fontFamily: mono, fontSize: 21, lineHeight: "29px" }}>
          {lines.map((line, index) => {
            const number = start + index;
            const marked = number >= focus[0] && number <= focus[1];
            const highlight = marked ? reveal(frame, 7 + (number - focus[0]) * 2, 15) : 0;
            const visible = reveal(frame, index, 12);
            const indent = snippet === "realtime" ? 4 : 8;
            const text = line.startsWith(" ".repeat(indent)) ? line.slice(indent) : line;
            return (
              <div key={number} style={{
                display: "grid", gridTemplateColumns: "51px 1fr", padding: "0 10px",
                borderLeft: `3px solid ${interpolateColors(highlight, [0, 1], [panel, cyan])}`,
                background: `linear-gradient(90deg, #26434a ${highlight * 100}%, transparent ${highlight * 100}%)`,
                opacity: visible, transform: `translateY(${(1 - visible) * 8}px)`,
              }}>
                <span style={{ color: marked ? cyan : muted }}>{number}</span>
                <span style={{ whiteSpace: "pre-wrap", overflowWrap: "anywhere", minHeight: 29 }}><Highlight line={text} /></span>
              </div>
            );
          })}
        </div>
      </div>
      <div style={{
        alignSelf: "center", borderTop: "2px solid #5e8992", paddingTop: 26, paddingRight: 8,
        opacity: side, transform: `translateY(${(1 - side) * 22}px)`,
      }}>
        <Interactive.Div name="Concepto" style={{ fontSize: 46, fontWeight: 700, lineHeight: 1.1, color: accent }}>{label}</Interactive.Div>
        <Interactive.Div name="Explicación" style={{ fontSize: 31, marginTop: 22, lineHeight: 1.38, color: ink }}>{detail}</Interactive.Div>
      </div>
    </div>
  );
}

export function Query({
  result, title, emphasize, detail,
}: {
  result: keyof typeof database;
  title: string;
  emphasize?: string;
  detail: string;
}) {
  const frame = useCurrentFrame();
  const data = database[result];
  const { columns } = data;
  const command = data.query.slice(0, Math.round(data.query.length * reveal(frame, 0, 33)));
  const typedLines = command.split("\n");
  const queryLines = data.query.split("\n");
  const resultOpacity = reveal(frame, 30, 18);
  const explanation = reveal(frame, 48, 18);
  return (
    <div style={{ position: "absolute", inset: "140px 100px 112px", display: "flex", flexDirection: "column", gap: 26 }}>
      <div style={{ borderRadius: 14, overflow: "hidden", border: "1px solid #48606b", background: panel }}>
        <Interactive.Div name="Nombre de la consulta" style={{ padding: "17px 26px", fontSize: 25, color: accent, fontWeight: 700, background: "#22333e" }}>{title}</Interactive.Div>
        <pre style={{ padding: "17px 26px", margin: 0, lineHeight: 1.35, font: `25px/1.42 ${mono}`, color: ink }}>
          {queryLines.map((_, index) => <div key={index} style={{ minHeight: 35.5 }}><Highlight line={typedLines[index] ?? ""} />
            {frame < 33 && index === typedLines.length - 1 && <span style={{ color: cyan }}>▌</span>}
          </div>)}
        </pre>
      </div>
      <div style={{
        background: panel, borderRadius: 14, overflow: "hidden", border: "1px solid #48606b",
        opacity: resultOpacity, transform: `translateY(${(1 - resultOpacity) * 16}px)`,
      }}>
        <table style={{ width: "100%", borderCollapse: "collapse", color: ink, font: `24px ${mono}`, textAlign: "left" }}>
          <thead style={{ background: "#253e4a", color: cyan }}>
            <tr>{columns.map(column => <th key={column} style={{ padding: "20px 19px", fontWeight: 700 }}>{column}</th>)}</tr>
          </thead>
          <tbody>
            {data.rows.map((row, index) => {
              const active = emphasize !== undefined && row.includes(emphasize);
              const base = index % 2 ? "#192a34" : panel;
              const selected = active ? reveal(frame, 47 + index * 3, 18) : 0;
              return (
                <tr key={index} style={{
                  opacity: reveal(frame, 34 + index * 3, 14),
                  background: interpolateColors(selected, [0, 1], [base, "#2a494d"]),
                }}>
                  {row.map((value, i) => <td key={columns[i]} style={{ padding: "15px 19px", borderBottom: "1px solid #304752", color: active ? "#e0ffef" : value === "NULL" ? muted : ink }}>{value}</td>)}
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      <Interactive.Div name="Lectura de la tabla" style={{ fontSize: 31, marginTop: 3, lineHeight: 1.3, color: "#c4d6df", opacity: explanation,
        transform: `translateY(${(1 - explanation) * 15}px)` }}>{detail}</Interactive.Div>
    </div>
  );
}

export function TitleCard({ closing = false }: { closing?: boolean }) {
  const frame = useCurrentFrame();
  const title = reveal(frame, 0, 22);
  const screen = reveal(frame, 10, 32);
  const subtitle = reveal(frame, 17, 24);
  const chapters = closing ? ["Manilla", "Backend", "MySQL", "Dashboard"] : ["Frontend", "Backend", "Base de datos"];
  const cues = closing ? [44, 94, 152, 212] : [110, 174, 240];
  return (
    <AbsoluteFill style={{ color: ink, fontFamily: "Arial, sans-serif", background: "radial-gradient(ellipse at 85% 40%, #30555f, #131e27 72%)" }}>
      <div style={{ position: "absolute", left: 102, top: 143, width: 615, opacity: title, transform: `translateY(${(1 - title) * 28}px)` }}>
        <Interactive.Div name="Contexto" style={{ color: accent, fontSize: 25, fontWeight: 700, letterSpacing: 3 }}>CENTRAL DE OPERACIONES</Interactive.Div>
        <Interactive.Div name="Título principal" style={{ marginTop: 38, fontWeight: 800, fontSize: 115, letterSpacing: -6, lineHeight: 0.91 }}>
          {closing ? "Del sensor al panel" : "Mining System"}
        </Interactive.Div>
        <Interactive.Div name="Descripción" style={{ marginTop: 42, maxWidth: 540, fontSize: 38, lineHeight: 1.24, color: "#c4d6df", opacity: subtitle }}>
          {closing ? "Reportes, lecturas y avisos en un mismo circuito." : "Cómo funciona el monitoreo de manillas en la mina."}
        </Interactive.Div>
      </div>
      <div style={{
        position: "absolute", top: 171, left: 747, width: 1070, height: 575.125, borderRadius: 14, overflow: "hidden",
        boxShadow: "0 0 0 1px #738794, 0 34px 80px #0009", opacity: screen,
        transform: `translateX(${(1 - screen) * 52}px) scale(${0.96 + screen * 0.04})`,
      }}>
        <OffthreadVideo name="Dashboard real grabado" src={recording("outro")} muted trimBefore={closing ? 0 : 30} style={{ width: "100%", height: "100%" }} />
      </div>
      <div style={{ position: "absolute", left: 100, right: 100, top: 846, display: "flex", gap: 26 }}>
        {chapters.map((name, index) => {
          const step = reveal(frame, cues[index], 25);
          return (
            <div key={name} style={{
              flex: 1, paddingTop: 27, display: "flex", alignItems: "center", position: "relative",
              justifyContent: "space-between", fontSize: 37, fontWeight: 700,
              color: interpolateColors(step, [0, 1], [muted, cyan]),
            }}>
              <div style={{ position: "absolute", top: 0, left: 0, right: 0, height: 2, background: "#48656f" }}>
                <div style={{ height: 3, width: `${step * 100}%`, background: cyan }} />
              </div>
              <div>{name}</div>
              {closing && index < 3 && <span style={{ color: accent, fontSize: 32, opacity: step }}>→</span>}
            </div>
          );
        })}
      </div>
    </AbsoluteFill>
  );
}
