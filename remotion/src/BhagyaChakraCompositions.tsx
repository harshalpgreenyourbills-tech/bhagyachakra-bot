import React from "react";
import {
  AbsoluteFill,
  Img,
  OffthreadVideo,
  interpolate,
  spring,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { TopicBadgesRow, TopicShowcaseCard } from "./TopicIcons";

const RASHI_SHORT_LIST = [
  "मेष", "वृषभ", "मिथुन", "कर्क", "सिंह", "कन्या",
  "तूळ", "वृश्चिक", "धनु", "मकर", "कुंभ", "मीन",
];

export interface SegmentProps {
  bgVideoUrl: string;
  chakraUrl: string;
  deityUrl: string;
  zodiacUrl?: string;
  swamiUrl?: string;
  relatedPhotoUrl?: string;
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
  hideTopBar?: boolean;
  isDedicatedSingleRashi?: boolean;
  dateBadge?: string;
  hideTopicBadges?: boolean;
  topicIconBaseUrl?: string;
  tickerText?: string;
  durationSec?: number;
}

export interface TickerProps {
  tickerText: string;
  swamiUrl?: string;
}

export interface ShortProps {
  bgVideoUrl: string;
  chakraUrl: string;
  deityUrl: string;
  zodiacUrl?: string;
  swamiUrl?: string;
  relatedPhotoUrl?: string;
  rashiLabel: string;
  heading: string;
  highlights: string[];
  narration: string;
  topics: string[];
  isHook: boolean;
  showCta?: boolean;
}

export interface OneLinerItem {
  rashi: string;
  text: string;
}

export interface OneLinerProps {
  bgVideoUrl: string;
  chakraUrl: string;
  swamiUrl?: string;
  dayNum: string;
  monthYear: string;
  lines: OneLinerItem[];
  startTimes: number[];
}

/* Sacred glowing SVG corner ornament rendered cleanly in Remotion across all modes */
const SacredCornerOrnament: React.FC<{ style?: React.CSSProperties; rotate?: number }> = ({
  style,
  rotate = 0,
}) => (
  <svg
    width="56"
    height="56"
    viewBox="0 0 64 64"
    fill="none"
    style={{ ...style, transform: `rotate(${rotate}deg)`, pointerEvents: "none" }}
  >
    <path
      d="M6 54V16C6 10.5 10.5 6 16 6H54"
      stroke="#FFD54F"
      strokeWidth="3.5"
      strokeLinecap="round"
    />
    <circle cx="14" cy="14" r="4" fill="#FFAB40" />
    <path d="M18 28L28 18" stroke="#FFE082" strokeWidth="2.2" strokeLinecap="round" />
  </svg>
);

const ProgressBar12: React.FC<{ activeIdx: number }> = ({ activeIdx }) => {
  if (activeIdx < 1 || activeIdx > 12) return null;
  return (
    <div
      style={{
        position: "absolute",
        top: 16,
        left: 36,
        right: 36,
        display: "flex",
        justifyContent: "space-between",
        gap: 8,
        padding: "9px 14px",
        borderRadius: 20,
        backgroundColor: "rgba(10, 14, 35, 0.86)",
        border: "2px solid rgba(235, 185, 65, 0.72)",
        boxShadow: "0 6px 20px rgba(0,0,0,0.45)",
      }}
    >
      {RASHI_SHORT_LIST.map((name, idx) => {
        const isActive = idx + 1 === activeIdx;
        const isDone = idx + 1 < activeIdx;
        return (
          <div
            key={name}
            style={{
              flex: 1,
              textAlign: "center",
              padding: "6px 4px",
              borderRadius: 12,
              backgroundColor: isActive
                ? "rgba(235, 185, 65, 0.96)"
                : isDone
                ? "rgba(235, 185, 65, 0.24)"
                : "transparent",
              color: isActive ? "#0A0E23" : isDone ? "#FFE082" : "rgba(255,255,255,0.62)",
              fontWeight: isActive ? 800 : 600,
              fontSize: 22,
              fontFamily: "'Noto Sans Devanagari', sans-serif",
              boxShadow: isActive ? "0 0 18px rgba(255, 215, 85, 0.85)" : "none",
            }}
          >
            {name}
          </div>
        );
      })}
    </div>
  );
};

const ScoreMeters: React.FC<{ scores: { health: number; wealth: number; love: number } }> = ({
  scores,
}) => {
  const frame = useCurrentFrame();
  const progress = interpolate(frame, [10, 40], [0, 1], { extrapolateRight: "clamp" });

  const bars = [
    { label: "आर्थिक योग", val: scores.wealth || 82, color: "#FFD54F" },
    { label: "आरोग्य", val: scores.health || 78, color: "#81C784" },
    { label: "नातेसंबंध", val: scores.love || 85, color: "#F48FB1" },
  ];

  return (
    <div
      style={{
        display: "flex",
        flexDirection: "column",
        gap: 11,
        padding: "14px 20px",
        borderRadius: 22,
        backgroundColor: "rgba(10, 14, 35, 0.86)",
        border: "2px solid rgba(235, 185, 65, 0.78)",
        width: 470,
        boxShadow: "0 8px 24px rgba(0,0,0,0.45)",
      }}
    >
      {bars.map((b) => {
        const cur = Math.round(b.val * progress);
        return (
          <div key={b.label} style={{ display: "flex", flexDirection: "column", gap: 4 }}>
            <div
              style={{
                display: "flex",
                justifyContent: "space-between",
                color: "#FFFFFF",
                fontSize: 23,
                fontWeight: 700,
                fontFamily: "'Noto Sans Devanagari', sans-serif",
              }}
            >
              <span>{b.label}</span>
              <span style={{ color: b.color }}>{cur}%</span>
            </div>
            <div
              style={{
                height: 12,
                borderRadius: 8,
                backgroundColor: "rgba(255,255,255,0.14)",
                overflow: "hidden",
              }}
            >
              <div
                style={{
                  width: `${cur}%`,
                  height: "100%",
                  borderRadius: 8,
                  background: `linear-gradient(90deg, ${b.color}, #FFFFFF)`,
                }}
              />
            </div>
          </div>
        );
      })}
    </div>
  );
};

/* Compulsory Swami Samarth Mini-Emblem + Ghoshna + CTA Pill for non-intro landscape frames */
const SwamiPersistentBadge: React.FC<{ swamiUrl?: string; pulse: number }> = ({
  swamiUrl,
  pulse,
}) => (
  <div
    style={{
      position: "absolute",
      left: 56,
      bottom: 365,
      display: "flex",
      alignItems: "center",
      gap: 12,
      padding: "6px 20px 6px 8px",
      borderRadius: 999,
      background: "linear-gradient(90deg, rgba(130,22,8,0.94), rgba(195,70,12,0.94))",
      border: "2.5px solid #FFD54F",
      boxShadow: "0 0 20px rgba(255,193,7,0.45)",
      transform: `scale(${pulse})`,
    }}
  >
    {swamiUrl ? (
      <Img
        src={swamiUrl}
        style={{
          width: 48,
          height: 48,
          borderRadius: "50%",
          objectFit: "cover",
          border: "2px solid #FFE082",
          backgroundColor: "#1a0a04",
        }}
      />
    ) : null}
    <span
      style={{
        color: "#FFF8E1",
        fontSize: 23,
        fontWeight: 800,
        fontFamily: "'Noto Sans Devanagari', sans-serif",
        letterSpacing: 0.4,
      }}
    >
      ॥ श्री स्वामी समर्थ ॥ • लाईक, शेअर व सबस्क्राईब करा 🙏
    </span>
  </div>
);

/* Seamless-looping Remotion animated bottom Ticker / Patti for Daily Long & Special videos */
export const TickerStripComp: React.FC<TickerProps> = ({ tickerText, swamiUrl }) => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();

  const text =
    tickerText ||
    "॥ श्री स्वामी समर्थ ॥ • दररोज अचूक पंचांग व १२ राशींचे भविष्य पाहण्यासाठी भाग्यचक्र चॅनेल सबस्क्राईब करा • कमेंटमध्ये श्री स्वामी समर्थ नक्की लिहा 🙏";

  // Continuous seamless scroll from right to left across one loop
  const progress = frame / Math.max(1, durationInFrames);
  const translateX = interpolate(progress, [0, 1], [1920, -2400]);
  const shimmerX = interpolate(progress, [0, 1], [-260, 2100]);

  return (
    <AbsoluteFill style={{ backgroundColor: "transparent", justifyContent: "flex-end" }}>
      <div
        style={{
          position: "relative",
          width: "100%",
          height: 68,
          background: "linear-gradient(90deg, #0D1230 0%, #1C2350 50%, #0D1230 100%)",
          borderTop: "3px solid #FFD54F",
          borderBottom: "2px solid rgba(255, 213, 79, 0.45)",
          display: "flex",
          alignItems: "center",
          overflow: "hidden",
          boxShadow: "0 -6px 24px rgba(0, 0, 0, 0.65)",
        }}
      >
        {/* Golden light sweep moving across the ticker bar */}
        <div
          style={{
            position: "absolute",
            top: 0,
            bottom: 0,
            left: shimmerX,
            width: 240,
            background:
              "linear-gradient(90deg, transparent, rgba(255, 224, 130, 0.22), transparent)",
            transform: "skewX(-20deg)",
            pointerEvents: "none",
          }}
        />

        {/* Scrolling text */}
        <div
          style={{
            whiteSpace: "nowrap",
            transform: `translateX(${translateX}px)`,
            color: "#FFF8E1",
            fontSize: 32,
            fontWeight: 700,
            fontFamily: "'Noto Sans Devanagari', sans-serif",
            letterSpacing: 0.4,
            paddingLeft: 18,
          }}
        >
          {text} &nbsp;&nbsp; ✦ &nbsp;&nbsp; {text}
        </div>

        {/* Left pinned glowing Swami / Brand badge */}
        <div
          style={{
            position: "absolute",
            left: 0,
            top: 0,
            bottom: 0,
            display: "flex",
            alignItems: "center",
            gap: 10,
            padding: "0 22px 0 14px",
            background: "linear-gradient(90deg, #9C1909 0%, #D94E0A 100%)",
            borderRight: "3px solid #FFD54F",
            boxShadow: "6px 0 18px rgba(0,0,0,0.55)",
          }}
        >
          {swamiUrl ? (
            <Img
              src={swamiUrl}
              style={{
                width: 44,
                height: 44,
                borderRadius: "50%",
                objectFit: "cover",
                border: "2px solid #FFE082",
                backgroundColor: "#140804",
              }}
            />
          ) : null}
          <span
            style={{
              color: "#FFE88A",
              fontSize: 28,
              fontWeight: 800,
              fontFamily: "'Noto Sans Devanagari', sans-serif",
              whiteSpace: "nowrap",
            }}
          >
            भाग्यचक्र
          </span>
        </div>
      </div>
    </AbsoluteFill>
  );
};

export const RashiSegmentComp: React.FC<SegmentProps> = (props) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();

  const chakraRot = (frame / fps) * 16;
  const plateScale = spring({ frame, fps, config: { damping: 14, stiffness: 120 } });
  const pulse = 1 + 0.025 * Math.sin((frame / Math.max(1, fps)) * 3.0);
  const fadeOut = props.bgVideoUrl
    ? interpolate(frame, [Math.max(0, durationInFrames - 18), durationInFrames], [1, 0], {
        extrapolateLeft: "clamp",
        extrapolateRight: "clamp",
      })
    : 1;

  // Golden light-sweep on 3rd remedy highlight
  const sweepX = interpolate(frame, [95, 130], [-120, 1250], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  // Subtle Ken Burns zoom on Pixabay related photo if supplied
  const photoZoom = interpolate(frame, [0, durationInFrames], [1.0, 1.08], {
    extrapolateRight: "clamp",
  });

  return (
    <AbsoluteFill
      style={{
        backgroundColor: props.bgVideoUrl ? "#060814" : "transparent",
        opacity: fadeOut,
      }}
    >
      {props.bgVideoUrl ? (
        <OffthreadVideo
          src={props.bgVideoUrl}
          style={{
            width: "100%",
            height: "100%",
            objectFit: "cover",
            transform: `scale(${1.02 + 0.04 * Math.sin((frame / Math.max(1, fps)) * 0.4)})`,
          }}
          muted
        />
      ) : null}

      {/* Optional Pixabay Related Photo Card (for festivals/special topics) */}
      {props.relatedPhotoUrl && !props.isIntro ? (
        <div
          style={{
            position: "absolute",
            right: 52,
            top: 105,
            width: 390,
            height: 230,
            borderRadius: 22,
            overflow: "hidden",
            border: "3px solid #FFD54F",
            boxShadow: "0 10px 30px rgba(0,0,0,0.6)",
          }}
        >
          <Img
            src={props.relatedPhotoUrl}
            style={{
              width: "100%",
              height: "100%",
              objectFit: "cover",
              transform: `scale(${photoZoom})`,
            }}
          />
        </div>
      ) : null}

      {/* Top Rotating Chakra + Deity on Right */}
      {props.chakraUrl ? (
        <Img
          src={props.chakraUrl}
          style={{
            position: "absolute",
            right: -30,
            top: 40,
            width: 720,
            height: 720,
            transform: `rotate(${chakraRot}deg)`,
            opacity: 0.9,
          }}
        />
      ) : null}
      {props.deityUrl ? (
        <Img
          src={props.deityUrl}
          style={{
            position: "absolute",
            right: 35,
            bottom: 0,
            height: 790,
            objectFit: "contain",
          }}
        />
      ) : null}

      {/* 12-Rashi Live Top Bar (hidden for single-rashi, guruvar, or non-12-rashi modes) */}
      {!props.hideTopBar && !props.isDedicatedSingleRashi ? (
        <ProgressBar12 activeIdx={props.rashiIndex} />
      ) : null}

      {/* Top-Left Intro Swami / Rashi Plate */}
      {props.isIntro ? (
        <div
          style={{
            position: "absolute",
            left: 70,
            top: 64,
            display: "flex",
            flexDirection: "column",
            alignItems: "center",
            gap: 12,
            transform: `scale(${plateScale})`,
          }}
        >
          {props.swamiUrl ? (
            <Img
              src={props.swamiUrl}
              style={{
                width: 420,
                height: 455,
                objectFit: "contain",
                filter: "drop-shadow(0 0 28px rgba(255, 215, 85, 0.85))",
              }}
            />
          ) : null}
          <div
            style={{
              padding: "10px 30px",
              borderRadius: 24,
              background: "linear-gradient(90deg, #9C1909, #D94E0A)",
              border: "3px solid #FFD755",
              color: "#FFFDF5",
              fontSize: 32,
              fontWeight: 800,
              fontFamily: "'Noto Sans Devanagari', sans-serif",
              boxShadow: "0 0 24px rgba(255, 200, 60, 0.55)",
              transform: `scale(${pulse})`,
            }}
          >
            ॥ श्री स्वामी समर्थ ॥ • कमेंटमध्ये लिहा 🙏
          </div>
        </div>
      ) : (
        <div
          style={{
            position: "absolute",
            left: 60,
            top: 90,
            display: "flex",
            alignItems: "flex-start",
            gap: 28,
          }}
        >
          {/* Larger Zodiac Logo + Bold 52px Name Plate */}
          {props.zodiacUrl ? (
            <div
              style={{
                display: "flex",
                flexDirection: "column",
                alignItems: "center",
                transform: `scale(${plateScale})`,
              }}
            >
              <div
                style={{
                  width: 375,
                  height: 375,
                  borderRadius: "50%",
                  backgroundColor: "rgba(10, 14, 35, 0.88)",
                  border: "6px solid #EBB941",
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "center",
                  boxShadow: "0 0 34px rgba(235, 185, 65, 0.45)",
                }}
              >
                <Img
                  src={props.zodiacUrl}
                  style={{ width: 285, height: 285, objectFit: "contain" }}
                />
              </div>
              {props.rashiLabel && !props.isDedicatedSingleRashi ? (
                <div
                  style={{
                    marginTop: -26,
                    padding: "10px 42px",
                    borderRadius: 26,
                    backgroundColor: "rgba(10, 14, 35, 0.96)",
                    border: "4px solid #EBB941",
                    color: "#FFE478",
                    fontSize: 50,
                    fontWeight: 800,
                    fontFamily: "'Noto Sans Devanagari', sans-serif",
                  }}
                >
                  {props.rashiLabel}
                </div>
              ) : null}
            </div>
          ) : null}

          {/* Right-Upper Metrics + Lucky Color/Num + Topic SVG Icons */}
          {props.rashiIndex >= 1 ? (
            <div style={{ display: "flex", flexDirection: "column", gap: 12, marginTop: 6 }}>
              <ScoreMeters scores={props.scores} />
              <div style={{ display: "flex", gap: 12, alignItems: "center" }}>
                <div
                  style={{
                    display: "flex",
                    alignItems: "center",
                    gap: 10,
                    padding: "8px 18px",
                    borderRadius: 16,
                    backgroundColor: "rgba(10, 14, 35, 0.88)",
                    border: "2px solid #EBB941",
                    color: "#FFFFFF",
                    fontSize: 24,
                    fontWeight: 700,
                    fontFamily: "'Noto Sans Devanagari', sans-serif",
                  }}
                >
                  <span
                    style={{
                      width: 22,
                      height: 22,
                      borderRadius: "50%",
                      backgroundColor: props.luckyColorHex || "#FFD54F",
                      border: "2px solid #FFFFFF",
                      display: "inline-block",
                    }}
                  />
                  शुभ रंग: {props.luckyColorName || "पिवळा"}
                </div>
                <div
                  style={{
                    padding: "8px 18px",
                    borderRadius: 16,
                    backgroundColor: "rgba(10, 14, 35, 0.88)",
                    border: "2px solid #EBB941",
                    color: "#FFE082",
                    fontSize: 24,
                    fontWeight: 800,
                    fontFamily: "'Noto Sans Devanagari', sans-serif",
                  }}
                >
                  शुभ अंक: {props.luckyNumber || "९"}
                </div>
              </div>
              {!props.hideTopicBadges ? <TopicBadgesRow topics={props.topics} iconBaseUrl={props.topicIconBaseUrl} /> : null}
            </div>
          ) : null}
        </div>
      )}

      {/* Compulsory Swami + Ghoshna + CTA Badge on non-intro segments */}
      {!props.isIntro ? <SwamiPersistentBadge swamiUrl={props.swamiUrl} pulse={pulse} /> : null}

      {/* Bottom Staggered Info Card (lifted above ticker bar) + Golden Sweep on 3rd Highlight */}
      <div
        style={{
          position: "absolute",
          left: 56,
          bottom: 84,
          width: 1210,
          padding: "20px 30px",
          borderRadius: 26,
          backgroundColor: "rgba(10, 14, 35, 0.90)",
          border: "4px solid rgba(235, 185, 65, 0.95)",
          boxShadow: "0 12px 40px rgba(0,0,0,0.68)",
          overflow: "hidden",
        }}
      >
        <SacredCornerOrnament style={{ position: "absolute", left: 4, top: 4, opacity: 0.55 }} />
        <SacredCornerOrnament
          style={{ position: "absolute", right: 4, top: 4, opacity: 0.55 }}
          rotate={90}
        />

        {/* Golden light sweep over 3rd remedy highlight */}
        <div
          style={{
            position: "absolute",
            top: 0,
            bottom: 0,
            left: sweepX,
            width: 120,
            background:
              "linear-gradient(90deg, transparent, rgba(255, 224, 130, 0.28), transparent)",
            transform: "skewX(-20deg)",
            pointerEvents: "none",
          }}
        />
        <div
          style={{
            color: "#FFDE6E",
            fontSize: 40,
            fontWeight: 800,
            fontFamily: "'Noto Sans Devanagari', sans-serif",
            paddingBottom: 10,
            marginBottom: 12,
            borderBottom: "3px solid rgba(235, 185, 65, 0.78)",
          }}
        >
          {props.heading}
        </div>
        {(props.highlights || []).slice(0, 3).map((hl, idx) => {
          const delay = idx === 2 ? 120 : 20 + idx * 42;
          const op = interpolate(frame, [delay, delay + 18], [0, 1], {
            extrapolateLeft: "clamp",
            extrapolateRight: "clamp",
          });
          const tx = interpolate(frame, [delay, delay + 14], [24, 0], {
            extrapolateLeft: "clamp",
            extrapolateRight: "clamp",
          });
          const isRemedy = idx === 2 && hl.includes("उपाय");
          return (
            <div
              key={idx}
              style={{
                opacity: op,
                transform: `translateX(${tx}px)`,
                color: isRemedy ? "#FFE082" : "#F5F8FF",
                fontSize: 31,
                fontWeight: isRemedy ? 800 : 600,
                lineHeight: 1.38,
                marginBottom: 6,
                fontFamily: "'Noto Sans Devanagari', sans-serif",
              }}
            >
              {idx + 1}. {hl}
            </div>
          );
        })}
      </div>
    </AbsoluteFill>
  );
};

export const ShortEnergeticComp: React.FC<ShortProps> = (props) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();

  const popScale = spring({ frame, fps, config: { damping: 12, stiffness: 150 } });
  const pulse = 1 + 0.03 * Math.sin((frame / Math.max(1, fps)) * 3.2);
  const auraScale = 1 + 0.08 * Math.sin((frame / Math.max(1, fps)) * 1.8);
  const progress = Math.min(1, frame / Math.max(1, durationInFrames));

  // Word-by-word Marathi caption sync across segment duration
  const words = (props.narration || "").split(/\s+/).filter(Boolean);
  const wordsPerGroup = 5;
  const groups: string[][] = [];
  for (let i = 0; i < words.length; i += wordsPerGroup) {
    groups.push(words.slice(i, i + wordsPerGroup));
  }
  const gIdx = Math.min(Math.max(0, groups.length - 1), Math.floor(progress * Math.max(1, groups.length)));
  const activeGroup = groups[gIdx] || [];
  const activeWordInGroup = Math.floor(
    (progress * Math.max(1, groups.length) - gIdx) * Math.max(1, activeGroup.length)
  );

  // V9.2 Morning Short rules:
  // - Swami Samarth ONLY on the hook/intro slide (props.isHook)
  // - NO daily deity photo and NO rotating chakra on rashi slides
  // - On rashi slides, show only the big glowing Zodiac logo
  const isHook = Boolean(props.isHook);
  const showSwamiHero = isHook && Boolean(props.swamiUrl);

  // Deterministic floating golden particles (no chakra clutter)
  const particles = [
    { x: 12, speed: 0.9, size: 7, delay: 0 },
    { x: 26, speed: 1.2, size: 5, delay: 22 },
    { x: 44, speed: 0.75, size: 8, delay: 45 },
    { x: 61, speed: 1.1, size: 6, delay: 12 },
    { x: 78, speed: 0.85, size: 7, delay: 34 },
    { x: 89, speed: 1.3, size: 5, delay: 56 },
    { x: 18, speed: 1.05, size: 6, delay: 70 },
    { x: 72, speed: 0.95, size: 8, delay: 90 },
  ];

  return (
    <AbsoluteFill style={{ backgroundColor: "#080612" }}>
      {props.bgVideoUrl ? (
        <OffthreadVideo
          src={props.bgVideoUrl}
          style={{ width: "100%", height: "100%", objectFit: "cover" }}
          muted
        />
      ) : null}

      {/* Deep translucent vignette overlay so Marathi text pops cleanly on any random BG */}
      <div
        style={{
          position: "absolute",
          inset: 0,
          background:
            "radial-gradient(circle at 50% 34%, rgba(255, 179, 0, 0.16), transparent 52%), linear-gradient(180deg, rgba(12, 8, 22, 0.72) 0%, rgba(16, 10, 26, 0.56) 45%, rgba(8, 6, 16, 0.88) 100%)",
          pointerEvents: "none",
        }}
      />

      {/* Soft Floating Golden Particles */}
      {particles.map((pt, idx) => {
        const yPct = 100 - (((frame * pt.speed + pt.delay * 3) % 120) * 0.9);
        const op = 0.25 + 0.4 * Math.sin(((frame + pt.delay) / Math.max(1, fps)) * 2.4);
        return (
          <div
            key={idx}
            style={{
              position: "absolute",
              left: `${pt.x}%`,
              top: `${yPct}%`,
              width: pt.size,
              height: pt.size,
              borderRadius: "50%",
              backgroundColor: "#FFD54F",
              opacity: Math.max(0.08, op),
              boxShadow: "0 0 12px rgba(255, 213, 79, 0.85)",
              pointerEvents: "none",
            }}
          />
        );
      })}

      {/* Top Golden Retention Progress Bar */}
      <div
        style={{
          position: "absolute",
          top: 18,
          left: 44,
          right: 44,
          height: 10,
          borderRadius: 999,
          backgroundColor: "rgba(255, 255, 255, 0.22)",
          overflow: "hidden",
        }}
      >
        <div
          style={{
            width: `${Math.round(progress * 100)}%`,
            height: "100%",
            borderRadius: 999,
            background: "linear-gradient(90deg, #FF9800, #FFE082)",
            boxShadow: "0 0 14px rgba(255, 213, 79, 0.9)",
          }}
        />
      </div>

      {/* Subtle SVG Corner Ornaments */}
      <SacredCornerOrnament style={{ position: "absolute", left: 26, top: 44, opacity: 0.7 }} />
      <SacredCornerOrnament
        style={{ position: "absolute", right: 26, top: 44, opacity: 0.7 }}
        rotate={90}
      />

      {/* Soft Golden Aura Pulse behind Hero (replaces rotating chakra) */}
      <div
        style={{
          position: "absolute",
          top: isHook ? 120 : 210,
          left: "50%",
          width: isHook ? 480 : 520,
          height: isHook ? 480 : 520,
          borderRadius: "50%",
          transform: `translateX(-50%) scale(${auraScale})`,
          background:
            "radial-gradient(circle, rgba(255, 193, 7, 0.36) 0%, rgba(230, 81, 0, 0.16) 48%, transparent 72%)",
          pointerEvents: "none",
        }}
      />

      {/* Hero Visual: Swami Samarth ONLY on Hook/Intro; Big Glowing Zodiac Logo ONLY on Rashi Slides */}
      {showSwamiHero ? (
        <div
          style={{
            position: "absolute",
            top: 120,
            left: "50%",
            transform: `translateX(-50%) scale(${popScale})`,
            display: "flex",
            flexDirection: "column",
            alignItems: "center",
          }}
        >
          <div
            style={{
              width: 390,
              height: 390,
              borderRadius: "50%",
              padding: 10,
              background: "radial-gradient(circle, rgba(255, 213, 79, 0.45), rgba(140, 28, 12, 0.92))",
              border: "6px solid #FFD54F",
              boxShadow: "0 0 42px rgba(255, 193, 7, 0.65)",
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
              overflow: "hidden",
            }}
          >
            <Img
              src={props.swamiUrl}
              style={{
                width: "100%",
                height: "100%",
                borderRadius: "50%",
                objectFit: "cover",
                objectPosition: "top center",
              }}
            />
          </div>
          <div
            style={{
              marginTop: 22,
              transform: `scale(${pulse})`,
              padding: "10px 34px",
              borderRadius: 999,
              background: "linear-gradient(90deg, #8E1B0C, #E65100)",
              border: "3px solid #FFD54F",
              color: "#FFF8E1",
              fontSize: 38,
              fontWeight: 900,
              fontFamily: "'Noto Sans Devanagari', sans-serif",
              whiteSpace: "nowrap",
              boxShadow: "0 0 26px rgba(255, 193, 7, 0.6)",
            }}
          >
            ॥ श्री स्वामी समर्थ ॥
          </div>
        </div>
      ) : props.zodiacUrl ? (
        <div
          style={{
            position: "absolute",
            top: 230,
            left: "50%",
            transform: `translateX(-50%) scale(${popScale})`,
            display: "flex",
            flexDirection: "column",
            alignItems: "center",
          }}
        >
          <div
            style={{
              width: 420,
              height: 420,
              borderRadius: "50%",
              background: "radial-gradient(circle, rgba(120, 28, 12, 0.95), rgba(22, 10, 18, 0.96))",
              border: "8px solid #FFD54F",
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
              boxShadow: "0 0 46px rgba(255, 193, 7, 0.55)",
            }}
          >
            <Img src={props.zodiacUrl} style={{ width: 310, height: 310, objectFit: "contain" }} />
          </div>
          <div
            style={{
              marginTop: -28,
              padding: "12px 46px",
              borderRadius: 999,
              background: "linear-gradient(90deg, #7A140A, #B83D0A)",
              border: "4px solid #FFD54F",
              color: "#FFE88A",
              fontSize: 52,
              fontWeight: 900,
              fontFamily: "'Noto Sans Devanagari', sans-serif",
              boxShadow: "0 8px 28px rgba(0, 0, 0, 0.65)",
            }}
          >
            {props.rashiLabel}
          </div>
        </div>
      ) : props.deityUrl ? (
        <div
          style={{
            position: "absolute",
            top: 200,
            left: "50%",
            transform: `translateX(-50%) scale(${popScale})`,
            display: "flex",
            flexDirection: "column",
            alignItems: "center",
          }}
        >
          <Img
            src={props.deityUrl}
            style={{
              height: 500,
              objectFit: "contain",
              filter: "drop-shadow(0 0 28px rgba(255, 200, 60, 0.55))",
            }}
          />
        </div>
      ) : null}

      {/* Center Highlight Card */}
      <div
        style={{
          position: "absolute",
          left: 58,
          right: 58,
          top: isHook ? 660 : 785,
          padding: "28px 32px",
          borderRadius: 30,
          backgroundColor: "rgba(18, 10, 24, 0.88)",
          border: "4px solid #FFD54F",
          boxShadow: "0 14px 38px rgba(0,0,0,0.65)",
        }}
      >
        <div
          style={{
            color: "#FFE082",
            fontSize: 46,
            fontWeight: 900,
            fontFamily: "'Noto Sans Devanagari', sans-serif",
            marginBottom: 14,
            borderBottom: "3px solid rgba(255, 213, 79, 0.72)",
            paddingBottom: 10,
          }}
        >
          {props.heading}
        </div>
        {(props.highlights || []).slice(0, 3).map((hl, idx) => (
          <div
            key={idx}
            style={{
              color: "#FFFFFF",
              fontSize: 38,
              fontWeight: 700,
              lineHeight: 1.42,
              marginBottom: 10,
              fontFamily: "'Noto Sans Devanagari', sans-serif",
            }}
          >
            ▸ {hl}
          </div>
        ))}
        <div style={{ marginTop: 14 }}>
          <TopicBadgesRow topics={props.topics || ["money"]} delayFrames={4} />
        </div>
      </div>

      {/* Word-Highlighted Dynamic Marathi Captions */}
      {activeGroup.length > 0 ? (
        <div
          style={{
            position: "absolute",
            left: 54,
            right: 54,
            top: isHook ? 1245 : 1310,
            textAlign: "center",
            padding: "16px 22px",
            borderRadius: 22,
            backgroundColor: "rgba(10, 8, 18, 0.78)",
            border: "2px solid rgba(255, 213, 79, 0.55)",
          }}
        >
          {activeGroup.map((w, i) => (
            <span
              key={i}
              style={{
                color: i === activeWordInGroup ? "#FFD54F" : "#FFFFFF",
                fontSize: i === activeWordInGroup ? 48 : 42,
                fontWeight: i === activeWordInGroup ? 900 : 700,
                fontFamily: "'Noto Sans Devanagari', sans-serif",
                marginRight: 12,
                textShadow: i === activeWordInGroup ? "0 0 18px rgba(255, 213, 79, 0.8)" : "none",
              }}
            >
              {w}
            </span>
          ))}
        </div>
      ) : null}

      {/* Clean Bottom CTA Pill (hook / final slide) */}
      <div
        style={{
          position: "absolute",
          bottom: 120,
          left: "50%",
          transform: `translateX(-50%) scale(${pulse})`,
          padding: "14px 40px",
          borderRadius: 999,
          background: "linear-gradient(90deg, #9C1909, #E65100)",
          border: "3px solid #FFD54F",
          color: "#FFF8E1",
          fontSize: 34,
          fontWeight: 800,
          fontFamily: "'Noto Sans Devanagari', sans-serif",
          whiteSpace: "nowrap",
          boxShadow: "0 0 26px rgba(255, 193, 7, 0.55)",
        }}
      >
        लाईक, शेअर व सबस्क्राईब करा
      </div>
    </AbsoluteFill>
  );
};

export const OneLinerShortComp: React.FC<OneLinerProps> = (props) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const curSec = frame / Math.max(1, fps);
  const chakraRot = curSec * 18;
  const pulse = 1 + 0.025 * Math.sin(curSec * 3.0);

  return (
    <AbsoluteFill style={{ backgroundColor: "#060814" }}>
      {props.bgVideoUrl ? (
        <OffthreadVideo
          src={props.bgVideoUrl}
          style={{ width: "100%", height: "100%", objectFit: "cover" }}
          muted
        />
      ) : null}

      {/* Rotating Chakra top-right */}
      {props.chakraUrl ? (
        <Img
          src={props.chakraUrl}
          style={{
            position: "absolute",
            right: -35,
            top: -15,
            width: 340,
            height: 340,
            transform: `rotate(${chakraRot}deg)`,
            opacity: 0.9,
          }}
        />
      ) : null}

      {/* Glowing Swami photo top-right inside Chakra */}
      {props.swamiUrl ? (
        <Img
          src={props.swamiUrl}
          style={{
            position: "absolute",
            right: 26,
            top: 26,
            width: 210,
            height: 210,
            objectFit: "contain",
            filter: "drop-shadow(0 0 18px rgba(255, 215, 85, 0.85))",
          }}
        />
      ) : null}

      {/* Header Calendar Badge + Brand */}
      <div
        style={{
          position: "absolute",
          left: 38,
          top: 36,
          display: "flex",
          alignItems: "center",
          gap: 22,
        }}
      >
        <div
          style={{
            width: 146,
            height: 162,
            borderRadius: 18,
            backgroundColor: "#F5F5F5",
            border: "3px solid #FFD54F",
            overflow: "hidden",
            display: "flex",
            flexDirection: "column",
            alignItems: "center",
            boxShadow: "0 8px 20px rgba(0,0,0,0.5)",
          }}
        >
          <div
            style={{
              width: "100%",
              height: 36,
              backgroundColor: "#C62828",
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
              color: "#FFF",
              fontSize: 18,
              fontWeight: 700,
              fontFamily: "'Noto Sans Devanagari', sans-serif",
            }}
          >
            भाग्यचक्र
          </div>
          <div
            style={{
              color: "#111",
              fontSize: 66,
              fontWeight: 900,
              lineHeight: 1.15,
              fontFamily: "'Noto Sans Devanagari', sans-serif",
              marginTop: 6,
            }}
          >
            {props.dayNum}
          </div>
          <div
            style={{
              color: "#333",
              fontSize: 21,
              fontWeight: 700,
              fontFamily: "'Noto Sans Devanagari', sans-serif",
            }}
          >
            {props.monthYear}
          </div>
        </div>

        <div style={{ display: "flex", flexDirection: "column", gap: 4 }}>
          <div
            style={{
              color: "#FFE882",
              fontSize: 56,
              fontWeight: 900,
              fontFamily: "'Noto Sans Devanagari', sans-serif",
              textShadow: "0 4px 14px rgba(0,0,0,0.8)",
            }}
          >
            आजचे राशीभविष्य
          </div>
          <div
            style={{
              alignSelf: "flex-start",
              padding: "4px 20px",
              borderRadius: 999,
              background: "linear-gradient(90deg, #9C1909, #E65100)",
              border: "2px solid #FFD54F",
              color: "#FFF8E1",
              fontSize: 26,
              fontWeight: 800,
              fontFamily: "'Noto Sans Devanagari', sans-serif",
            }}
          >
            ॥ श्री स्वामी समर्थ ॥
          </div>
        </div>
      </div>

      {/* 12 Animated Rashi Lines */}
      <div
        style={{
          position: "absolute",
          left: 34,
          right: 34,
          top: 235,
          display: "flex",
          flexDirection: "column",
          gap: 11,
        }}
      >
        {(props.lines || []).slice(0, 12).map((item, idx) => {
          const stSec = (props.startTimes || [])[idx] ?? 1.5 + idx * 2.2;
          const stFrame = Math.max(0, Math.round(stSec * fps));
          const s = spring({
            frame: Math.max(0, frame - stFrame),
            fps,
            config: { damping: 14, stiffness: 150 },
          });
          const op = interpolate(frame, [stFrame, stFrame + 8], [0, 1], {
            extrapolateLeft: "clamp",
            extrapolateRight: "clamp",
          });
          const isCurrent =
            curSec >= stSec &&
            curSec < ((props.startTimes || [])[idx + 1] ?? stSec + 3.5);
          return (
            <div
              key={`${item.rashi}-${idx}`}
              style={{
                opacity: op,
                transform: `translateX(${(1 - s) * -36}px) scale(${isCurrent ? 1.02 : 1})`,
                padding: "10px 20px",
                borderRadius: 16,
                backgroundColor: isCurrent
                  ? "rgba(40, 28, 72, 0.94)"
                  : "rgba(10, 14, 35, 0.86)",
                border: isCurrent
                  ? "3px solid #FFD54F"
                  : "2px solid rgba(235, 185, 65, 0.55)",
                display: "flex",
                alignItems: "center",
                gap: 14,
                boxShadow: isCurrent ? "0 0 22px rgba(255, 213, 79, 0.4)" : "none",
              }}
            >
              <span
                style={{
                  color: "#FFD54F",
                  fontSize: 33,
                  fontWeight: 800,
                  fontFamily: "'Noto Sans Devanagari', sans-serif",
                  minWidth: 118,
                  whiteSpace: "nowrap",
                }}
              >
                ▸ {item.rashi}:
              </span>
              <span
                style={{
                  color: "#FFFFFF",
                  fontSize: 31,
                  fontWeight: 600,
                  fontFamily: "'Noto Sans Devanagari', sans-serif",
                  lineHeight: 1.28,
                }}
              >
                {item.text}
              </span>
            </div>
          );
        })}
      </div>

      {/* Compulsory Animated CTA Pill */}
      <div
        style={{
          position: "absolute",
          left: 60,
          right: 60,
          bottom: 58,
          padding: "16px 24px",
          borderRadius: 999,
          background: "linear-gradient(90deg, #9C1909, #E65100)",
          border: "3px solid #FFD54F",
          textAlign: "center",
          color: "#FFFDE7",
          fontSize: 32,
          fontWeight: 800,
          fontFamily: "'Noto Sans Devanagari', sans-serif",
          transform: `scale(${pulse})`,
          boxShadow: "0 0 26px rgba(255, 193, 7, 0.55)",
        }}
      >
        कमेंटमध्ये श्री स्वामी समर्थ लिहा • सबस्क्राईब करा 🙏
      </div>
    </AbsoluteFill>
  );
};


export interface FestivalProps {
  bgVideoUrl: string;
  chakraUrl: string;
  deityUrl: string;
  zodiacUrl?: string;
  swamiUrl?: string;
  relatedPhotoUrl?: string;
  festivalName: string;
  rashiIndex: number;
  rashiLabel: string;
  heading: string;
  highlights: string[];
  topics: string[];
  isIntro: boolean;
  isMuhurat: boolean;
}

/* Animated flickering SVG Diya lamp exclusively for FestivalSpecial mode */
const AnimatedDiyaSvg: React.FC<{ frame: number; fps: number; size?: number }> = ({
  frame,
  fps,
  size = 54,
}) => {
  const flicker = 1 + 0.1 * Math.sin((frame / Math.max(1, fps)) * 9.5);
  return (
    <svg width={size} height={size} viewBox="0 0 64 64" fill="none">
      <ellipse
        cx="32"
        cy="20"
        rx={7 * flicker}
        ry={13 * flicker}
        fill="url(#diyaFlame)"
      />
      <ellipse cx="32" cy="23" rx="3.2" ry="6" fill="#FFFDE7" />
      <path d="M12 36C12 49 21 56 32 56C43 56 52 49 52 36H12Z" fill="#C65102" stroke="#FFD54F" strokeWidth="2.5" />
      <path d="M8 36H56" stroke="#FFE082" strokeWidth="3.5" strokeLinecap="round" />
      <defs>
        <radialGradient id="diyaFlame" cx="50%" cy="65%" r="60%">
          <stop offset="0%" stopColor="#FFF59D" />
          <stop offset="55%" stopColor="#FFB300" />
          <stop offset="100%" stopColor="#E65100" stopOpacity="0.2" />
        </radialGradient>
      </defs>
    </svg>
  );
};

/* Distinct Royal Saffron-Maroon-Gold Festival Special Composition (visually different from Daily Long) */
export const FestivalSpecialComp: React.FC<FestivalProps> = (props) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();

  const plateScale = spring({ frame, fps, config: { damping: 14, stiffness: 120 } });
  const pulse = 1 + 0.025 * Math.sin((frame / Math.max(1, fps)) * 3.0);
  const photoZoom = interpolate(frame, [0, durationInFrames], [1.0, 1.08], {
    extrapolateRight: "clamp",
  });
  const sweepX = interpolate(frame, [85, 125], [-140, 1280], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  // Floating golden temple dust particles
  const particles = [
    { x: 10, s: 0.7, r: 6, d: 0 },
    { x: 24, s: 0.9, r: 5, d: 28 },
    { x: 39, s: 0.65, r: 7, d: 52 },
    { x: 54, s: 0.85, r: 5, d: 16 },
    { x: 68, s: 0.75, r: 6, d: 44 },
    { x: 83, s: 0.95, r: 5, d: 64 },
  ];

  // Combo Layout V9.2:
  // - Full-bleed soft blurred festival photo blended into the background behind warm vignette
  // - NO rectangular photo box stacked over the right-side deity's crown/head!
  // - Intro & Muhurat slides: tasteful center-left rounded golden card (well clear of right deity)
  // - Content slides: animated TopicBadgesRow (money, career, travel, family, health, remedy) — NO zodiac logos!
  const showCenterPhotoCard = Boolean(props.relatedPhotoUrl && props.isMuhurat && !props.isIntro);

  return (
    <AbsoluteFill style={{ backgroundColor: "transparent" }}>
      {/* V9.5: Removed blurred full-bleed overlay so FFmpeg right-side deity cutout stays razor sharp */}

      {/* Warm royal maroon-saffron ambient festival frame overlay */}
      <div
        style={{
          position: "absolute",
          inset: 0,
          background:
            "radial-gradient(circle at 22% 28%, rgba(168, 42, 10, 0.38), transparent 58%), radial-gradient(circle at 80% 25%, rgba(205, 120, 18, 0.28), transparent 52%), linear-gradient(180deg, rgba(62, 10, 10, 0.62) 0%, rgba(35, 6, 12, 0.28) 46%, rgba(42, 8, 8, 0.78) 100%)",
          border: "5px solid rgba(255, 200, 75, 0.45)",
          pointerEvents: "none",
        }}
      />

      {/* Floating Golden Particles */}
      {particles.map((pt, idx) => {
        const yPct = 95 - (((frame * pt.s + pt.d * 2.5) % 105) * 0.85);
        const op = 0.2 + 0.35 * Math.sin(((frame + pt.d) / Math.max(1, fps)) * 2.1);
        return (
          <div
            key={idx}
            style={{
              position: "absolute",
              left: `${pt.x}%`,
              top: `${yPct}%`,
              width: pt.r,
              height: pt.r,
              borderRadius: "50%",
              backgroundColor: "#FFE082",
              opacity: Math.max(0.08, op),
              boxShadow: "0 0 10px rgba(255, 213, 79, 0.8)",
              pointerEvents: "none",
            }}
          />
        );
      })}

      {/* Top Royal Festival Ribbon Banner with flanking animated Diya SVGs */}
      <div
        style={{
          position: "absolute",
          top: 16,
          left: 42,
          right: 42,
          height: 82,
          borderRadius: 24,
          background: "linear-gradient(90deg, #5A0C0C 0%, #9E260A 30%, #B8420C 50%, #9E260A 70%, #5A0C0C 100%)",
          border: "3px solid #FFD54F",
          boxShadow: "0 8px 28px rgba(0, 0, 0, 0.65)",
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          padding: "0 26px",
        }}
      >
        <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
          <AnimatedDiyaSvg frame={frame} fps={fps} size={52} />
          <span
            style={{
              color: "#FFE88A",
              fontSize: 27,
              fontWeight: 800,
              fontFamily: "'Noto Sans Devanagari', sans-serif",
            }}
          >
            सण व उत्सव विशेष
          </span>
        </div>

        <div
          style={{
            color: "#FFFFFF",
            fontSize: 38,
            fontWeight: 900,
            fontFamily: "'Noto Sans Devanagari', sans-serif",
            textShadow: "0 3px 12px rgba(0,0,0,0.7)",
          }}
        >
          ॥ {props.festivalName || "विशेष सण मार्गदर्शन"} ॥
        </div>

        <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
          <span
            style={{
              color: "#FFE88A",
              fontSize: 25,
              fontWeight: 800,
              fontFamily: "'Noto Sans Devanagari', sans-serif",
            }}
          >
            ॥ श्री स्वामी समर्थ ॥
          </span>
          <AnimatedDiyaSvg frame={frame} fps={fps} size={52} />
        </div>
      </div>

      {/* Left/Center Content Area (always well clear of right-side full-height deity!) */}
      {props.isIntro && props.swamiUrl ? (
        <div
          style={{
            position: "absolute",
            left: 64,
            top: 132,
            display: "flex",
            alignItems: "center",
            gap: 28,
            transform: `scale(${plateScale})`,
          }}
        >
          <div style={{ display: "flex", flexDirection: "column", alignItems: "center" }}>
            <div
              style={{
                width: 300,
                height: 300,
                borderRadius: "50%",
                padding: 8,
                background: "radial-gradient(circle, rgba(255,213,79,0.5), rgba(110,20,10,0.92))",
                border: "5px solid #FFD54F",
                boxShadow: "0 0 36px rgba(255,193,7,0.65)",
                overflow: "hidden",
              }}
            >
              <Img
                src={props.swamiUrl}
                style={{ width: "100%", height: "100%", borderRadius: "50%", objectFit: "cover", objectPosition: "top center" }}
              />
            </div>
            <div
              style={{
                marginTop: 14,
                transform: `scale(${pulse})`,
                padding: "8px 24px",
                borderRadius: 999,
                background: "linear-gradient(90deg, #8E1B0C, #E65100)",
                border: "2px solid #FFD54F",
                color: "#FFF8E1",
                fontSize: 24,
                fontWeight: 800,
                fontFamily: "'Noto Sans Devanagari', sans-serif",
                whiteSpace: "nowrap",
              }}
            >
              कमेंटमध्ये श्री स्वामी समर्थ लिहा
            </div>
          </div>

          <div
            style={{
              width: 600,
              padding: "30px 34px",
              borderRadius: 28,
              background: "linear-gradient(135deg, rgba(84, 14, 10, 0.88), rgba(28, 12, 18, 0.90))",
              border: "4px solid #FFD54F",
              boxShadow: "0 14px 40px rgba(0,0,0,0.68)",
              display: "flex",
              flexDirection: "column",
              gap: 14,
            }}
          >
            <div
              style={{
                color: "#FFE082",
                fontSize: 48,
                fontWeight: 900,
                lineHeight: 1.25,
                fontFamily: "'Noto Sans Devanagari', sans-serif",
              }}
            >
              {props.festivalName}
            </div>
            <div
              style={{
                color: "#FFF8E1",
                fontSize: 28,
                fontWeight: 700,
                lineHeight: 1.4,
                fontFamily: "'Noto Sans Devanagari', sans-serif",
              }}
            >
              अचूक शुभ मुहूर्त • पूजा विधी • सण-विशेष महाउपाय
            </div>
          </div>
        </div>
      ) : showCenterPhotoCard ? (
        <div
          style={{
            position: "absolute",
            left: 64,
            top: 138,
            display: "flex",
            alignItems: "center",
            gap: 28,
            transform: `scale(${plateScale})`,
          }}
        >
          <div
            style={{
              width: 520,
              height: 300,
              borderRadius: 26,
              overflow: "hidden",
              border: "4px solid #FFD54F",
              boxShadow: "0 14px 36px rgba(0,0,0,0.68)",
            }}
          >
            <Img
              src={props.relatedPhotoUrl}
              style={{ width: "100%", height: "100%", objectFit: "cover", transform: `scale(${photoZoom})` }}
            />
          </div>
          <div
            style={{
              padding: "24px 30px",
              borderRadius: 24,
              background: "rgba(58, 12, 12, 0.86)",
              border: "3px solid #FFD54F",
              maxWidth: 460,
            }}
          >
            <div
              style={{
                color: "#FFE082",
                fontSize: 36,
                fontWeight: 900,
                fontFamily: "'Noto Sans Devanagari', sans-serif",
                marginBottom: 14,
              }}
            >
              शुभ मुहूर्त व पूजा विधी
            </div>
            <TopicBadgesRow topics={props.topics || ["remedy", "money", "family"]} delayFrames={6} />
          </div>
        </div>
      ) : (
        <div
          style={{
            position: "absolute",
            left: 64,
            top: 190,
            maxWidth: 1020,
            padding: "28px 34px",
            borderRadius: 28,
            background: "linear-gradient(135deg, rgba(72, 14, 14, 0.88), rgba(45, 8, 12, 0.84))",
            border: "3px solid rgba(255, 213, 79, 0.85)",
            boxShadow: "0 14px 38px rgba(0,0,0,0.6)",
            transform: `scale(${plateScale})`,
          }}
        >
          <div
            style={{
              color: "#FFE88A",
              fontSize: 34,
              fontWeight: 800,
              fontFamily: "'Noto Sans Devanagari', sans-serif",
              marginBottom: 18,
            }}
          >
            या भागातील मुख्य प्रभाव व संकेत
          </div>
          <TopicBadgesRow
            topics={props.topics || ["money", "career", "travel", "family", "health", "remedy"]}
            delayFrames={6}
          />
        </div>
      )}

      {/* Bottom Royal Info Card (no duplicate labels, crisp typography) */}
      <div
        style={{
          position: "absolute",
          left: 56,
          right: 610,
          bottom: 104,
          padding: "24px 32px",
          borderRadius: 26,
          background: "linear-gradient(135deg, rgba(58, 10, 12, 0.94), rgba(32, 6, 10, 0.92))",
          border: "4px solid #FFD54F",
          boxShadow: "0 14px 40px rgba(0,0,0,0.7)",
          overflow: "hidden",
        }}
      >
        <div
          style={{
            position: "absolute",
            top: 0,
            bottom: 0,
            left: sweepX,
            width: 130,
            background:
              "linear-gradient(90deg, transparent, rgba(255, 224, 130, 0.30), transparent)",
            transform: "skewX(-20deg)",
            pointerEvents: "none",
          }}
        />
        <div
          style={{
            color: "#FFE082",
            fontSize: 40,
            fontWeight: 900,
            fontFamily: "'Noto Sans Devanagari', sans-serif",
            paddingBottom: 10,
            marginBottom: 12,
            borderBottom: "3px solid rgba(255, 213, 79, 0.8)",
          }}
        >
          {props.heading}
        </div>
        {(props.highlights || []).slice(0, 3).map((hl, idx) => {
          const delay = 14 + idx * 18;
          const op = interpolate(frame, [delay, delay + 14], [0, 1], {
            extrapolateLeft: "clamp",
            extrapolateRight: "clamp",
          });
          const tx = interpolate(frame, [delay, delay + 14], [24, 0], {
            extrapolateLeft: "clamp",
            extrapolateRight: "clamp",
          });
          const isRemedy = idx === 2 && hl.includes("उपाय");
          return (
            <div
              key={idx}
              style={{
                opacity: op,
                transform: `translateX(${tx}px)`,
                color: isRemedy ? "#FFD54F" : "#FFF8E1",
                fontSize: 31,
                fontWeight: isRemedy ? 800 : 600,
                lineHeight: 1.38,
                marginBottom: 6,
                fontFamily: "'Noto Sans Devanagari', sans-serif",
              }}
            >
              {idx + 1}. {hl}
            </div>
          );
        })}
      </div>
    </AbsoluteFill>
  );
};
