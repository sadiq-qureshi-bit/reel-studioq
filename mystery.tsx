import React from "react";
import { useCurrentFrame } from "remotion";
import { brand } from "../../brand";
import { ReelFrame, type ReelProps } from "../../components";
import words from "../../../public/reels/cooper/captions.words.json";

const LINES: [string, string][] = [
  ["Three men vanished from a lighthouse, and they were never found.", "isle"],
  ["This is a true story from December 1900.", "island"],
  ["Three keepers lived alone on a tiny island off Scotland.", "three"],
  ["Their names were James Ducat, Thomas Marshall and Donald McArthur.", "three"],
  ["On December fifteenth, a passing ship noticed something strange.", "ship"],
  ["The lighthouse was completely dark.", "dark"],
  ["Bad weather delayed the relief boat until December twenty sixth.", "storm"],
  ["No one came out to greet it.", "dark"],
  ["A keeper named Joseph Moore went up to the lighthouse alone.", "moore"],
  ["He searched every room. All three men were gone.", "empty"],
  ["Two sets of heavy weather gear were missing.", "coats"],
  ["But one coat was still hanging there.", "coats"],
  ["So one man had gone out into the storm without it. Why?", "storm"],
  ["At the west landing, they found serious storm damage.", "damage"],
  ["The official investigator believed a giant wave swept them away.", "wave"],
  ["But nobody saw it happen, and no bodies were ever found.", "empty"],
  ["So what really happened that day?", "moore"],
  ["Tell me your theory in the comments.", "isle"],
];
const K = { stroke: "#111", strokeWidth: 10, strokeLinecap: "round" as const, strokeLinejoin: "round" as const };

const Stick = ({ x, y, s = 1, mood = "calm", talk = false, hat = false, tie = false, hold, pose = "talk", walk = false }: any) => {
  const f = useCurrentFrame();
  const open = talk && f % 8 < 5;
  const b = mood === "angry" ? 22 : mood === "sad" || mood === "scared" ? -22 : 0;
  const w = Math.sin(f / 5);
  const g = talk ? w * 35 : w * 8;
  const step = walk ? w * 50 : 0;
  const arms = hold ? `M-55 210 L-130 ${300 - g} L-60 ${340 - g * 1.5} M55 210 L140 290 L200 270`
    : pose === "wave" ? `M-55 210 L-125 320 L-90 400 M55 210 L150 170 L${190 + w * 45} 60`
    : pose === "shrug" ? `M-55 210 L-140 290 L-200 ${200 - g} M55 210 L140 290 L200 ${200 - g}`
    : pose === "up" ? `M-55 210 L-150 120 L${-190 + w * 30} 0 M55 210 L150 120 L${190 - w * 30} 0`
    : `M-55 210 L-140 ${290 - g} L-170 ${230 - g * 2} M55 210 L125 320 L90 400`;
  return (
    <g transform={`translate(${x} ${y + Math.sin(f / 10) * 6}) scale(${s})`}>
      <path d={`M-35 420 L${-35 - step} 640 h-25 M35 420 L${35 + step} 640 h25`} {...K} strokeWidth={16} fill="none" />
      <path d="M-45 150 H45 L85 430 H-85Z" fill={tie ? "#3b4666" : "#ddd"} {...K} />
      <path d={arms} {...K} fill="none" />
      {tie && <path d="M-25 155 L0 195 L25 155Z M0 195 L22 300 L0 325 L-22 300Z" fill="#a1232b" {...K} strokeWidth={5} />}
      <circle r="170" fill="#ddd" {...K} />
      <ellipse cx="-55" cy="-15" rx="24" ry={f % 90 < 4 ? 4 : 34} fill="#111" />
      <ellipse cx="55" cy="-15" rx="24" ry={f % 90 < 4 ? 4 : 34} fill="#111" />
      <path d={`M-90 ${-80 - b} L-25 ${-80 + b} M25 ${-80 + b} L90 ${-80 - b}`} {...K} />
      {open ? <ellipse cy="80" rx="40" ry={mood === "scared" ? 48 : 28} fill="#5a1414" {...K} /> : <path d={mood === "sad" || mood === "scared" ? "M-35 90 Q0 60 35 90" : "M-35 75 Q0 98 35 75"} {...K} fill="none" />}
      {hat && <path d="M-200 -120 H200 M-125 -125 Q-110 -260 0 -245 Q110 -260 125 -125Z" fill="#6b5137" {...K} />}
      {hold && <g transform="translate(200 270)">{hold}</g>}
    </g>
  );
};

const starts: number[] = [];
const all = words as { word: string; start: number; end: number }[];
LINES.reduce((n, l) => { starts.push(Math.round((all[n]?.start ?? n / 2.2) * 30)); return n + l[0].split(/\s+/).length; }, 0);

export const durationInFrames = Math.max(2130, Math.round(((all.length ? all[all.length - 1].end : 70) + 2) * 30));

const Sea = ({ f, y = 1300, a = 30, fill = "#1f5f8b" }: any) => <path d={`M0 ${y} ${Array.from({ length: 10 }, (_, k) => `Q${k * 120 + 60} ${y + (k % 2 ? a : -a) * Math.sin(f / 10 + 1)} ${k * 120 + 120} ${y}`).join(" ")} V1920 H0Z`} fill={fill} {...K} />;
const House = ({ on, f }: any) => (
  <g>{on && <path d={`M540 560 L-100 ${360 + Math.sin(f / 15) * 200} V${560 + Math.sin(f / 15) * 200}Z`} fill="#fff3a0" opacity="0.6" />}
    <path d="M160 1320 Q540 1000 920 1320Z" fill="#4d6b45" {...K} /><path d="M470 1150 L495 620 H585 L610 1150Z" fill="#f4f1ea" {...K} /><path d="M482 900 H598" stroke="#b3261e" strokeWidth="60" /><rect x="485" y="520" width="110" height="100" fill={on ? "#ffe066" : "#222"} {...K} /><path d="M470 520 L540 460 L610 520Z" fill="#b3261e" {...K} /></g>
);
const Bg = ({ c, children }: any) => (<><rect width="1080" height="1920" fill={c} />{children}</>);
const Inside = ({ children }: any) => (<Bg c="#d9c7a3"><rect x="390" y="420" width="300" height="300" rx="150" fill="#41546e" {...K} /><rect y="1450" width="1080" height="470" fill="#7a5537" {...K} />{children}</Bg>);

export const Reel: React.FC<ReelProps> = ({ debugSafeZones, probe }) => {
  const f = useCurrentFrame();
  let i = 0;
  starts.forEach((s, k) => { if (f >= s) i = k; });
  const t = f - starts[i], id = LINES[i][1];
  const now = all.filter((w) => w.start <= f / 30).pop();
  const talk = !!now && f / 30 < now.end;
  const walkIn = Math.max(0, 1 - t / 30);
  const zoom = 1 + Math.min(t * 0.0006, 0.12);
  const coat = (x: number, c: string) => <path d={`M${x} 760 L${x - 90} 880 L${x - 50} 910 L${x - 55} 1180 H${x + 55} L${x + 50} 910 L${x + 90} 880Z`} fill={c} {...K} />;
  const scenes: any = {
    isle: <Bg c="#14213d"><House on f={f} /><Sea f={f} /></Bg>,
    island: <Bg c="#8ecae6"><House on={false} f={f} /><Sea f={f} /><text x="540" y="430" textAnchor="middle" fontSize="120" fontWeight="800">1900</text></Bg>,
    three: <Inside>{[230, 540, 850].map((x, k) => <Stick key={x} x={x} y={1020} s={0.62} talk={talk && k === 1} hat={k === 0} pose={k === 2 ? "wave" : "talk"} />)}</Inside>,
    ship: <Bg c="#2b3a67"><House on={false} f={f} /><g transform={`translate(${-250 + t * 7} 1330)`}><path d="M0 0 H330 L270 90 H60Z" fill="#8a3b2e" {...K} /><rect x="110" y="-90" width="100" height="90" fill="#ddd" {...K} /></g><Sea f={f} y={1420} /></Bg>,
    dark: <Bg c="#070b18"><House on={false} f={f} /><Sea f={f} fill="#0d2b42" /><text x="540" y="500" textAnchor="middle" fontSize="200" fontWeight="800" fill="#ffd23f">?</text></Bg>,
    storm: <Bg c="#1b2436"><House on={false} f={f} /><Sea f={f * 2} y={1250} a={90} />{Array.from({ length: 50 }, (_, k) => <path key={k} d={`M${(k * 157) % 1080} ${(k * 271 + f * 40) % 1920} l-20 55`} stroke="#9fc3ff" strokeWidth="4" />)}{f % 50 < 4 && <path d="M820 200 L740 520 H830 L760 800" stroke="#fff" strokeWidth="18" fill="none" />}</Bg>,
    moore: <Inside><Stick x={540 - walkIn * 500} y={800} walk={walkIn > 0} talk={talk} hat tie mood="scared" /></Inside>,
    empty: <Inside><path d="M150 1250 H930 M220 1250 V1450 M860 1250 V1450" {...K} strokeWidth={30} />{[300, 540, 780].map((x) => <text key={x} x={x} y={1100 + Math.sin(f / 10 + x) * 20} textAnchor="middle" fontSize="200" fontWeight="800" fill="#b3261e">?</text>)}</Inside>,
    coats: <Inside><path d="M150 750 H930" {...K} strokeWidth={24} />{coat(540, "#e9b949")}{[280, 800].map((x) => <g key={x} opacity="0.25">{coat(x, "none")}</g>)}</Inside>,
    damage: <Bg c="#6c7a89">{[[150, 1250, 25], [380, 1180, -40], [620, 1290, 60], [860, 1200, -15]].map(([x, y, r]) => <rect key={x} x={x} y={y} width="190" height="45" fill="#8a5a33" transform={`rotate(${r} ${x} ${y})`} {...K} />)}<Sea f={f} y={1380} a={60} /><Stick x={540} y={700} s={0.8} talk={talk} hat mood="sad" pose="shrug" /></Bg>,
    wave: <Bg c="#1b2436"><path d={`M${-900 + Math.min(t * 18, 900)} 1920 V700 Q${Math.min(t * 18, 900)} 350 ${200 + Math.min(t * 18, 900)} 800 Q${Math.min(t * 18, 900)} 700 ${Math.min(t * 18, 900)} 1100 V1920Z`} fill="#1f5f8b" {...K} /><Stick x={760} y={900} s={0.7} mood="scared" pose="up" talk={talk} /><rect y="1390" width="1080" height="530" fill="#3d3a36" /></Bg>,
  };
  return (
    <ReelFrame brand={brand} audio="reels/cooper/vo.wav" debugSafeZones={debugSafeZones} probe={probe}>
      <svg width="1080" height="1920" viewBox="0 0 1080 1920" style={{ position: "absolute", left: 0, top: 0, fontFamily: "sans-serif" }}>
        <g transform={`translate(540 960) scale(${zoom}) translate(-540 -960)`}>{scenes[id]}</g>
        <rect x="90" y="200" width="900" height="110" rx="20" fill="#fff" /><text x="540" y="272" textAnchor="middle" fontSize="50" fontWeight="800">The Vanishing Lighthouse Keepers</text>
        <text x="540" y="1600" textAnchor="middle" fontSize="96" fontWeight="800" fill="#fff" stroke="#000" strokeWidth="18" paintOrder="stroke">{now?.word}</text>
      </svg>
    </ReelFrame>
  );
};
