import React from "react";
import {
  AbsoluteFill,
  interpolate,
  spring,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";

export type V11SceneType = "career" | "money" | "transit" | "remedy";
export type V11Mood = "positive" | "caution";

export interface V11SceneProps {
  sceneType: V11SceneType;
  mood: V11Mood;
  rashiLabel: string;
  headline: string; // Short 2-5 word hook only
  keywords: string[]; // 2-4 kinetic short phrases
  targetPct?: number; // For money counter / career focus
  chartData?: { label: string; value: number }[]; // For career bars
  highlightRashiIdx?: number; // 0-11 for SVG transit wheel
  mantraText?: string; // For remedy scene
}

const RASHI_12 = [
  "मेष",
  "वृषभ",
  "मिथुन",
  "कर्क",
  "सिंह",
  "कन्या",
  "तूळ",
  "वृश्चिक",
  "धनु",
  "मकर",
  "कुंभ",
  "मीन",
];

const PALETTE = {
  positive: {
    bgStart: "#1F1206",
    bgEnd: "#3D1D08",
    glow: "rgba(251, 191, 36, 0.34)",
    accent: "#FBBF24",
    accent2: "#FB923C",
    badgeBg: "rgba(251, 191, 36, 0.16)",
    border: "rgba(251, 191, 36, 0.55)",
    textMain: "#FFFBEB",
    textSub: "#FDE68A",
  },
  caution: {
    bgStart: "#0B152B",
    bgEnd: "#2B101E",
    glow: "rgba(239, 68, 68, 0.28)",
    accent: "#F87171",
    accent2: "#60A5FA",
    badgeBg: "rgba(96, 165, 250, 0.16)",
    border: "rgba(248, 113, 113, 0.55)",
    textMain: "#F8FAFC",
    textSub: "#FCA5A5",
  },
};

export const V11DynamicSceneComp: React.FC<V11SceneProps> = ({
  sceneType = "money",
  mood = "positive",
  rashiLabel = "मेष राशी",
  headline = "१४ जानेवारी नंतर मोठी संधी",
  keywords = ["धनलाभ योग", "जुने पैसे परत", "शुभ संकेत"],
  targetPct = 85,
  chartData = [
    { label: "मेहनत", value: 78 },
    { label: "नोकरी", value: 86 },
    { label: "व्यवसाय", value: 92 },
    { label: "उत्पन्न", value: 84 },
  ],
  highlightRashiIdx = 0,
  mantraText = "॥ श्री स्वामी समर्थ ॥ शांत मनाने तुपाचा दिवा लावा आणि ११ वेळा स्मरण करा.",
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const p = PALETTE[mood] || PALETTE.positive;

  const titleSpring = spring({
    frame,
    fps,
    config: { damping: 14, stiffness: 120 },
  });
  const titleY = interpolate(titleSpring, [0, 1], [48, 0]);

  const pulse = 1 + 0.06 * Math.sin(frame / 14);
  const bgShift = interpolate(frame, [0, 900], [0, 18], {
    extrapolateRight: "clamp",
  });

  const renderVisual = () => {
    if (sceneType === "career") {
      return (
        <div
          style={{
            display: "flex",
            alignItems: "flex-end",
            justifyContent: "space-around",
            width: 720,
            height: 460,
            padding: "36px 40px 28px",
            borderRadius: 34,
            background: "rgba(15, 23, 42, 0.45)",
            border: `2px solid ${p.border}`,
            boxShadow: `0 24px 60px ${p.glow}`,
          }}
        >
          {chartData.map((bar, idx) => {
            const bProg = spring({
              frame: Math.max(0, frame - idx * 8 - 8),
              fps,
              config: { damping: 12, stiffness: 90 },
            });
            const h = Math.round(bProg * bar.value * 3.1);
            const pctNow = Math.round(bProg * bar.value);
            return (
              <div
                key={bar.label}
                style={{
                  display: "flex",
                  flexDirection: "column",
                  alignItems: "center",
                  width: 120,
                }}
              >
                <div
                  style={{
                    color: p.accent,
                    fontSize: 38,
                    fontWeight: 800,
                    marginBottom: 12,
                  }}
                >
                  {pctNow}%
                </div>
                <div
                  style={{
                    width: 82,
                    height: Math.max(12, h),
                    borderRadius: "18px 18px 8px 8px",
                    background: `linear-gradient(180deg, ${p.accent} 0%, ${p.accent2} 100%)`,
                    boxShadow: `0 0 28px ${p.glow}`,
                  }}
                />
                <div
                  style={{
                    color: p.textMain,
                    fontSize: 28,
                    fontWeight: 700,
                    marginTop: 16,
                  }}
                >
                  {bar.label}
                </div>
              </div>
            );
          })}
        </div>
      );
    }

    if (sceneType === "money") {
      const cProg = spring({
        frame: Math.max(0, frame - 6),
        fps,
        config: { damping: 18, stiffness: 65 },
      });
      const shownPct = Math.round(interpolate(cProg, [0, 1], [0, targetPct]));
      const radius = 175;
      const circ = 2 * Math.PI * radius;
      const dashOffset = circ * (1 - shownPct / 100);

      return (
        <div
          style={{
            position: "relative",
            width: 500,
            height: 500,
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            transform: `scale(${pulse * 0.96})`,
          }}
        >
          <svg width={460} height={460} viewBox="0 0 460 460">
            <circle
              cx={230}
              cy={230}
              r={radius}
              fill="rgba(0,0,0,0.28)"
              stroke="rgba(255,255,255,0.14)"
              strokeWidth={28}
            />
            <circle
              cx={230}
              cy={230}
              r={radius}
              fill="none"
              stroke={p.accent}
              strokeWidth={28}
              strokeLinecap="round"
              strokeDasharray={circ}
              strokeDashoffset={dashOffset}
              transform="rotate(-90 230 230)"
            />
          </svg>
          <div
            style={{
              position: "absolute",
              textAlign: "center",
            }}
          >
            <div style={{ fontSize: 34, color: p.textSub, fontWeight: 700 }}>
              धनलाभ निर्देशांक
            </div>
            <div
              style={{
                fontSize: 126,
                fontWeight: 900,
                color: p.accent,
                lineHeight: 1.05,
                textShadow: `0 0 36px ${p.glow}`,
              }}
            >
              {shownPct}%
            </div>
            <div style={{ fontSize: 28, color: p.textMain, marginTop: 6 }}>
              {mood === "positive" ? "▲ वाढता कल" : "● संयम आवश्यक"}
            </div>
          </div>
        </div>
      );
    }

    if (sceneType === "transit") {
      const wheelRot = interpolate(frame, [0, 1200], [0, 36]);
      return (
        <div
          style={{
            position: "relative",
            width: 560,
            height: 560,
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
          }}
        >
          <svg width={540} height={540} viewBox="-270 -270 540 540">
            <g transform={`rotate(${wheelRot})`}>
              <circle
                cx={0}
                cy={0}
                r={235}
                fill="rgba(0,0,0,0.32)"
                stroke={p.border}
                strokeWidth={4}
              />
              <circle
                cx={0}
                cy={0}
                r={148}
                fill="rgba(0,0,0,0.38)"
                stroke="rgba(255,255,255,0.2)"
                strokeWidth={2}
              />
              {RASHI_12.map((nm, i) => {
                const startA = (i * 30 - 90) * (Math.PI / 180);
                const midA = (i * 30 + 15 - 90) * (Math.PI / 180);
                const x1 = Math.cos(startA) * 148;
                const y1 = Math.sin(startA) * 148;
                const x2 = Math.cos(startA) * 235;
                const y2 = Math.sin(startA) * 235;
                const tx = Math.cos(midA) * 192;
                const ty = Math.sin(midA) * 192;
                const isHi = i === highlightRashiIdx;
                return (
                  <g key={nm}>
                    <line
                      x1={x1}
                      y1={y1}
                      x2={x2}
                      y2={y2}
                      stroke="rgba(255,255,255,0.22)"
                      strokeWidth={2}
                    />
                    {isHi && (
                      <circle
                        cx={tx}
                        cy={ty}
                        r={34}
                        fill={p.glow}
                        stroke={p.accent}
                        strokeWidth={4}
                      />
                    )}
                    <text
                      x={tx}
                      y={ty + 7}
                      textAnchor="middle"
                      fill={isHi ? p.accent : p.textMain}
                      fontSize={isHi ? 24 : 20}
                      fontWeight={isHi ? 900 : 600}
                    >
                      {nm}
                    </text>
                  </g>
                );
              })}
              {/* Moving planet dot */}
              <circle
                cx={Math.cos(((highlightRashiIdx * 30 + 15 - 90) * Math.PI) / 180) * 116}
                cy={Math.sin(((highlightRashiIdx * 30 + 15 - 90) * Math.PI) / 180) * 116}
                r={14 * pulse}
                fill={p.accent}
              />
            </g>
            <circle cx={0} cy={0} r={74} fill={p.badgeBg} stroke={p.accent} strokeWidth={3} />
            <text
              x={0}
              y={10}
              textAnchor="middle"
              fill={p.textMain}
              fontSize={28}
              fontWeight={800}
            >
              गोचर
            </text>
          </svg>
        </div>
      );
    }

    // remedy scene: animated SVG Diya + word-by-word highlight
    const flicker = 1 + 0.08 * Math.sin(frame / 4) + 0.04 * Math.cos(frame / 3);
    const words = mantraText.split(" ");
    const activeWordIdx = Math.min(words.length - 1, Math.floor(frame / 18));

    return (
      <div
        style={{
          display: "flex",
          flexDirection: "column",
          alignItems: "center",
          width: 680,
          padding: 40,
          borderRadius: 36,
          background: "rgba(0,0,0,0.34)",
          border: `2px solid ${p.border}`,
          boxShadow: `0 0 70px ${p.glow}`,
        }}
      >
        <svg width={240} height={240} viewBox="0 0 240 240">
          <circle
            cx={120}
            cy={92}
            r={62 * flicker}
            fill="rgba(251, 191, 36, 0.28)"
          />
          <path
            d={`M120 ${30 + (flicker - 1) * -40} C148 76, 144 114, 120 122 C96 114, 92 76, 120 ${30 + (flicker - 1) * -40} Z`}
            fill="#FBBF24"
          />
          <path
            d="M120 58 C134 84, 132 106, 120 112 C108 106, 106 84, 120 58 Z"
            fill="#FFFBEB"
          />
          <path
            d="M46 138 Q120 162 194 138 Q182 192 120 198 Q58 192 46 138 Z"
            fill="#B45309"
            stroke="#FBBF24"
            strokeWidth={4}
          />
        </svg>
        <div
          style={{
            display: "flex",
            flexWrap: "wrap",
            justifyContent: "center",
            gap: 12,
            marginTop: 18,
          }}
        >
          {words.map((w, i) => (
            <span
              key={`${w}-${i}`}
              style={{
                fontSize: 38,
                fontWeight: i <= activeWordIdx ? 800 : 500,
                color: i === activeWordIdx ? p.accent : i < activeWordIdx ? p.textMain : "rgba(255,255,255,0.42)",
                transform: i === activeWordIdx ? "scale(1.08)" : "scale(1)",
                transition: "transform 0.12s ease",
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
    <AbsoluteFill
      style={{
        background: `radial-gradient(circle at ${50 + bgShift}% 35%, ${p.glow} 0%, ${p.bgStart} 52%, ${p.bgEnd} 100%)`,
        fontFamily: "'Noto Sans Devanagari', sans-serif",
        padding: "76px 92px",
        display: "flex",
        flexDirection: "row",
        alignItems: "center",
        justifyContent: "space-between",
      }}
    >
      {/* Left column: concise hook + kinetic spring keyword chips */}
      <div
        style={{
          width: 920,
          display: "flex",
          flexDirection: "column",
          gap: 30,
          transform: `translateY(${titleY}px)`,
          opacity: titleSpring,
        }}
      >
        <div
          style={{
            alignSelf: "flex-start",
            padding: "12px 28px",
            borderRadius: 999,
            background: p.badgeBg,
            border: `2px solid ${p.border}`,
            color: p.accent,
            fontSize: 34,
            fontWeight: 800,
          }}
        >
          {rashiLabel} • {mood === "positive" ? "शुभ संकेत" : "सावधगिरी"}
        </div>

        <div
          style={{
            color: p.textMain,
            fontSize: 82,
            fontWeight: 900,
            lineHeight: 1.18,
            textShadow: "0 8px 28px rgba(0,0,0,0.45)",
          }}
        >
          {headline}
        </div>

        <div
          style={{
            display: "flex",
            flexDirection: "column",
            gap: 20,
            marginTop: 12,
          }}
        >
          {keywords.slice(0, 4).map((kw, idx) => {
            const ks = spring({
              frame: Math.max(0, frame - 18 - idx * 14),
              fps,
              config: { damping: 12, stiffness: 110 },
            });
            return (
              <div
                key={kw}
                style={{
                  transform: `translateX(${interpolate(ks, [0, 1], [-48, 0])}px)`,
                  opacity: ks,
                  padding: "18px 30px",
                  borderRadius: 22,
                  background: "rgba(0,0,0,0.34)",
                  borderLeft: `8px solid ${p.accent}`,
                  color: p.textSub,
                  fontSize: 42,
                  fontWeight: 700,
                  maxWidth: 760,
                }}
              >
                {kw}
              </div>
            );
          })}
        </div>
      </div>

      {/* Right column: script-driven dynamic SVG/data visual */}
      <div
        style={{
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
        }}
      >
        {renderVisual()}
      </div>

      {/* Subtle footer badge */}
      <div
        style={{
          position: "absolute",
          bottom: 34,
          left: 92,
          right: 92,
          display: "flex",
          justifyContent: "space-between",
          color: "rgba(255,255,255,0.65)",
          fontSize: 26,
          fontWeight: 600,
        }}
      >
        <span>॥ श्री स्वामी समर्थ ॥ • भाग्यचक्र V11 डायनॅमिक ट्रायल</span>
        <span>स्क्रिप्ट-चालित व्हिज्युअल डेमो (₹0)</span>
      </div>
    </AbsoluteFill>
  );
};
