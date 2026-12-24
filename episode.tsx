import React from "react";
import { useCurrentFrame } from "remotion";
import { loadFont } from "@remotion/google-fonts/Montserrat";
import { brand } from "../../brand";
import { ReelFrame, type ReelProps } from "../../components";
import words from "../../../public/reels/cooper/captions.words.json";

const { fontFamily } = loadFont();
const PART = 1;
// [spoken line, shot]
const LINES: [string, string][] = [
  ["At 3:07 in the morning, Eli's phone rang.", "bed"],
  ["The number on the screen was his own.", "call"],
  ["He should not have answered. He did.", "bed"],
  ["A voice whispered, do not open your front door.", "voice"],
  ["It was his voice. Older. Tired. Terrified.", "voice"],
  ["Then someone knocked. Three slow knocks.", "knock"],
  ["Eli looked through the peephole. The hallway was empty.", "peep"],
  ["But under the door, a wet photograph slid inside.", "slide"],
  ["It showed him, asleep in his bed, taken tonight.", "photo"],
  ["The phone spoke again. It is already inside. Run.", "chat"],
  ["He ran down the stairs and into the empty street.", "run"],
  ["Every window in the city was dark, except one.", "street"],
  ["His own window. And someone was standing in it.", "window"],
  ["It raised its hand, and waved.", "wave"],
  ["His phone buzzed. One new message. Sent tomorrow.", "notif"],
  ["It said, you always run to the woods. That is where we find you.", "chat2"],
  ["Behind him, a branch snapped.", "forest"],
  ["And his phone began to ring. It was 3:07 again.", "again"],
];

const all = words as { word: string; start: number; end: number }[];
const last = all.length ? all[all.length - 1].end : 60;
export const durationInFrames = Math.max(2130, Math.round((last + 5) * 30));
const starts: number[] = [];
LINES.reduce((n, l) => { starts.push(Math.round((all[n]?.start ?? n / 2.2) * 30)); return n + l[0].split(/\s+/).length; }, 0);

const T = ({ x = 540, y, s = 40, c = "#fff", w = 800, a = "middle", children, ...p }: any) => <text x={x} y={y} fontSize={s} fill={c} fontWeight={w} textAnchor={a} {...p}>{children}</text>;
const Limb = ({ d, w = 46 }: any) => <><path d={d} fill="none" stroke="#1b1d26" strokeWidth={w + 12} strokeLinecap="round" strokeLinejoin="round" /><path d={d} fill="none" stroke="#f1f1f4" strokeWidth={w} strokeLinecap="round" strokeLinejoin="round" /></>;

// puffy white character
const Guy = ({ x, y, s = 1, pose = "stand", f }: any) => {
  const run = pose === "run", p = Math.sin(f / 3), k = run ? p * 110 : 25;
  const fear = pose === "fear" ? Math.sin(f * 2) * 4 : 0;
  return (
    <g transform={`translate(${x + fear} ${y + (run ? -Math.abs(p) * 30 : Math.sin(f / 14) * 5)}) scale(${s}) rotate(${run ? 14 : 0})`}>
      {pose === "sit" ? <Limb d="M0 90 L150 70 L260 130" /> : <><Limb d={`M0 80 L${k} 180 L${k - (run ? 60 : 0)} 290`} /><Limb d={`M0 80 L${-k} 180 L${-k - (run ? 90 : 0)} 290`} /></>}
      <Limb d="M0 -60 L0 80" w={88} />
      {pose === "fear" ? <><Limb d="M-20 -40 L-110 0 L-55 -110" w={38} /><Limb d="M20 -40 L110 0 L55 -110" w={38} /></>
        : run ? <><Limb d={`M0 -40 L${70 + p * 40} 20 L${130 + p * 60} -30`} w={38} /><Limb d={`M0 -40 L${-70 - p * 40} 10 L${-110 - p * 60} 70`} w={38} /></>
        : <><Limb d="M10 -40 L90 30 L150 -40" w={38} /><Limb d="M-10 -40 L50 50 L130 -20" w={38} /><rect x="120" y="-105" width="55" height="95" rx="12" fill="#111" stroke="#9fd0ff" strokeWidth="6" transform="rotate(12 147 -57)" /></>}
      <circle cy="-160" r="82" fill="#f7f7fa" stroke="#1b1d26" strokeWidth="9" />
      <ellipse cx="12" cy="-170" rx="11" ry={pose === "fear" ? 20 : 13} fill="#14151c" /><ellipse cx="54" cy="-170" rx="11" ry={pose === "fear" ? 20 : 13} fill="#14151c" />
      {pose === "fear" && <ellipse cx="34" cy="-122" rx="15" ry="20" fill="#14151c" />}
    </g>
  );
};
const Creep = ({ x, y, s = 1 }: any) => (
  <g transform={`translate(${x} ${y}) scale(${s})`} stroke="#050505" strokeWidth="34" strokeLinecap="round" strokeLinejoin="round" fill="none">
    <path d="M40 -120 Q-60 -60 -50 60 L70 110 L20 240 M-50 60 L-130 150 L-90 250 M-10 -70 L90 0 L75 130 M-30 -40 L-140 40 L-150 170" />
    <circle cx="75" cy="-160" r="66" fill="#050505" stroke="none" /><circle cx="62" cy="-170" r="10" fill="#fff" stroke="none" /><circle cx="105" cy="-165" r="10" fill="#fff" stroke="none" />
  </g>
);
const Room = ({ children }: any) => (<><rect width="1080" height="1920" fill="#141a2e" /><rect x="700" y="330" width="330" height="480" fill="#2c3a62" />{Array.from({ length: 11 }, (_, k) => <rect key={k} x="700" y={345 + k * 42} width="330" height="14" fill="#0e1222" />)}<rect x="90" y="360" width="220" height="180" fill="none" stroke="#2c3550" strokeWidth="14" /><path d="M700 330 L120 1500 L720 1500 L1030 810Z" fill="#8fa8ff" opacity="0.08" /><rect y="1500" width="1080" height="420" fill="#090b14" />{children}</>);
const Door = ({ open = 0, legs = false }: any) => (
  <><rect width="1080" height="1920" fill="#15132b" /><path d="M250 1350 H830 L1040 1920 H40Z" fill="#a8744a" opacity="0.35" />
    <rect x="250" y="250" width="580" height="1100" fill="#4a2f22" stroke="#24160f" strokeWidth="18" /><rect x="310" y="320" width="460" height="440" fill="none" stroke="#2f1d14" strokeWidth="12" /><rect x="310" y="830" width="460" height="450" fill="none" stroke="#2f1d14" strokeWidth="12" />
    <circle cx="750" cy="800" r="30" fill="#d9bd74" /><circle cx="540" cy="560" r="14" fill="#0a0604" stroke="#d9bd74" strokeWidth="6" /><rect x="258" y="1350" width="564" height="16" fill="#ffd98a" />
    {legs && <path d="M480 1366 L400 1800 M600 1366 L680 1800" stroke="#030208" strokeWidth="55" opacity="0.85" />}</>
);
const Phone = ({ t, children }: any) => (
  <>
  <rect width="1080" height="1920" fill="#0a1018" /><g transform={`translate(540 960) rotate(${-3 + Math.sin(t / 40)}) scale(${Math.min(1, 0.85 + t / 60)}) translate(-540 -960)`}>
    <rect x="190" y="230" width="700" height="1420" rx="100" fill="#0b1214" stroke="#4b5060" strokeWidth="14" /><rect x="420" y="265" width="240" height="66" rx="33" fill="#000" />{children}
    <path d="M60 1500 L215 1180" stroke="#f1f1f4" strokeWidth="80" strokeLinecap="round" />
  </g>
  </>
);
const Call = ({ t, big, sub }: any) => (
  <Phone t={t}><T y={500} s={44} c="#9aa">incoming call · 3:07 AM</T><T y={620} s={78}>{big}</T><T y={690} s={40} c="#9aa">{sub}</T>
    {Array.from({ length: 17 }, (_, k) => { const h = 30 + Math.abs(Math.sin(t / 4 + k * 1.7)) * 190; return <rect key={k} x={270 + k * 32} y={950 - h / 2} width="18" height={h} rx="9" fill="#7fe3b0" />; })}
    <circle cx="370" cy="1280" r="80" fill="#ff453a" /><circle cx="710" cy="1280" r={80 + Math.sin(t / 4) * 8} fill="#30d158" /></Phone>
);
const Chat = ({ t, msgs }: any) => (
  <Phone t={t}><T y={420} s={46}>Unknown (You)</T>
    {msgs.map((m: string, k: number) => t > k * 24 && <g key={k}><rect x="240" y={560 + k * 150} width={Math.min(580, m.length * 25 + 60)} height="110" rx="50" fill="#2a2c33" /><T x={272} y={630 + k * 150} s={42} a="start" w={600}>{m}</T></g>)}
    {[0, 1, 2].map((k) => <circle key={k} cx={290 + k * 45} cy={590 + Math.min(msgs.length, Math.floor(t / 24) + 1) * 150} r="14" fill="#888" opacity={Math.floor(t / 6) % 3 === k ? 1 : 0.35} />)}</Phone>
);
const Trees = ({ shift }: any) => (<><rect width="1080" height="1920" fill="#08201c" /><circle cx="820" cy="420" r="120" fill="#dfeee4" opacity="0.8" />{Array.from({ length: 10 }, (_, k) => { const x = ((k * 140 - shift) % 1400 + 1400) % 1400 - 150; return <path key={k} d={`M${x} 1500 L${x + 75} ${380 + (k % 4) * 130} L${x + 150} 1500Z`} fill={k % 2 ? "#020a08" : "#0b2a23"} />; })}<rect y="1490" width="1080" height="430" fill="#020806" /></>);
const Street = ({ shift, lit }: any) => (<><rect width="1080" height="1920" fill="#111a38" />{Array.from({ length: 9 }, (_, k) => { const x = ((k * 220 - shift) % 1980 + 1980) % 1980 - 220, h = 520 + (k * 173) % 500; return <g key={k}><rect x={x} y={1450 - h} width="190" height={h} fill="#070b18" />{Array.from({ length: 12 }, (_, j) => <rect key={j} x={x + 25 + (j % 3) * 52} y={1490 - h + Math.floor(j / 3) * 95} width="30" height="44" fill="#141d38" />)}</g>; })}{lit && <rect x="470" y="700" width="140" height="190" fill="#ffd36b" />}<rect y="1450" width="1080" height="470" fill="#05070d" /></>);

const Shot = ({ id, t }: any) => {
  const shake = (a: number) => Math.sin(t * 2.3) * a;
  switch (id) {
    case "bed": return <Room><rect x="80" y="1270" width="860" height="230" rx="40" fill="#26304f" /><rect x="110" y="1190" width="230" height="110" rx="50" fill="#d8dcea" /><Guy x={420} y={1190} s={1.15} pose="sit" f={t} /><circle cx="600" cy="1100" r="260" fill="#9fd0ff" opacity="0.13" /><T x={950} y={1210} s={64} c="#ff453a">3:07</T></Room>;
    case "call": return <Call t={t} big="+1 (555) 0137" sub="MY NUMBER" />;
    case "voice": return <Call t={t} big="“Don’t open”" sub="“your front door.”" />;
    case "knock": return <g transform={`translate(${t % 30 < 6 ? shake(14) : 0} 0)`}><Door />{[0, 1, 2].map((k) => t > k * 22 && <T key={k} x={180 + k * 360} y={520 - (k % 2) * 120} s={74} c="#ff5a4f" transform={`rotate(${k * 10 - 10} ${180 + k * 360} 500)`}>KNOCK</T>)}</g>;
    case "peep": return <><rect width="1080" height="1920" fill="#000" /><clipPath id="hole"><circle cx="540" cy="900" r="440" /></clipPath><g clipPath="url(#hole)"><rect width="1080" height="1920" fill="#4d4526" /><path d="M100 1350 L430 620 H650 L980 1350Z" fill="#6b6136" /><rect x="450" y="640" width="180" height="420" fill="#2c2412" /><T y={720} s={40} c="#cdbd80">4C</T></g><circle cx="540" cy="900" r="440" fill="none" stroke="#111" strokeWidth="50" /></>;
    case "slide": return <><Door legs /><g transform={`translate(540 ${1370 + Math.min(t * 5, 330)}) rotate(-9)`}><rect x="-140" y="-80" width="280" height="190" fill="#eee" /><rect x="-122" y="-64" width="244" height="135" fill="#2b2b22" /></g></>;
    case "photo": return <><rect width="1080" height="1920" fill="#000" /><g transform={`translate(540 900) rotate(-4) scale(${1 + t * 0.002})`}><rect x="-430" y="-520" width="860" height="1080" fill="#e8e6df" /><rect x="-390" y="-480" width="780" height="860" fill="#3b3a2c" /><rect x="-330" y="120" width="660" height="180" rx="50" fill="#1f2030" /><circle cx="-200" cy="90" r="90" fill="#cfcfc4" /><path d="M-240 90 h30 M-185 90 h30" stroke="#222" strokeWidth="10" /><Creep x={180} y={-150} s={0.9} /><T x={0} y={470} s={60} c="#b3261e">TONIGHT</T></g></>;
    case "chat": return <Chat t={t} msgs={["It is already inside.", "Don’t turn around.", "RUN."]} />;
    case "run": return <><Street shift={t * 16} /><Guy x={500} y={1190} pose="run" f={t} />{[0, 1, 2, 3].map((k) => <path key={k} d={`M${60 + (k % 2) * 90} ${1040 + k * 110} h170`} stroke="#fff" strokeWidth="9" opacity="0.3" />)}</>;
    case "street": return <><Street shift={t * 2} lit /><Guy x={240 + t * 2} y={1190} pose="run" f={t / 3} /></>;
    case "window": case "wave": return <g transform={`translate(540 800) scale(${1 + t * 0.004}) translate(-540 -800)`}><Street shift={0} /><rect x="240" y="400" width="600" height="760" fill="#ffd36b" opacity={t % 41 < 3 ? 0.3 : 1} /><Creep x={500} y={880} s={1.7} />{id === "wave" && <path d={`M620 800 L730 720 L${750 + Math.sin(t / 4) * 70} 560`} stroke="#050505" strokeWidth="55" strokeLinecap="round" fill="none" />}<path d="M540 400 V1160 M240 760 H840" stroke="#1a1208" strokeWidth="22" /></g>;
    case "notif": return <Phone t={t}><T y={500} s={40}>Friday, December 25</T><T y={690} s={190}>3:07</T><g transform={`translate(0 ${Math.max(0, 14 - t) * -25})`}><rect x="230" y="800" width="620" height="210" rx="40" fill="#2a3538" /><rect x="260" y="840" width="90" height="90" rx="22" fill="#30d158" /><T x={380} y={870} s={38} a="start">Unknown (You)</T><T x={380} y={930} s={34} a="start" w={600}>Sent: TOMORROW</T></g></Phone>;
    case "chat2": return <Chat t={t} msgs={["You always run", "to the woods.", "That is where", "we find you."]} />;
    case "forest": return <><Trees shift={t * 0.6} /><g opacity={Math.min(1, t / 45)}><Creep x={830} y={1250} s={1.1} /></g><Guy x={320} y={1210} pose="fear" f={t} /></>;
    default: return <g transform={`translate(${shake(5)} 0)`}><Call t={t} big="3:07 AM" sub="AGAIN" /></g>;
  }
};

export const Reel: React.FC<ReelProps> = ({ debugSafeZones, probe }) => {
  const f = useCurrentFrame();
  let i = 0;
  starts.forEach((s, k) => { if (f >= s) i = k; });
  const t = f - starts[i];
  const id = LINES[i][1];
  const n = Math.max(0, all.filter((w) => w.start <= f / 30).length - 1);
  const first = starts.length ? Math.floor(n / 2) * 2 : 0;
  const chunk = all.slice(first, first + 2).map((w) => w.word.toUpperCase());
  const over = f / 30 > last + 0.8;
  const zoom = 1 + Math.min(t * 0.0007, 0.12) + Math.max(0, 6 - t) * 0.02;
  const size = Math.min(90, 1400 / Math.max(1, chunk.join(" ").length));
  return (
    <ReelFrame brand={brand} audio="reels/cooper/vo.wav" debugSafeZones={debugSafeZones} probe={probe}>
      <svg width="1080" height="1920" viewBox="0 0 1080 1920" style={{ position: "absolute", left: 0, top: 0, fontFamily }}>
        <radialGradient id="vig" cx="0.5" cy="0.5" r="0.7"><stop offset="0.5" stopColor="#000" stopOpacity="0" /><stop offset="1" stopColor="#000" stopOpacity="0.8" /></radialGradient>
        <g transform={`translate(540 960) scale(${zoom}) translate(-540 -960)`}><Shot id={id} t={t} /></g>
        <rect width="1080" height="1920" fill="url(#vig)" />
        {Array.from({ length: 90 }, (_, k) => <rect key={k} x={(k * 389 + f * 97) % 1080} y={(k * 577 + f * 61) % 1920} width="4" height="4" fill="#fff" opacity="0.12" />)}
        <rect x="370" y="130" width="340" height="86" rx="43" fill="#0b0d16" stroke={i > 9 ? "#ff453a" : "#333a50"} strokeWidth="4" />
        <T y={188} s={42} c={i > 9 ? "#ff6b61" : "#fff"}>{`☾ 3:${String(7 + Math.floor(i / 2)).padStart(2, "0")} AM · ${Math.max(1, 22 - i)}%`}</T>
        {!over && <T y={1520} s={size} stroke="#000" strokeWidth="16" paintOrder="stroke">{chunk[0]} <tspan fill={n % 4 < 2 ? "#b6ff4d" : "#6fd0ff"}>{chunk[1]}</tspan></T>}
        <rect width="1080" height="1920" fill="#000" opacity={over ? 0.88 : Math.max(0, 1 - t / 5) * 0.8} />
        {over && <><T y={700} s={44} c="#99a" letterSpacing="10">TO BE CONTINUED</T><T y={900} s={180}>NIGHT <tspan fill="#3b9dff">{PART + 1}</tspan></T><rect x="240" y="1010" width="600" height="120" rx="60" fill="#1877ff" /><T y={1088} s={46}>+ FOLLOW FOR NIGHT {PART + 1}</T></>}
      </svg>
    </ReelFrame>
  );
};
