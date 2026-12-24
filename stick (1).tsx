import React from "react";
import { useCurrentFrame } from "remotion";
import { brand } from "../../brand";
import { ReelFrame, type ReelProps } from "../../components";
import { timing } from "../../timing";
import words from "../../../public/reels/cooper/captions.words.json";

const t = timing(words);
export const durationInFrames = t.duration();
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

const Bag = <g><rect x="-20" y="-40" width="170" height="130" rx="14" fill="#8a5a33" {...K} /><text x="65" y="50" textAnchor="middle" fontSize="80" fontWeight="800" fill="#ffe27a">$</text></g>;
const Cash = <g><rect x="-30" y="-50" width="160" height="90" fill="#72c17e" {...K} /><text x="50" y="12" textAnchor="middle" fontSize="50" fontWeight="800">$20</text></g>;
const Glass = <g><circle cx="50" cy="-30" r="80" fill="#bfe3ff88" {...K} strokeWidth={16} /></g>;

const Room = ({ wall, floor, children }: any) => (<><rect width="1080" height="1920" fill={wall} /><rect y="1450" width="1080" height="470" fill={floor} /><path d="M0 1450 H1080" {...K} />{children}</>);
const Cabin = () => (<Room wall="#e8e2d4" floor="#7a5c52">{[90, 420, 750].map((x) => <rect key={x} x={x} y="420" width="240" height="330" rx="110" fill="#8fd0f5" {...K} />)}{[40, 760].map((x) => <rect key={x} x={x} y="980" width="280" height="520" rx="60" fill="#3f6fa8" {...K} />)}</Room>);
const Night = ({ rain }: any) => {
  const f = useCurrentFrame();
  return (<><rect width="1080" height="1920" fill="#14213d" /><circle cx="880" cy="420" r="100" fill="#fdf3c4" />
    <path d="M0 1620 L200 1300 L380 1620 L600 1250 L820 1620 L950 1400 L1080 1620 V1920 H0Z" fill="#0b2b22" />
    {rain && Array.from({ length: 60 }, (_, k) => { const x = (k * 157) % 1080, y = (k * 271 + f * 34) % 1920; return <path key={k} d={`M${x} ${y} l-12 48`} stroke="#9fc3ff" strokeWidth="4" />; })}</>);
};
const Office = () => (<Room wall="#f6e3c8" floor="#a5704a"><rect x="80" y="430" width="360" height="270" fill="#fff" {...K} /><text x="260" y="590" textAnchor="middle" fontSize="110" fontWeight="800" fill="#1d3557">FBI</text>{[[640, 470], [780, 430], [880, 570], [690, 620]].map(([x, y]) => <g key={x}><rect x={x} y={y} width="110" height="130" fill="#fff" {...K} strokeWidth={5} /><text x={x + 55} y={y + 92} textAnchor="middle" fontSize="80">?</text></g>)}</Room>);

export const Reel: React.FC<ReelProps> = ({ debugSafeZones, probe }) => {
  const f = useCurrentFrame();
  const starts = [0, t.atText("It", 5), t.atText("During", 14), t.atText("In", 21, 1), t.atText("A", 28, 5), t.atText("The", 37, 9), t.atText("Then", 45, 1), t.atText("But", 54), t.atText("In", 58, 3), t.atText("So", 65)];
  let i = 0;
  starts.forEach((s, k) => { if (f >= s) i = k; });
  const sec = f / 30;
  const now = words.filter((w) => w.start <= sec).pop();
  const talk = !!now && sec < now.end;
  const local = f - starts[i];
  const enter = Math.max(0, 1 - local / 20);
  const man = { x: 540 - enter * 600, y: 800, talk, tie: true, walk: enter > 0 };
  const zoom = 1 + Math.min(local * 0.0004, 0.1) + Math.max(0, 8 - local) * 0.012;
  const scenes: React.ReactNode[] = [
    f < 90
      ? <><Night /><g transform={`translate(${900 - f * 9} 480)`}><path d="M-260 0 Q-240 -60 160 -50 Q280 -25 270 5 Q250 40 150 40 H-220Z M-20 20 L-150 160 H-80 L90 20Z M-245 -30 L-300 -170 H-240 L-160 -45Z" fill="#fff" {...K} /></g><g transform={`rotate(${Math.sin(f / 6) * 25} 540 ${750 + f * 5})`}><Stick x={540} y={750 + f * 5} s={0.7} tie pose="up" mood="scared" talk={talk} hold={Bag} /></g></>
      : <><Night /><Stick x={540} y={800} talk={talk} tie hat hold={Bag} /></>,
    <><Room wall="#cfe8f3" floor="#8d8f99"><rect x="90" y="430" width="900" height="560" fill="#9ed3f7" {...K} /><text x="540" y="560" textAnchor="middle" fontSize="80" fontWeight="800">AIRPORT 1971</text></Room><Stick {...man} hold={Cash} /></>,
    <><Cabin /><Stick {...man} mood="angry" hold={<g><rect x="-20" y="-40" width="150" height="100" fill="#222" {...K} /><path d="M25 -40 V-70 H85 V-40" {...K} fill="none" /><circle cx="55" cy="10" r="14" fill={f % 30 < 15 ? "#ff3b30" : "#611"} /></g>} /></>,
    <><Room wall="#f4b97f" floor="#6e6e76"><path d="M80 650 Q120 560 700 570 L880 430 H950 L900 590 Q1040 620 1000 690 H180Z" fill="#fff" {...K} /></Room><Stick {...man} hold={Bag} /></>,
    <><Night rain /><g transform={`translate(540 ${500 + Math.min((f - starts[4]) * 2, 260)})`}><path d="M-360 0 Q0 -420 360 0 Q240 -70 120 0 Q0 -70 -120 0 Q-240 -70 -360 0Z" fill="#e8543f" {...K} /><path d="M-360 0 L-60 470 M360 0 L60 470 M-120 0 L-30 470 M120 0 L30 470" stroke="#fff" strokeWidth="6" /></g><Stick x={540} y={500 + Math.min((f - starts[4]) * 2, 260) + 470} s={0.7} tie mood="scared" talk={talk} /></>,
    <><Office /><Stick {...man} hat mood="angry" hold={Glass} /></>,
    <><Room wall="#aee1f9" floor="#d9b777"><rect y="1150" width="1080" height="300" fill="#d9b777" /><path d="M0 850 Q300 780 600 860 T1080 840 V1150 H0Z" fill="#2f86b5" {...K} /></Room><Stick x={520} y={930} s={0.75} mood="scared" talk={talk} hold={Cash} /></>,
    <><Night /><Stick {...man} mood="sad" pose="shrug" /><text x="180" y="760" fontSize="220" fontWeight="800" fill="#ffd23f">?</text><text x="800" y="760" fontSize="220" fontWeight="800" fill="#ffd23f">?</text></>,
    <><Office /><Stick {...man} hat mood="sad" pose="shrug" /><g transform="translate(0 360) rotate(-10 540 820)"><rect x="240" y="760" width="600" height="130" fill="#fff" stroke="#b3261e" strokeWidth="12" /><text x="540" y="855" textAnchor="middle" fontSize="90" fontWeight="800" fill="#b3261e">UNSOLVED</text></g></>,
    <><Cabin /><Stick {...man} pose="wave" /><text x="540" y="470" textAnchor="middle" fontSize="150" fontWeight="800" stroke="#111" strokeWidth="14" paintOrder="stroke" fill="#ffd23f">YES or NO?</text></>,
  ];
  return (
    <ReelFrame brand={brand} audio="reels/cooper/vo.wav" debugSafeZones={debugSafeZones} probe={probe}>
      <svg width="1080" height="1920" viewBox="0 0 1080 1920" style={{ position: "absolute", left: 0, top: 0, fontFamily: "Comic Sans MS, Comic Neue, sans-serif" }}>
        <g transform={`translate(540 960) scale(${zoom}) translate(-540 -960)`}>{scenes[i]}</g>
        <rect x="90" y="220" width="900" height="120" rx="20" fill="#fff" />
        <text x="540" y="298" textAnchor="middle" fontSize="50" fontWeight="700">The man who jumped with $200,000</text>
        <text x="540" y="1590" textAnchor="middle" fontSize="96" fontWeight="800" fill="#fff" stroke="#000" strokeWidth="18" paintOrder="stroke">{now?.word}</text>
      </svg>
    </ReelFrame>
  );
};
