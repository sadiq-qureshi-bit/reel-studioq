import React from "react";
import { useCurrentFrame } from "remotion";
import { loadFont } from "@remotion/google-fonts/Anton";
import { brand } from "../../brand";
import { ReelFrame, type ReelProps } from "../../components";
import words from "../../../public/reels/cooper/captions.words.json";

const { fontFamily } = loadFont();
const PART = 1;
// [spoken line, place, action]
const LINES: [string, string, string][] = [
  ["At 3:07 in the morning, Eli's phone rang.", "room", "stand"],
  ["The number on the screen was his own.", "room", "fear"],
  ["He should not have answered. He did.", "room", "stand"],
  ["A voice whispered, do not open your front door.", "dark", "fear"],
  ["It was his voice. Older. Tired. Terrified.", "dark", "stand"],
  ["Then someone knocked. Three slow knocks.", "door", "fear"],
  ["Eli looked through the peephole. The hallway was empty.", "door", "stand"],
  ["But under the door, a wet photograph slid inside.", "door", "fear"],
  ["It showed him, asleep in his bed, taken tonight.", "room", "fear"],
  ["The phone spoke again. It is already inside. Run.", "dark", "run"],
  ["He ran down the stairs and into the empty street.", "street", "run"],
  ["Every window in the city was dark, except one.", "street", "walk"],
  ["His own window. And someone was standing in it.", "street", "fear"],
  ["It raised its hand, and waved.", "window", "stand"],
  ["His phone buzzed. One new message. Sent tomorrow.", "forest", "walk"],
  ["It said, you always run to the woods. That is where we find you.", "forest", "fear"],
  ["Behind him, a branch snapped.", "forest", "stand"],
  ["And his phone began to ring. It was 3:07 again.", "forest", "run"],
];

const all = words as { word: string; start: number; end: number }[];
const last = all.length ? all[all.length - 1].end : 60;
export const durationInFrames = Math.max(2130, Math.round((last + 4) * 30));

const starts: number[] = [];
LINES.reduce((n, l) => { starts.push(Math.round((all[n]?.start ?? n / 2.4) * 30)); return n + l[0].split(/\s+/).length; }, 0);

const Guy = ({ x, y, s = 1, act, shadow = false }: any) => {
  const f = useCurrentFrame();
  const run = act === "run", move = run || act === "walk";
  const p = Math.sin(f / (run ? 3 : 6));
  const leg = move ? p * (run ? 75 : 45) : 14;
  const arm = move ? -p * 60 : 0;
  const shake = act === "fear" ? Math.sin(f * 2) * 3 : 0;
  const d = `M0 -110 L${run ? -25 : 0} 30 M${run ? -25 : 0} 30 L${leg} 100 L${leg - (move ? 25 : -8)} 170 M${run ? -25 : 0} 30 L${-leg} 100 L${-leg - (move ? 45 : 8)} 170 ` +
    (act === "fear" ? "M0 -85 L55 -55 L30 -135 M0 -85 L-55 -55 L-30 -135" : `M0 -85 L${40 + arm / 2} -35 L${60 + arm} 25 M0 -85 L${-40 - arm / 2} -35 L${-55 - arm} 25`);
  const c = shadow ? "#000" : "#fff";
  return (
    <g transform={`translate(${x + shake} ${y + (move ? Math.abs(p) * -14 : Math.sin(f / 15) * 3)}) scale(${s})`} style={{ filter: shadow ? "none" : "drop-shadow(0 0 18px #bfe0ff)" }}>
      <path d={d} fill="none" stroke={c} strokeWidth="18" strokeLinecap="round" strokeLinejoin="round" />
      <circle cy="-160" r="46" fill={c} />
      {shadow && <><circle cx="-16" cy="-165" r="7" fill="#ff2a2a" /><circle cx="16" cy="-165" r="7" fill="#ff2a2a" /></>}
    </g>
  );
};

const City = ({ shift, lit }: any) => (
  <>{Array.from({ length: 11 }, (_, k) => {
    const x = ((k * 190 - shift) % 2090 + 2090) % 2090 - 200, h = 420 + ((k * 137) % 420);
    return <g key={k}><rect x={x} y={1400 - h} width="160" height={h} fill="#0a0f1f" />{lit && Array.from({ length: 12 }, (_, j) => <rect key={j} x={x + 22 + (j % 3) * 44} y={1440 - h + Math.floor(j / 3) * 80} width="22" height="34" fill={(k + j) % 7 ? "#111a30" : "#ffd36b"} />)}</g>;
  })}</>
);

const Scene = ({ place, act, t }: any) => {
  const sky: any = { room: ["#070a16", "#1d2746"], dark: ["#000", "#2b0508"], door: ["#0b0807", "#33241c"], street: ["#050a18", "#27406b"], window: ["#050a18", "#1b2b4a"], forest: ["#03100d", "#1d3b33"] }[place];
  const flick = t % 47 < 4 ? 0.3 : 1;
  const run = act === "run";
  return (
    <>
      <defs><linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor={sky[0]} /><stop offset="0.75" stopColor={sky[1]} /><stop offset="1" stopColor="#000" /></linearGradient></defs>
      <rect width="1080" height="1920" fill="url(#sky)" />
      {place === "room" && <><g opacity="0.9"><rect x="650" y="620" width="290" height="360" fill="#31497a" /><path d="M795 620 V980 M650 800 H940" stroke="#070a16" strokeWidth="16" /><circle cx="880" cy="690" r="40" fill="#eef3ff" /></g><path d="M60 1400 V1260 H520 V1400 M60 1260 V1120" stroke="#000" strokeWidth="50" fill="none" /></>}
      {place === "door" && <g><rect x="580" y="640" width="360" height="760" fill="#120b08" stroke="#6b4a35" strokeWidth="14" /><circle cx="760" cy="880" r="14" fill="#ffd36b" opacity={flick} /><rect x="590" y="1388" width="340" height="12" fill="#ffd36b" opacity={flick * 0.8} />{t > 30 && <rect x={620 - Math.min(t - 30, 80)} y="1400" width="120" height="70" fill="#ddd" transform="rotate(-8 600 1430)" />}</g>}
      {place === "dark" && <circle cx="540" cy="1050" r={380 + Math.sin(t / 8) * 40} fill="#ff1f1f" opacity="0.12" />}
      {(place === "street" || place === "window") && <City shift={run ? t * 9 : t} lit={place === "street"} />}
      {place === "window" && <g><rect x="250" y="560" width="580" height="720" fill="#ffd36b" opacity={flick} /><Guy x={540} y={960} s={1.7} act="stand" shadow /><path d={`M610 850 L700 780 L${730 + Math.sin(t / 6) * 50} 660`} stroke="#000" strokeWidth="30" fill="none" strokeLinecap="round" /><path d="M540 560 V1280 M250 920 H830" stroke="#0a0f1f" strokeWidth="12" /></g>}
      {place === "forest" && <>{Array.from({ length: 9 }, (_, k) => { const x = ((k * 150 - (run ? t * 11 : t * 0.6)) % 1350 + 1350) % 1350 - 130; return <path key={k} d={`M${x} 1400 L${x + 60} ${420 + (k % 3) * 150} L${x + 120} 1400Z`} fill="#020807" />; })}{t > 45 && <g opacity={Math.min((t - 45) / 40, 1)}><Guy x={900} y={1130} s={1.3} act="stand" shadow /></g>}</>}
      <rect y="1400" width="1080" height="520" fill="#03050a" />
      {place !== "window" && <Guy x={place === "door" || place === "room" ? 330 : 540} y={1230} act={act} />}
      {Array.from({ length: 40 }, (_, k) => <circle key={k} cx={(k * 211 + t * (k % 3)) % 1080} cy={(k * 331 + t * (place === "street" ? 25 : 1.5)) % 1920} r={2 + (k % 3)} fill="#cfe0ff" opacity="0.3" />)}
    </>
  );
};

export const Reel: React.FC<ReelProps> = ({ debugSafeZones, probe }) => {
  const f = useCurrentFrame();
  let i = 0;
  starts.forEach((s, k) => { if (f >= s) i = k; });
  const t = f - starts[i];
  const [, place, act] = LINES[i];
  const n = all.filter((w) => w.start <= f / 30).length - 1;
  const chunk = all.slice(Math.max(0, Math.floor(n / 4) * 4), Math.floor(n / 4) * 4 + 4).map((w) => w.word).join(" ");
  const over = f / 30 > last + 0.8;
  const zoom = 1.02 + Math.min(t * 0.0006, 0.12);
  const shake = place === "dark" ? Math.sin(f * 1.7) * 7 : 0;
  return (
    <ReelFrame brand={brand} audio="reels/cooper/vo.wav" debugSafeZones={debugSafeZones} probe={probe}>
      <svg width="1080" height="1920" viewBox="0 0 1080 1920" style={{ position: "absolute", left: 0, top: 0 }}>
        <g transform={`translate(${540 + shake} 1100) scale(${zoom}) translate(-540 -1100)`}><Scene place={place} act={act} t={t} /></g>
        <rect width="1080" height="1920" fill="#000" opacity={over ? 0.85 : Math.max(0, 1 - t / 8)} />
      </svg>
      <div style={{ position: "absolute", left: 80, right: 80, top: over ? 760 : 300, textAlign: "center", fontFamily, color: "#fff", fontSize: over ? 190 : 92, lineHeight: 1.1, textTransform: "uppercase", textShadow: "0 6px 24px #000" }}>
        {over ? `Part ${PART + 1}?` : chunk}
      </div>
    </ReelFrame>
  );
};
