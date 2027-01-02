import React from "react";
import {
  AbsoluteFill,
  interpolate,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { RashiSegmentComp } from "./BhagyaChakraCompositions";

export type V11SceneType = "career" | "money" | "transit" | "remedy";
export type V11Mood = "positive" | "caution";

export interface V11RealLongProps {
  // Real Daily Long props (passed straight to RashiSegmentComp)
  bgVideoFile: string; // e.g. "v11_assets/celestial_golden.mp4"
  chakraFile: string; // e.g. "v11_assets/chakra.png"
  deityFile: string; // e.g. "v11_assets/thursday_swami.png"
  zodiacFile: string; // e.g. "v11_assets/01_mesh.png"
  swamiFile: string; // e.g. "v11_assets/swami_01.png"
  rashiIndex: number;
  rashiLabel: string;
  heading: string;
  highlights: string[];
  topics: string[];
  scores: { health: number; wealth: number; love: number };
  luckyColorName: string;
  luckyColorHex: string;
  luckyNumber: string;
  isIntro: boolean;
  showCta: boolean;
  dateBadge: string;
  tickerText: string;
  durationSec: number;
  // V11 dynamic overlay layer
  sceneType: V11SceneType;
  mood: V11Mood;
  v11Hook: string; // concise 2-4 word kinetic callout
  targetPct?: number;
  chartData?: { label: string; value: number }[];
  highlightRashiIdx?: number;
  mantraText?: string;
}

const RASHI_12 = [
  "मेष", "वृषभ", "मिथुन", "कर्क", "सिंह", "कन्या",
  "तूळ", "वृश्चिक", "धनु", "मकर", "कुंभ", "मीन",
];

const MOOD_STYLE = {
  positive: {
    border: "rgba(251, 191, 36, 0.75)",
    glow: "rgba(251, 191, 36, 0.22)",
    accent: "#FBBF24",
    accent2: "#FB923C",
    panelBg: "rgba(20, 10, 4, 0.78)",
    badge: "शुभ संकेत",
  },
  caution: {
    border: "rgba(248, 113, 113, 0.75)",
    glow: "rgba(220, 38, 38, 0.20)",
    accent: "#F87171",
    accent2: "#60A5FA",
    panelBg: "rgba(10, 16, 36, 0.80)",
    badge: "सावधगिरी",
  },
};

export const V11DynamicSceneComp: React.FC<V11RealLongProps> = (props) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const ms = MOOD_STYLE[props.mood] || MOOD_STYLE.positive;

  const panelSpring = spring({
    frame: Math.max(0, frame - 10),
    fps,
    config: { damping: 14, stiffness: 105 },
  });
  const hookSpring = spring({
    frame: Math.max(0, frame - 22),
    fps,
    config: { damping: 12, stiffness: 120 },
  });

  const safeStatic = (p: string) => (p ? staticFile(p) : "");

  const renderWidget = () => {
    if (props.sceneType === "career") {
      const bars = props.chartData || [
        { label: "मेहनत", value: 80 },
        { label: "नोकरी", value: 88 },
        { label: "व्यवसाय", value: 93 },
      ];
      return (
        <div style={{ display: "flex", alignItems: "flex-end", justifyContent: "space-around", height: 150, gap: 14, paddingTop: 12 }}>
          {bars.map((b, i) => {
            const p = spring({ frame: Math.max(0, frame - 18 - i * 8), fps, config: { damping: 12, stiffness: 90 } });
            return (
              <div key={b.label} style={{ display: "flex", flexDirection: "column", alignItems: "center", width: 80 }}>
                <div style={{ color: ms.accent, fontSize: 22, fontWeight: 800 }}>{Math.round(p * b.value)}%</div>
                <div
                  style={{
                    width: 48,
                    height: Math.max(8, Math.round(p * b.value * 0.92)),
                    borderRadius: "10px 10px 4px 4px",
                    background: `linear-gradient(180deg, ${ms.accent} 0%, ${ms.accent2} 100%)`,
                  }}
                />
                <div style={{ color: "#FFF", fontSize: 19, fontWeight: 700, marginTop: 6 }}>{b.label}</div>
              </div>
            );
          })}
        </div>
      );
    }

    if (props.sceneType === "money") {
      const p = spring({ frame: Math.max(0, frame - 14), fps, config: { damping: 18, stiffness: 65 } });
      const pct = Math.round(interpolate(p, [0, 1], [0, props.targetPct || 86]));
      const r = 56;
      const c = 2 * Math.PI * r;
      return (
        <div style={{ display: "flex", alignItems: "center", justifyContent: "center", gap: 20, height: 150 }}>
          <div style={{ position: "relative", width: 136, height: 136 }}>
            <svg width={136} height={136} viewBox="0 0 136 136">
              <circle cx={68} cy={68} r={r} fill="none" stroke="rgba(255,255,255,0.18)" strokeWidth={13} />
              <circle
                cx={68}
                cy={68}
                r={r}
                fill="none"
                stroke={ms.accent}
                strokeWidth={13}
                strokeLinecap="round"
                strokeDasharray={c}
                strokeDashoffset={c * (1 - pct / 100)}
                transform="rotate(-90 68 68)"
              />
            </svg>
            <div style={{ position: "absolute", inset: 0, display: "flex", alignItems: "center", justifyContent: "center", fontSize: 34, fontWeight: 900, color: ms.accent }}>
              {pct}%
            </div>
          </div>
          <div style={{ color: "#FFF", fontSize: 22, fontWeight: 700, lineHeight: 1.35 }}>
            धनलाभ वेग
            <div style={{ color: ms.accent, fontSize: 26, fontWeight: 900 }}>▲ मजबूत योग</div>
          </div>
        </div>
      );
    }

    if (props.sceneType === "transit") {
      const rot = interpolate(frame, [0, 1000], [0, 42]);
      const hi = props.highlightRashiIdx ?? Math.max(0, props.rashiIndex - 1);
      return (
        <div style={{ display: "flex", alignItems: "center", justifyContent: "center", gap: 16, height: 154 }}>
          <svg width={148} height={148} viewBox="-80 -80 160 160">
            <g transform={`rotate(${rot})`}>
              <circle cx={0} cy={0} r={72} fill="rgba(0,0,0,0.4)" stroke={ms.border} strokeWidth={2.5} />
              <circle cx={0} cy={0} r={44} fill="none" stroke="rgba(255,255,255,0.22)" strokeWidth={1.5} />
              {RASHI_12.map((nm, i) => {
                const a = (i * 30 - 90) * (Math.PI / 180);
                const ma = (i * 30 + 15 - 90) * (Math.PI / 180);
                const tx = Math.cos(ma) * 58;
                const ty = Math.sin(ma) * 58;
                return (
                  <g key={nm}>
                    <line x1={Math.cos(a) * 44} y1={Math.sin(a) * 44} x2={Math.cos(a) * 72} y2={Math.sin(a) * 72} stroke="rgba(255,255,255,0.2)" strokeWidth={1} />
                    {i === hi && <circle cx={tx} cy={ty} r={10} fill={ms.accent} opacity={0.45} />}
                    <circle cx={tx} cy={ty} r={i === hi ? 5 : 2} fill={i === hi ? ms.accent : "rgba(255,255,255,0.5)"} />
                  </g>
                );
              })}
            </g>
            <text x={0} y={6} textAnchor="middle" fill="#FFF" fontSize={16} fontWeight={800}>गोचर</text>
          </svg>
          <div style={{ color: "#FFF", fontSize: 21, fontWeight: 700, lineHeight: 1.35 }}>
            मुख्य राशी प्रभाव
            <div style={{ color: ms.accent, fontSize: 28, fontWeight: 900 }}>{RASHI_12[hi]}</div>
          </div>
        </div>
      );
    }

    // remedy scene: compact glowing Diya + highlighted mantra line
    const flick = 1 + 0.08 * Math.sin(frame / 4);
    const words = (props.mantraText || "श्री स्वामी समर्थ").split(" ");
    const activeIdx = Math.min(words.length - 1, Math.floor(frame / 18));
    return (
      <div style={{ display: "flex", alignItems: "center", gap: 14, height: 144, padding: "0 8px" }}>
        <svg width={82} height={96} viewBox="0 0 120 140" style={{ flexShrink: 0 }}>
          <circle cx={60} cy={46} r={32 * flick} fill="rgba(251,191,36,0.32)" />
          <path d={`M60 ${16 + (flick - 1) * -22} C78 44, 76 66, 60 72 C44 66, 42 44, 60 ${16 + (flick - 1) * -22} Z`} fill="#FBBF24" />
          <path d="M22 86 Q60 100 98 86 Q90 120 60 124 Q30 120 22 86 Z" fill="#B45309" stroke="#FBBF24" strokeWidth={3} />
        </svg>
        <div style={{ display: "flex", flexWrap: "wrap", gap: 6, fontSize: 22, lineHeight: 1.35 }}>
          {words.map((w, i) => (
            <span
              key={`${w}-${i}`}
              style={{
                color: i === activeIdx ? ms.accent : i < activeIdx ? "#FFF" : "rgba(255,255,255,0.45)",
                fontWeight: i <= activeIdx ? 800 : 500,
              }}
            >
              {w}
            </span>
          ))}
        </div>
      </div>
    );
  };

  return (
    <AbsoluteFill style={{ fontFamily: "'Noto Sans Devanagari', sans-serif" }}>
      {/* BASE LAYER: 100% REAL Daily Long RashiSegmentComp with ALL real assets */}
      <RashiSegmentComp
        bgVideoUrl={safeStatic(props.bgVideoFile)}
        chakraUrl={safeStatic(props.chakraFile)}
        deityUrl={safeStatic(props.deityFile)}
        zodiacUrl={safeStatic(props.zodiacFile)}
        swamiUrl={safeStatic(props.swamiFile)}
        relatedPhotoUrl=""
        rashiIndex={props.rashiIndex}
        rashiLabel={props.rashiLabel}
        heading={props.heading}
        highlights={props.highlights}
        topics={props.topics}
        scores={props.scores}
        luckyColorName={props.luckyColorName}
        luckyColorHex={props.luckyColorHex}
        luckyNumber={props.luckyNumber}
        isIntro={props.isIntro}
        showCta={props.showCta}
        hideTopBar={false}
        isDedicatedSingleRashi={false}
        dateBadge={props.dateBadge}
        tickerText={props.tickerText}
        durationSec={props.durationSec}
      />

      {/* V11 LAYER 1: Subtle mood-reactive ambient vignette (non-blocking) */}
      <AbsoluteFill
        style={{
          pointerEvents: "none",
          boxShadow: `inset 0 0 110px ${ms.glow}`,
        }}
      />

      {/* V11 LAYER 2: Compact top-right kinetic hook pill (appears on non-intro scenes) */}
      {!props.isIntro && (
        <div
          style={{
            position: "absolute",
            right: 44,
            bottom: 118,
            width: 390,
            padding: "16px 20px",
            borderRadius: 24,
            background: ms.panelBg,
            border: `2.5px solid ${ms.border}`,
            boxShadow: `0 16px 40px rgba(0,0,0,0.45), 0 0 28px ${ms.glow}`,
            transform: `translateY(${interpolate(panelSpring, [0, 1], [36, 0])}px) scale(${interpolate(panelSpring, [0, 1], [0.92, 1])})`,
            opacity: panelSpring,
            backdropFilter: "blur(6px)",
          }}
        >
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 6 }}>
            <span style={{ color: ms.accent, fontSize: 18, fontWeight: 900 }}>
              V11 • {ms.badge}
            </span>
            <span
              style={{
                color: "#FFF",
                fontSize: 18,
                fontWeight: 800,
                opacity: hookSpring,
              }}
            >
              {props.v11Hook}
            </span>
          </div>
          {renderWidget()}
        </div>
      )}
    </AbsoluteFill>
  );
};
