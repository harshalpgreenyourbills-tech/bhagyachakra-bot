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
              <TopicBadgesRow topics={props.topics} />
              <TopicShowcaseCard topics={props.topics} />
            </div>
          ) : (
            <div style={{ display: "flex", flexDirection: "column", gap: 14, marginTop: 20 }}>
              <TopicShowcaseCard topics={props.topics} />
            </div>
          )}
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
          const delay = 20 + idx * 24;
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

  const chakraRot = (frame / fps) * 20;
  const popScale = spring({ frame, fps, config: { damping: 12, stiffness: 150 } });
  const pulse = 1 + 0.03 * Math.sin((frame / Math.max(1, fps)) * 3.2);

  // Word-by-word Marathi caption sync across segment duration
  const words = (props.narration || "").split(/\s+/).filter(Boolean);
  const wordsPerGroup = 5;
  const groups: string[][] = [];
  for (let i = 0; i < words.length; i += wordsPerGroup) {
    groups.push(words.slice(i, i + wordsPerGroup));
  }
  const progress = frame / Math.max(1, durationInFrames);
  const gIdx = Math.min(groups.length - 1, Math.floor(progress * groups.length));
  const activeGroup = groups[gIdx] || [];
  const activeWordInGroup = Math.floor(
    (progress * groups.length - gIdx) * activeGroup.length
  );

  // Always show glowing Swami photo prominently on hooks & when no separate deity cutout is passed
  const heroDeity = props.isHook || !props.deityUrl ? props.swamiUrl || props.deityUrl : props.deityUrl;

  return (
    <AbsoluteFill style={{ backgroundColor: "#060814" }}>
      {props.bgVideoUrl ? (
        <OffthreadVideo
          src={props.bgVideoUrl}
          style={{ width: "100%", height: "100%", objectFit: "cover" }}
          muted
        />
      ) : null}

      {/* Subtle SVG Corner Ornaments */}
      <SacredCornerOrnament style={{ position: "absolute", left: 26, top: 26, opacity: 0.75 }} />
      <SacredCornerOrnament
        style={{ position: "absolute", right: 26, top: 26, opacity: 0.75 }}
        rotate={90}
      />

      {/* Top Chakra + Hero Deity / Swami */}
      {props.chakraUrl ? (
        <Img
          src={props.chakraUrl}
          style={{
            position: "absolute",
            left: "50%",
            top: 22,
            width: 490,
            height: 490,
            transform: `translateX(-50%) rotate(${chakraRot}deg)`,
          }}
        />
      ) : null}
      {heroDeity ? (
        <Img
          src={heroDeity}
          style={{
            position: "absolute",
            left: "50%",
            top: 52,
            height: 410,
            transform: "translateX(-50%)",
            objectFit: "contain",
            filter: "drop-shadow(0 0 22px rgba(255, 215, 85, 0.8))",
          }}
        />
      ) : null}

      {/* Compulsory Top Sacred Swami Badge with mini Swami avatar */}
      <div
        style={{
          position: "absolute",
          top: 468,
          left: "50%",
          transform: `translateX(-50%) scale(${pulse})`,
          padding: "8px 28px",
          borderRadius: 999,
          background: "linear-gradient(90deg, #9C1909, #E65100)",
          border: "3px solid #FFD54F",
          color: "#FFF8E1",
          fontSize: 34,
          fontWeight: 800,
          fontFamily: "'Noto Sans Devanagari', sans-serif",
          whiteSpace: "nowrap",
          display: "flex",
          alignItems: "center",
          gap: 12,
          boxShadow: "0 0 24px rgba(255, 193, 7, 0.6)",
        }}
      >
        {props.swamiUrl ? (
          <Img
            src={props.swamiUrl}
            style={{
              width: 44,
              height: 44,
              borderRadius: "50%",
              objectFit: "cover",
              border: "2px solid #FFE082",
            }}
          />
        ) : null}
        ॥ श्री स्वामी समर्थ ॥
      </div>

      {/* Zodiac Logo + Rashi Name */}
      {props.zodiacUrl ? (
        <div
          style={{
            position: "absolute",
            top: 552,
            left: "50%",
            transform: `translateX(-50%) scale(${popScale})`,
            display: "flex",
            flexDirection: "column",
            alignItems: "center",
          }}
        >
          <div
            style={{
              width: 330,
              height: 330,
              borderRadius: "50%",
              backgroundColor: "rgba(10, 14, 35, 0.88)",
              border: "6px solid #EBB941",
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
              boxShadow: "0 0 28px rgba(235, 185, 65, 0.45)",
            }}
          >
            <Img src={props.zodiacUrl} style={{ width: 250, height: 250, objectFit: "contain" }} />
          </div>
          <div
            style={{
              marginTop: -24,
              padding: "8px 34px",
              borderRadius: 22,
              backgroundColor: "rgba(10, 14, 35, 0.96)",
              border: "4px solid #EBB941",
              color: "#FFE478",
              fontSize: 44,
              fontWeight: 800,
              fontFamily: "'Noto Sans Devanagari', sans-serif",
            }}
          >
            {props.rashiLabel}
          </div>
        </div>
      ) : null}

      {/* Center Highlight Card */}
      <div
        style={{
          position: "absolute",
          left: 55,
          right: 55,
          top: props.zodiacUrl ? 955 : 640,
          padding: "24px 28px",
          borderRadius: 28,
          backgroundColor: "rgba(10, 14, 35, 0.90)",
          border: "4px solid #EBB941",
          boxShadow: "0 12px 34px rgba(0,0,0,0.6)",
        }}
      >
        <div
          style={{
            color: "#FFDE6E",
            fontSize: 44,
            fontWeight: 800,
            fontFamily: "'Noto Sans Devanagari', sans-serif",
            marginBottom: 14,
            borderBottom: "3px solid rgba(235, 185, 65, 0.7)",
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
              fontSize: 36,
              fontWeight: 700,
              lineHeight: 1.4,
              marginBottom: 8,
              fontFamily: "'Noto Sans Devanagari', sans-serif",
            }}
          >
            • {hl}
          </div>
        ))}
        <div style={{ marginTop: 12 }}>
          <TopicBadgesRow topics={props.topics || ["money"]} delayFrames={6} />
        </div>
      </div>

      {/* Word-Highlighted Dynamic Marathi Captions */}
      {activeGroup.length > 0 ? (
        <div
          style={{
            position: "absolute",
            left: 50,
            right: 50,
            bottom: 245,
            padding: "16px 24px",
            borderRadius: 22,
            backgroundColor: "rgba(0, 0, 0, 0.80)",
            border: "2px solid rgba(255, 213, 79, 0.70)",
            textAlign: "center",
            lineHeight: 1.45,
          }}
        >
          {activeGroup.map((w, wi) => (
            <span
              key={`${gIdx}-${wi}`}
              style={{
                display: "inline-block",
                margin: "0 7px",
                fontSize: 40,
                fontWeight: 800,
                fontFamily: "'Noto Sans Devanagari', sans-serif",
                color: wi <= activeWordInGroup ? "#FFD54F" : "#FFFFFF",
                transform: wi === activeWordInGroup ? "scale(1.08)" : "scale(1)",
              }}
            >
              {w}
            </span>
          ))}
        </div>
      ) : null}

      {/* Compulsory Animated CTA Footer */}
      {props.showCta !== false ? (
        <div
          style={{
            position: "absolute",
            left: 70,
            right: 70,
            bottom: 125,
            padding: "14px 20px",
            borderRadius: 999,
            background: "linear-gradient(90deg, #B71C1C, #E65100)",
            border: "3px solid #FFD54F",
            textAlign: "center",
            color: "#FFFDE7",
            fontSize: 31,
            fontWeight: 800,
            fontFamily: "'Noto Sans Devanagari', sans-serif",
            transform: `scale(${pulse})`,
            boxShadow: "0 0 26px rgba(255, 193, 7, 0.55)",
          }}
        >
          कमेंटमध्ये श्री स्वामी समर्थ लिहा • सबस्क्राईब करा 🙏
        </div>
      ) : null}
    </AbsoluteFill>
  );
};

/* NEW: Full Remotion Animated 1-Liner 12-Rashi Short Composition */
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

  const chakraRot = (frame / Math.max(1, fps)) * 12;
  const plateScale = spring({ frame, fps, config: { damping: 14, stiffness: 120 } });
  const pulse = 1 + 0.025 * Math.sin((frame / Math.max(1, fps)) * 3.0);
  const photoZoom = interpolate(frame, [0, durationInFrames], [1.0, 1.09], {
    extrapolateRight: "clamp",
  });
  const sweepX = interpolate(frame, [85, 125], [-140, 1280], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  return (
    <AbsoluteFill style={{ backgroundColor: "transparent" }}>
      {/* Warm royal maroon-saffron ambient festival frame overlay */}
      <div
        style={{
          position: "absolute",
          inset: 0,
          background:
            "radial-gradient(circle at 20% 25%, rgba(160, 42, 10, 0.34), transparent 55%), radial-gradient(circle at 82% 20%, rgba(195, 115, 15, 0.28), transparent 50%), linear-gradient(180deg, rgba(65, 10, 10, 0.55) 0%, rgba(35, 6, 12, 0.22) 45%, rgba(45, 8, 8, 0.72) 100%)",
          border: "5px solid rgba(255, 200, 75, 0.45)",
          pointerEvents: "none",
        }}
      />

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

      {/* Left Main Visual Area: Intro Swami / Muhurat Card / Festival Rashi Medallion */}
      {props.isIntro ? (
        <div
          style={{
            position: "absolute",
            left: 72,
            top: 122,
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
                width: 410,
                height: 410,
                objectFit: "contain",
                filter: "drop-shadow(0 0 32px rgba(255, 210, 75, 0.9))",
              }}
            />
          ) : null}
          <div
            style={{
              padding: "10px 30px",
              borderRadius: 999,
              background: "linear-gradient(90deg, #7B1113, #D84315)",
              border: "3px solid #FFD54F",
              color: "#FFFDE7",
              fontSize: 31,
              fontWeight: 800,
              fontFamily: "'Noto Sans Devanagari', sans-serif",
              transform: `scale(${pulse})`,
              boxShadow: "0 0 24px rgba(255, 200, 50, 0.6)",
            }}
          >
            कमेंटमध्ये श्री स्वामी समर्थ लिहा 🙏
          </div>
        </div>
      ) : props.isMuhurat ? (
        <div
          style={{
            position: "absolute",
            left: 64,
            top: 138,
            width: 720,
            padding: "26px 32px",
            borderRadius: 28,
            background: "linear-gradient(135deg, rgba(95, 16, 12, 0.92), rgba(145, 45, 12, 0.88))",
            border: "4px solid #FFD54F",
            boxShadow: "0 12px 36px rgba(0,0,0,0.65)",
            transform: `scale(${plateScale})`,
            display: "flex",
            flexDirection: "column",
            gap: 14,
          }}
        >
          <div style={{ display: "flex", alignItems: "center", gap: 16 }}>
            <AnimatedDiyaSvg frame={frame} fps={fps} size={62} />
            <div>
              <div
                style={{
                  color: "#FFE082",
                  fontSize: 40,
                  fontWeight: 900,
                  fontFamily: "'Noto Sans Devanagari', sans-serif",
                }}
              >
                शुभ मुहूर्त व पूजा विधी
              </div>
              <div
                style={{
                  color: "#FFF8E1",
                  fontSize: 25,
                  fontWeight: 600,
                  fontFamily: "'Noto Sans Devanagari', sans-serif",
                }}
              >
                काय करावे आणि काय टाळावे
              </div>
            </div>
          </div>
          <TopicBadgesRow topics={["remedy", "family", "money"]} delayFrames={8} />
        </div>
      ) : (
        <div
          style={{
            position: "absolute",
            left: 60,
            top: 128,
            display: "flex",
            alignItems: "center",
            gap: 28,
          }}
        >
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
                  width: 345,
                  height: 345,
                  borderRadius: "50%",
                  background: "radial-gradient(circle, #6E1410 0%, #2C0606 100%)",
                  border: "6px solid #FFD54F",
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "center",
                  boxShadow: "0 0 36px rgba(255, 200, 65, 0.55)",
                }}
              >
                <Img
                  src={props.zodiacUrl}
                  style={{ width: 265, height: 265, objectFit: "contain" }}
                />
              </div>
              {props.rashiLabel ? (
                <div
                  style={{
                    marginTop: -24,
                    padding: "10px 40px",
                    borderRadius: 26,
                    background: "linear-gradient(90deg, #7B1113, #BF360C)",
                    border: "4px solid #FFD54F",
                    color: "#FFE88A",
                    fontSize: 48,
                    fontWeight: 900,
                    fontFamily: "'Noto Sans Devanagari', sans-serif",
                  }}
                >
                  {props.rashiLabel}
                </div>
              ) : null}
            </div>
          ) : null}
          <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
            <TopicShowcaseCard topics={props.topics || ["remedy", "money", "family"]} />
          </div>
        </div>
      )}

      {/* Right Prominent Festival Hero Photo Card (from Pixabay) */}
      {props.relatedPhotoUrl ? (
        <div
          style={{
            position: "absolute",
            right: 54,
            top: 132,
            width: 540,
            height: 360,
            borderRadius: 28,
            overflow: "hidden",
            border: "5px solid #FFD54F",
            boxShadow: "0 14px 40px rgba(0, 0, 0, 0.72), 0 0 30px rgba(255, 195, 50, 0.32)",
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
          <div
            style={{
              position: "absolute",
              left: 0,
              right: 0,
              bottom: 0,
              padding: "10px 18px",
              background: "linear-gradient(180deg, transparent, rgba(50, 8, 8, 0.92))",
              color: "#FFE88A",
              fontSize: 26,
              fontWeight: 800,
              fontFamily: "'Noto Sans Devanagari', sans-serif",
            }}
          >
            ✨ {props.festivalName}
          </div>
        </div>
      ) : props.chakraUrl ? (
        <Img
          src={props.chakraUrl}
          style={{
            position: "absolute",
            right: 40,
            top: 130,
            width: 470,
            height: 470,
            transform: `rotate(${chakraRot}deg)`,
            opacity: 0.75,
          }}
        />
      ) : null}

      {/* Persistent Swami Avatar Badge on non-intro Festival frames */}
      {!props.isIntro ? (
        <SwamiPersistentBadge swamiUrl={props.swamiUrl} pulse={pulse} />
      ) : null}

      {/* Bottom Royal Maroon-Gold Festival Info Card */}
      <div
        style={{
          position: "absolute",
          left: 56,
          bottom: 84,
          width: 1230,
          padding: "22px 32px",
          borderRadius: 28,
          background: "linear-gradient(135deg, rgba(68, 12, 12, 0.93) 0%, rgba(42, 8, 16, 0.94) 100%)",
          border: "4px solid #FFD54F",
          boxShadow: "0 14px 44px rgba(0, 0, 0, 0.72)",
          overflow: "hidden",
        }}
      >
        <SacredCornerOrnament style={{ position: "absolute", left: 6, top: 6, opacity: 0.7 }} />
        <SacredCornerOrnament
          style={{ position: "absolute", right: 6, top: 6, opacity: 0.7 }}
          rotate={90}
        />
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
          const delay = 18 + idx * 24;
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
