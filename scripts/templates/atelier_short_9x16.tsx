// TEMPLATE (mechanics base) for narrated 9:16 atelier shorts — keep Stars/Label/Captions/MusicBed/Scene/calculateMetadata,
// REPLACE the six scene components (S1..S6) and palette with a fresh design per story. Copy to projects/<id>/Composition.tsx.
import React from "react";
import {
  AbsoluteFill, CalculateMetadataFunction, Easing, Img, Sequence, interpolate, random,
  staticFile, useCurrentFrame, useVideoConfig,
} from "remotion";
import { Audio } from "@remotion/media";

// ATELIER — "Mars Mailed Us a Letter". See art-direction.md. No stock-registry imports.
const SPACE = "#07060A", RUST = "#C1440E", DUST = "#E8B07A", ROSE = "#D98C7A", WATER = "#4FA3FF", TEXT = "#F3EEE8";
const HEAD = "'Inter Display', 'Inter', sans-serif";
const MONO = "'JetBrains Mono', 'DejaVu Sans Mono', monospace";
const W = 1080, H = 1920;
const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;
const ease = Easing.inOut(Easing.cubic);

type Cap = { word: string; startMs: number; endMs: number; pageBreakAfter?: boolean };
type Span = { id: string; start: number; end: number };
export interface SceneProps {
  fps: number; durationSeconds: number; slice: string;
  narration: { src: string; start: number }[]; music: { src: string; volume: number };
  scenes: Span[]; captions: Cap[];
}
const useT = () => useCurrentFrame() / useVideoConfig().fps;

const Stars: React.FC<{ t: number; dim?: number; streak?: number }> = ({ t, dim = 1, streak = 0 }) => {
  const s = React.useMemo(() => Array.from({ length: 200 }, (_, i) => ({
    x: random(`x${i}`) * W, y: random(`y${i}`) * H, r: 0.5 + random(`r${i}`) ** 3 * 2, o: 0.15 + random(`o${i}`) * 0.6,
  })), []);
  return (
    <svg width={W} height={H} style={{ position: "absolute", inset: 0 }}>
      {s.map((d, i) => streak > 0
        ? <line key={i} x1={d.x} y1={d.y} x2={d.x + 40 * streak} y2={d.y - 120 * streak} stroke={TEXT} strokeOpacity={d.o * dim} strokeWidth={d.r} />
        : <circle key={i} cx={d.x} cy={(d.y + t * 3) % H} r={d.r} fill={TEXT} opacity={d.o * dim} />)}
    </svg>
  );
};
const Label: React.FC<{ children: React.ReactNode; size?: number; color?: string; style?: React.CSSProperties }> =
  ({ children, size = 34, color = TEXT, style }) => <div style={{ fontFamily: MONO, fontSize: size, color, letterSpacing: "0.04em", ...style }}>{children}</div>;

// Irregular rose rock (drawn, never photographed).
const ROCK = Array.from({ length: 14 }, (_, i) => {
  const a = (i / 14) * Math.PI * 2; const r = 1 + (random(`rk${i}`) - 0.5) * 0.35;
  return [Math.cos(a) * r * 1.15, Math.sin(a) * r * 0.85];
});
const Rock: React.FC<{ cx: number; cy: number; s: number; rot?: number; glint?: number }> = ({ cx, cy, s, rot = 0, glint = 0 }) => (
  <g transform={`translate(${cx},${cy}) rotate(${rot}) scale(${s})`}>
    <defs>
      <radialGradient id="rockG" cx="35%" cy="30%"><stop offset="0%" stopColor="#F2C2B0" /><stop offset="55%" stopColor={ROSE} /><stop offset="100%" stopColor="#7A3E33" /></radialGradient>
    </defs>
    <path d={ROCK.map(([x, y], i) => `${i ? "L" : "M"}${x.toFixed(3)},${y.toFixed(3)}`).join("") + "Z"} fill="url(#rockG)" />
    {Array.from({ length: 26 }, (_, i) => <circle key={i} cx={(random(`sx${i}`) - 0.5) * 1.6} cy={(random(`sy${i}`) - 0.5) * 1.1} r={0.02 + random(`sr${i}`) * 0.03} fill="#5A2A22" opacity={0.6} />)}
    {glint > 0 && <circle cx={-0.35} cy={-0.35} r={0.12} fill="#FFF3E6" opacity={glint} />}
  </g>
);
const Mars: React.FC<{ cx: number; cy: number; r: number; blue?: number }> = ({ cx, cy, r, blue = 0 }) => (
  <g>
    <defs>
      <radialGradient id="marsG" cx="38%" cy="35%"><stop offset="0%" stopColor="#F08A4B" /><stop offset="60%" stopColor={RUST} /><stop offset="100%" stopColor="#3A1206" /></radialGradient>
    </defs>
    <circle cx={cx} cy={cy} r={r} fill="url(#marsG)" />
    <ellipse cx={cx - r * 0.2} cy={cy + r * 0.25} rx={r * 0.45} ry={r * 0.18} fill={WATER} opacity={0.55 * blue} />
    <ellipse cx={cx + r * 0.25} cy={cy - r * 0.3} rx={r * 0.25} ry={r * 0.1} fill={WATER} opacity={0.45 * blue} />
  </g>
);
const Dunes: React.FC<{ y: number }> = ({ y }) => (
  <svg width={W} height={H} style={{ position: "absolute", inset: 0 }}>
    <path d={`M0,${y} Q270,${y - 70} 540,${y - 10} T1080,${y - 40} L1080,${H} L0,${H} Z`} fill="#B9814F" />
    <path d={`M0,${y + 120} Q360,${y + 40} 720,${y + 110} T1080,${y + 90} L1080,${H} L0,${H} Z`} fill={DUST} />
  </svg>
);

// Scene 1: hook — Mars above the Sahara, a rock glints in the sand.
const S1: React.FC<{ start: number; dur: number }> = ({ start, dur }) => {
  const t = useT(); const glint = Math.max(0, Math.sin(t * 3)) * interpolate(t, [0.8, 1.4], [0, 1], clamp);
  return (
    <AbsoluteFill style={{ background: SPACE, opacity: interpolate(t, [0, 0.6], [0, 1], clamp) }}>
      <Stars t={start + t} />
      <svg width={W} height={H} style={{ position: "absolute", inset: 0 }}><Mars cx={540} cy={560} r={interpolate(t, [0, dur], [230, 250])} /></svg>
      <Dunes y={1300} />
      <svg width={W} height={H} style={{ position: "absolute", inset: 0 }}><Rock cx={600} cy={1420} s={42} glint={glint} /></svg>
    </AbsoluteFill>
  );
};
// Scene 2: impact, drift, fall.
const S2: React.FC<{ start: number; dur: number }> = ({ start, dur }) => {
  const t = useT(); const flash = interpolate(t, [0.4, 0.55, 1.2], [0, 1, 0], clamp);
  const fly = interpolate(t, [0.6, dur * 0.65], [0, 1], { ...clamp, easing: Easing.out(Easing.quad) });
  const fall = interpolate(t, [dur * 0.7, dur - 0.3], [0, 1], { ...clamp, easing: Easing.in(Easing.quad) });
  const rx = fall > 0 ? 300 + 400 * fall : 640 - 340 * fly, ry = fall > 0 ? 700 + 700 * fall : 600 + 100 * fly;
  return (
    <AbsoluteFill style={{ background: SPACE }}>
      <Stars t={start + t} streak={fall * 1.2} dim={0.8} />
      <svg width={W} height={H} style={{ position: "absolute", inset: 0 }}>
        {fall === 0 && <Mars cx={760} cy={480} r={300 * (1 - 0.5 * fly)} />}
        <circle cx={680} cy={560} r={200 * flash} fill="#FFF1D6" opacity={flash} />
        {fall > 0 && <line x1={rx} y1={ry} x2={rx - 260} y2={ry - 520} stroke={DUST} strokeWidth={14} strokeLinecap="round" opacity={0.5} />}
        <Rock cx={rx} cy={ry} s={fall > 0 ? 26 : 34} rot={t * 90} />
      </svg>
      {fall > 0.6 && <Dunes y={1500} />}
      <Label size={30} style={{ position: "absolute", top: 220, left: 80, opacity: interpolate(t, [dur * 0.3, dur * 0.4, dur * 0.65], [0, 0.8, 0], clamp) }}>
        DRIFTING · LIKELY MILLIONS OF YEARS
      </Label>
    </AbsoluteFill>
  );
};
// Scene 3: the find.
const S3: React.FC<{ start: number; dur: number }> = ({ start, dur }) => {
  const t = useT(); const lab = interpolate(t, [0.6, 1.2], [0, 1], clamp);
  return (
    <AbsoluteFill style={{ background: "#120D0A" }}>
      <Dunes y={1050} />
      <svg width={W} height={H} style={{ position: "absolute", inset: 0 }}><Rock cx={540} cy={1180} s={interpolate(t, [0, dur], [190, 210])} rot={-8} /></svg>
      <div style={{ position: "absolute", top: 380, width: "100%", textAlign: "center", opacity: lab }}>
        <div style={{ fontFamily: HEAD, fontWeight: 900, fontSize: 104, color: TEXT, letterSpacing: "-0.02em" }}>TEGHAZA 001</div>
        <Label size={36} color={DUST} style={{ marginTop: 18 }}>FOUND · MALI · 2022 · ~800 g</Label>
      </div>
    </AbsoluteFill>
  );
};
// Scene 4: the zircon clock over the NASA slice image.
const SliceImg: React.FC<{ src: string; t: number; dur: number }> = ({ src, t, dur }) => (
  <Img src={staticFile(src)} style={{ position: "absolute", top: 520, left: 60, width: 960, height: 760, objectFit: "contain",
    transform: `scale(${interpolate(t, [0, dur], [1, 1.06])})` }} />
);
const S4: React.FC<{ start: number; dur: number; src: string }> = ({ dur, src }) => {
  const t = useT(); const v = interpolate(t, [0.5, dur * 0.7], [0, 4.1], { ...clamp, easing: Easing.out(Easing.cubic) });
  return (
    <AbsoluteFill style={{ background: SPACE }}>
      <SliceImg src={src} t={t} dur={dur} />
      <svg width={W} height={H} style={{ position: "absolute", inset: 0 }}>
        {Array.from({ length: 9 }, (_, i) => <circle key={i} cx={220 + random(`zx${i}`) * 640} cy={640 + random(`zy${i}`) * 520} r={7}
          fill="#FFD27A" opacity={0.4 + 0.6 * Math.max(0, Math.sin(t * 4 + i))} />)}
      </svg>
      <div style={{ position: "absolute", top: 200, width: "100%", textAlign: "center" }}>
        <div style={{ fontFamily: MONO, fontWeight: 700, fontSize: 120, color: TEXT }}>{v.toFixed(1)}</div>
        <Label size={36} color={DUST}>BILLION YEARS OLD</Label>
      </div>
      <Label size={28} style={{ position: "absolute", top: 1310, width: "100%", textAlign: "center", opacity: interpolate(t, [dur * 0.7, dur * 0.8], [0, 0.8], clamp) }}>ONE OF THE 3 OLDEST MARTIAN METEORITES</Label>
      <Label size={22} style={{ position: "absolute", bottom: 60, right: 40, opacity: 0.5 }}>IMAGE: NASA/JPL-CALTECH</Label>
    </AbsoluteFill>
  );
};
// Scene 5: signature device — water threads through the slice.
const THREADS = Array.from({ length: 6 }, (_, k) => {
  let x = 160 + k * 140, y = 560, d = `M${x},${y}`;
  for (let i = 0; i < 10; i++) { x += (random(`tx${k}${i}`) - 0.5) * 90; y += 70; d += ` L${x.toFixed(0)},${y}`; }
  return d;
});
const S5: React.FC<{ start: number; dur: number; src: string }> = ({ dur, src }) => {
  const t = useT(); const k = interpolate(t, [0.3, dur * 0.8], [0, 1], { ...clamp, easing: ease });
  return (
    <AbsoluteFill style={{ background: SPACE }}>
      <SliceImg src={src} t={t} dur={dur} />
      <svg width={W} height={H} style={{ position: "absolute", inset: 0 }}>
        {THREADS.map((d, i) => <path key={i} d={d} fill="none" stroke={WATER} strokeWidth={6} strokeLinecap="round" pathLength={1}
          strokeDasharray="1 1" strokeDashoffset={1 - Math.min(1, k * 1.2 - i * 0.04)} opacity={0.85} />)}
        <Mars cx={860} cy={300} r={110} blue={k} />
      </svg>
      <Label size={30} color={WATER} style={{ position: "absolute", top: 230, left: 80 }}>WATER · ~4.1 BILLION YEARS AGO</Label>
    </AbsoluteFill>
  );
};
// Scene 6: landing.
const S6: React.FC<{ start: number; dur: number }> = ({ start, dur }) => {
  const t = useT(); const tube = interpolate(t, [0.2, 0.8, dur * 0.4, dur * 0.5], [0, 1, 1, 0], clamp);
  const strike = interpolate(t, [1.4, 2.0], [0, 1], clamp); const title = interpolate(t, [dur * 0.5, dur * 0.6], [0, 1], clamp);
  return (
    <AbsoluteFill style={{ background: SPACE, opacity: interpolate(t, [dur - 1.2, dur], [1, 0], clamp) }}>
      <Stars t={start + t} dim={0.6} />
      <div style={{ position: "absolute", top: 420, width: "100%", display: "flex", flexDirection: "column", alignItems: "center", opacity: tube }}>
        <div style={{ width: 90, height: 360, borderRadius: 45, border: `6px solid ${TEXT}`, opacity: 0.7 }} />
        <div style={{ position: "relative", marginTop: 30 }}>
          <Label size={32}>MARS SAMPLE RETURN</Label>
          <div style={{ position: "absolute", top: "50%", left: 0, height: 6, width: `${strike * 100}%`, background: RUST }} />
        </div>
      </div>
      <svg width={W} height={H} style={{ position: "absolute", inset: 0 }}><Rock cx={540} cy={1250} s={110} rot={t * 6} glint={0.6} /></svg>
      <div style={{ position: "absolute", top: 420, width: "100%", textAlign: "center", opacity: title }}>
        <div style={{ fontFamily: HEAD, fontWeight: 900, fontSize: 92, color: TEXT, lineHeight: 1.02, letterSpacing: "-0.02em" }}>
          THE MARS THAT<br /><span style={{ color: ROSE }}>FALLS TO US</span>
        </div>
      </div>
    </AbsoluteFill>
  );
};

const Captions: React.FC<{ caps: Cap[] }> = ({ caps }) => {
  const ms = useT() * 1000;
  const pages = React.useMemo(() => {
    const out: Cap[][] = []; let cur: Cap[] = [];
    caps.forEach((c) => { cur.push(c); if (c.pageBreakAfter || cur.length >= 4) { out.push(cur); cur = []; } });
    if (cur.length) out.push(cur); return out;
  }, [caps]);
  const page = pages.find((p, i) => ms >= p[0].startMs - 80 && ms < (pages[i + 1]?.[0].startMs ?? p[p.length - 1].endMs + 500) - 80 && ms < p[p.length - 1].endMs + 700);
  if (!page) return null;
  return (
    <div style={{ position: "absolute", bottom: 360, width: "100%", display: "flex", justifyContent: "center" }}>
      <div style={{ background: "rgba(7,6,10,0.62)", padding: "14px 28px", borderRadius: 18, fontFamily: "'Inter', sans-serif", fontWeight: 700, fontSize: 56, color: TEXT, textAlign: "center", maxWidth: 940 }}>
        {page.map((w, i) => {
          const on = ms >= w.startMs && ms < (page[i + 1]?.startMs ?? w.endMs + 300);
          return <span key={i} style={{ color: on ? DUST : TEXT, opacity: ms >= w.startMs - 40 ? 1 : 0.55 }}>{w.word}{i < page.length - 1 ? " " : ""}</span>;
        })}
      </div>
    </div>
  );
};
const MusicBed: React.FC<{ src: string; volume: number; total: number }> = ({ src, volume, total }) => {
  const { fps } = useVideoConfig();
  return <Audio src={staticFile(src)} volume={(f) => volume * Math.min(interpolate(f, [0, 2 * fps], [0, 1], clamp), interpolate(f, [(total - 3) * fps, total * fps], [1, 0], clamp))} />;
};

export const Scene: React.FC<SceneProps> = (p) => {
  const { fps } = useVideoConfig(); const fr = (s: number) => Math.round(s * fps);
  const render = (s: Span) => {
    const a = { start: s.start, dur: s.end - s.start };
    switch (s.id) {
      case "scene-1": return <S1 {...a} />; case "scene-2": return <S2 {...a} />; case "scene-3": return <S3 {...a} />;
      case "scene-4": return <S4 {...a} src={p.slice} />; case "scene-5": return <S5 {...a} src={p.slice} />; case "scene-6": return <S6 {...a} />;
      default: return null;
    }
  };
  return (
    <AbsoluteFill style={{ background: SPACE }}>
      {p.scenes.map((s) => <Sequence key={s.id} from={fr(s.start)} durationInFrames={Math.max(1, fr(s.end) - fr(s.start))} premountFor={fps}>{render(s)}</Sequence>)}
      {p.narration.map((n, i) => <Sequence key={i} from={fr(n.start)} layout="none"><Audio src={staticFile(n.src)} volume={0.85} /></Sequence>)}
      <MusicBed src={p.music.src} volume={p.music.volume} total={p.durationSeconds} />
      <Captions caps={p.captions} />
    </AbsoluteFill>
  );
};
export const calculateMetadata: CalculateMetadataFunction<SceneProps> = async ({ props }) => ({
  durationInFrames: Math.ceil((props.durationSeconds || 30) * (props.fps || 30)), fps: props.fps || 30, width: W, height: H,
});
