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
import { TopicBadgesRow } from "./TopicIcons";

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
  dateBadge?: string;
}

export interface ShortProps {
  bgVideoUrl: string;
  chakraUrl: string;
  deityUrl: string;
  zodiacUrl?: string;
  rashiLabel: string;
  heading: string;
  highlights: string[];
  narration: string;
  topics: string[];
  isHook: boolean;
}

const ProgressBar12: React.FC<{ activeIdx: number }> = ({ activeIdx }) => {
  if (activeIdx < 1 || activeIdx > 12) return null;
  return (
    <div
      style={{
        position: "absolute",
        top: 18,
        left: 36,
        right: 36,
        display: "flex",
        justifyContent: "space-between",
        gap: 8,
        padding: "10px 16px",
        borderRadius: 20,
        backgroundColor: "rgba(10, 14, 35, 0.84)",
        border: "2px solid rgba(235, 185, 65, 0.65)",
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
                ? "rgba(235, 185, 65, 0.95)"
                : isDone
                ? "rgba(235, 185, 65, 0.22)"
                : "transparent",
              color: isActive ? "#0A0E23" : isDone ? "#FFE082" : "rgba(255,255,255,0.6)",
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
  const progress = interpolate(frame, [12, 42], [0, 1], { extrapolateRight: "clamp" });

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
        gap: 12,
        padding: "16px 22px",
        borderRadius: 22,
        backgroundColor: "rgba(10, 14, 35, 0.84)",
        border: "2px solid rgba(235, 185, 65, 0.75)",
        width: 470,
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

export const RashiSegmentComp: React.FC<SegmentProps> = (props) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();

  const chakraRot = (frame / fps) * 16;
  const plateScale = spring({ frame, fps, config: { damping: 14, stiffness: 120 } });
  const fadeOut = props.bgVideoUrl
    ? interpolate(frame, [Math.max(0, durationInFrames - 18), durationInFrames], [1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" })
    : 1;

  // Golden light-sweep on 3rd remedy highlight
  const sweepX = interpolate(frame, [95, 130], [-120, 1250], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  return (
    <AbsoluteFill style={{ backgroundColor: props.bgVideoUrl ? "#060814" : "transparent", opacity: fadeOut }}>
      {props.bgVideoUrl ? (
        <OffthreadVideo
          src={props.bgVideoUrl}
          style={{ width: "100%", height: "100%", objectFit: "cover" }}
          muted
        />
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

      {/* 12-Rashi Live Top Bar */}
      <ProgressBar12 activeIdx={props.rashiIndex} />

      {/* Top-Left Intro Swami / Rashi Plate */}
      {props.isIntro ? (
        <div
          style={{
            position: "absolute",
            left: 70,
            top: 85,
            display: "flex",
            flexDirection: "column",
            alignItems: "center",
            gap: 16,
            transform: `scale(${plateScale})`,
          }}
        >
          <div
            style={{
              padding: "10px 30px",
              borderRadius: 24,
              background: "linear-gradient(90deg, #B71C1C, #E65100)",
              border: "3px solid #FFD54F",
              color: "#FFF8E1",
              fontSize: 38,
              fontWeight: 800,
              fontFamily: "'Noto Sans Devanagari', sans-serif",
              boxShadow: "0 0 28px rgba(255, 213, 79, 0.7)",
            }}
          >
            ॥ श्री स्वामी समर्थ ॥
          </div>
          {props.swamiUrl ? (
            <div
              style={{
                padding: 8,
                borderRadius: 28,
                backgroundColor: "rgba(10, 14, 35, 0.9)",
                border: "5px solid #EBB941",
                boxShadow: "0 0 36px rgba(235, 185, 65, 0.65)",
              }}
            >
              <Img
                src={props.swamiUrl}
                style={{ width: 320, height: 300, objectFit: "cover", borderRadius: 20 }}
              />
            </div>
          ) : null}
          <div
            style={{
              padding: "10px 28px",
              borderRadius: 22,
              backgroundColor: "rgba(180, 55, 10, 0.95)",
              border: "3px solid #FFD755",
              color: "#FFFDF5",
              fontSize: 30,
              fontWeight: 700,
              fontFamily: "'Noto Sans Devanagari', sans-serif",
            }}
          >
            कमेंटमध्ये श्री स्वामी समर्थ लिहा 🙏
          </div>
        </div>
      ) : (
        <div
          style={{
            position: "absolute",
            left: 60,
            top: 95,
            display: "flex",
            alignItems: "flex-start",
            gap: 28,
          }}
        >
          {/* Larger Zodiac Logo + Bold 64px Name Plate */}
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
                  width: 390,
                  height: 390,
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
                  style={{ width: 300, height: 300, objectFit: "contain" }}
                />
              </div>
              <div
                style={{
                  marginTop: -28,
                  padding: "10px 42px",
                  borderRadius: 26,
                  backgroundColor: "rgba(10, 14, 35, 0.96)",
                  border: "4px solid #EBB941",
                  color: "#FFE478",
                  fontSize: 52,
                  fontWeight: 800,
                  fontFamily: "'Noto Sans Devanagari', sans-serif",
                }}
              >
                {props.rashiLabel}
              </div>
            </div>
          ) : null}

          {/* Right-Upper Metrics + Lucky Color/Num + Topic Icons */}
          {props.rashiIndex >= 1 ? (
            <div style={{ display: "flex", flexDirection: "column", gap: 14, marginTop: 10 }}>
              <ScoreMeters scores={props.scores} />
              <div style={{ display: "flex", gap: 14, alignItems: "center" }}>
                <div
                  style={{
                    display: "flex",
                    alignItems: "center",
                    gap: 10,
                    padding: "8px 18px",
                    borderRadius: 16,
                    backgroundColor: "rgba(10, 14, 35, 0.86)",
                    border: "2px solid #EBB941",
                    color: "#FFFFFF",
                    fontSize: 24,
                    fontWeight: 700,
                    fontFamily: "'Noto Sans Devanagari', sans-serif",
                  }}
                >
                  <span
                    style={{
                      width: 24,
                      height: 24,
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
                    backgroundColor: "rgba(10, 14, 35, 0.86)",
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
            </div>
          ) : null}
        </div>
      )}

      {/* Bottom Staggered Info Card + Golden Sweep on 3rd Highlight */}
      <div
        style={{
          position: "absolute",
          left: 56,
          bottom: 54,
          width: 1210,
          padding: "24px 32px",
          borderRadius: 28,
          backgroundColor: "rgba(10, 14, 35, 0.88)",
          border: "4px solid rgba(235, 185, 65, 0.95)",
          boxShadow: "0 12px 40px rgba(0,0,0,0.65)",
          overflow: "hidden",
        }}
      >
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
            fontSize: 42,
            fontWeight: 800,
            fontFamily: "'Noto Sans Devanagari', sans-serif",
            paddingBottom: 12,
            marginBottom: 14,
            borderBottom: "3px solid rgba(235, 185, 65, 0.78)",
          }}
        >
          {props.heading}
        </div>
        {(props.highlights || []).slice(0, 3).map((hl, idx) => {
          const delay = 22 + idx * 28;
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
                fontSize: 33,
                fontWeight: isRemedy ? 800 : 600,
                lineHeight: 1.4,
                marginBottom: 8,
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
    ((progress * groups.length) - gIdx) * activeGroup.length
  );

  return (
    <AbsoluteFill style={{ backgroundColor: "#060814" }}>
      {props.bgVideoUrl ? (
        <OffthreadVideo
          src={props.bgVideoUrl}
          style={{ width: "100%", height: "100%", objectFit: "cover" }}
          muted
        />
      ) : null}

      {/* Top Chakra + Deity */}
      {props.chakraUrl ? (
        <Img
          src={props.chakraUrl}
          style={{
            position: "absolute",
            left: "50%",
            top: 25,
            width: 480,
            height: 480,
            transform: `translateX(-50%) rotate(${chakraRot}deg)`,
          }}
        />
      ) : null}
      {props.deityUrl ? (
        <Img
          src={props.deityUrl}
          style={{
            position: "absolute",
            left: "50%",
            top: 65,
            height: 390,
            transform: "translateX(-50%)",
            objectFit: "contain",
          }}
        />
      ) : null}

      {/* Top Sacred Swami Badge */}
      <div
        style={{
          position: "absolute",
          top: 465,
          left: "50%",
          transform: "translateX(-50%)",
          padding: "8px 28px",
          borderRadius: 20,
          background: "linear-gradient(90deg, #B71C1C, #E65100)",
          border: "3px solid #FFD54F",
          color: "#FFF8E1",
          fontSize: 32,
          fontWeight: 800,
          fontFamily: "'Noto Sans Devanagari', sans-serif",
          whiteSpace: "nowrap",
        }}
      >
        ॥ श्री स्वामी समर्थ ॥
      </div>

      {/* Zodiac Logo + Rashi Name */}
      {props.zodiacUrl ? (
        <div
          style={{
            position: "absolute",
            top: 540,
            left: "50%",
            transform: `translateX(-50%) scale(${popScale})`,
            display: "flex",
            flexDirection: "column",
            alignItems: "center",
          }}
        >
          <div
            style={{
              width: 340,
              height: 340,
              borderRadius: "50%",
              backgroundColor: "rgba(10, 14, 35, 0.88)",
              border: "6px solid #EBB941",
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
            }}
          >
            <Img src={props.zodiacUrl} style={{ width: 255, height: 255, objectFit: "contain" }} />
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
          backgroundColor: "rgba(10, 14, 35, 0.88)",
          border: "4px solid #EBB941",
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
          <TopicBadgesRow topics={props.topics || []} delayFrames={8} />
        </div>
      </div>

      {/* Word-Highlighted Dynamic Marathi Captions at Bottom */}
      {activeGroup.length > 0 ? (
        <div
          style={{
            position: "absolute",
            left: 50,
            right: 50,
            bottom: 220,
            padding: "16px 24px",
            borderRadius: 22,
            backgroundColor: "rgba(0, 0, 0, 0.78)",
            border: "2px solid rgba(255, 213, 79, 0.65)",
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
    </AbsoluteFill>
  );
};
