import React from "react";
import { Img, spring, staticFile, useCurrentFrame, useVideoConfig } from "remotion";

export type TopicKey =
  | "money"
  | "career"
  | "business"
  | "travel"
  | "education"
  | "family"
  | "health"
  | "property"
  | "warning"
  | "remedy"
  | "love"
  | "marriage"
  | "vehicle"
  | "investment"
  | "expense"
  | "court"
  | "spiritual"
  | "exam"
  | "peace"
  | "luck"
  | "friendship"
  | "energy"
  | "govt"
  | "home";

export const TOPIC_META: Record<TopicKey, { label: string; color: string; bg: string }> = {
  money: { label: "धनलाभ योग", color: "#FFD54F", bg: "rgba(255, 213, 79, 0.16)" },
  career: { label: "नोकरी व प्रगती", color: "#64B5F6", bg: "rgba(100, 181, 246, 0.16)" },
  business: { label: "व्यवसाय वृद्धी", color: "#81C784", bg: "rgba(129, 199, 132, 0.16)" },
  travel: { label: "प्रवास / परदेश", color: "#4DD0E1", bg: "rgba(77, 208, 225, 0.16)" },
  education: { label: "शिक्षण यश", color: "#BA68C8", bg: "rgba(186, 104, 200, 0.16)" },
  family: { label: "कुटुंब सौख्य", color: "#F48FB1", bg: "rgba(244, 143, 177, 0.16)" },
  health: { label: "आरोग्य काळजी", color: "#AED581", bg: "rgba(174, 213, 129, 0.16)" },
  property: { label: "घर व मालमत्ता", color: "#FFB74D", bg: "rgba(255, 183, 77, 0.16)" },
  warning: { label: "सावधान राहा", color: "#FF7043", bg: "rgba(255, 112, 67, 0.18)" },
  remedy: { label: "विशेष उपाय", color: "#FFE082", bg: "rgba(255, 224, 130, 0.18)" },
  love: { label: "प्रेमसंबंध", color: "#F06292", bg: "rgba(240, 98, 146, 0.17)" },
  marriage: { label: "विवाह योग", color: "#FFAB91", bg: "rgba(255, 171, 145, 0.17)" },
  vehicle: { label: "वाहन योग / काळजी", color: "#4FC3F7", bg: "rgba(79, 195, 247, 0.16)" },
  investment: { label: "गुंतवणूक संधी", color: "#A5D6A7", bg: "rgba(165, 214, 167, 0.16)" },
  expense: { label: "खर्च नियंत्रण", color: "#EF9A9A", bg: "rgba(239, 154, 154, 0.17)" },
  court: { label: "कायदा व निर्णय", color: "#B0BEC5", bg: "rgba(176, 190, 197, 0.16)" },
  spiritual: { label: "अध्यात्म व भक्ती", color: "#FFCC80", bg: "rgba(255, 204, 128, 0.18)" },
  exam: { label: "परीक्षा व स्पर्धा", color: "#CE93D8", bg: "rgba(206, 147, 216, 0.16)" },
  peace: { label: "मनःशांती", color: "#80DEEA", bg: "rgba(128, 222, 234, 0.16)" },
  luck: { label: "भाग्यवृद्धी", color: "#FFE57F", bg: "rgba(255, 229, 127, 0.18)" },
  friendship: { label: "मित्र व सहकार्य", color: "#90CAF9", bg: "rgba(144, 202, 249, 0.16)" },
  energy: { label: "उत्साह व आत्मविश्वास", color: "#FFB300", bg: "rgba(255, 179, 0, 0.17)" },
  govt: { label: "शासकीय कामकाज", color: "#9FA8DA", bg: "rgba(159, 168, 218, 0.16)" },
  home: { label: "गृहसौख्य", color: "#FFCCBC", bg: "rgba(255, 204, 188, 0.16)" },
};

const renderIconSvg = (topic: TopicKey, color: string, size = 32) => {
  switch (topic) {
    case "money":
      return (
        <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke={color} strokeWidth="2.2">
          <circle cx="12" cy="12" r="9" />
          <path d="M9 8h6M9 11h5a2 2 0 0 1 0 4H9l5 4" />
        </svg>
      );
    case "travel":
      return (
        <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke={color} strokeWidth="2.1">
          <path d="M21 16v-2l-8-5V3.5a1.5 1.5 0 0 0-3 0V9l-8 5v2l8-2.5V19l-2 1.5V22l3.5-1 3.5 1v-1.5L13 19v-5.5l8 2.5z" />
        </svg>
      );
    case "education":
    case "exam":
      return (
        <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke={color} strokeWidth="2.1">
          <path d="M22 10v6M2 10l10-5 10 5-10 5-10-5z" />
          <path d="M6 12v5c3 3 9 3 12 0v-5" />
        </svg>
      );
    case "family":
    case "love":
    case "marriage":
      return (
        <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke={color} strokeWidth="2.1">
          <path d="M12 21s-7-4.5-9-9a5 5 0 0 1 9-3 5 5 0 0 1 9 3c-2 4.5-9 9-9 9z" />
        </svg>
      );
    case "career":
    case "govt":
      return (
        <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke={color} strokeWidth="2.1">
          <rect x="2" y="7" width="20" height="14" rx="2" />
          <path d="M16 7V5a2 2 0 0 0-2-2h-4a2 2 0 0 0-2 2v2" />
        </svg>
      );
    case "business":
    case "investment":
      return (
        <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke={color} strokeWidth="2.2">
          <path d="M3 17l6-6 4 4 8-8" />
          <path d="M17 7h4v4" />
        </svg>
      );
    case "expense":
      return (
        <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke={color} strokeWidth="2.2">
          <path d="M3 7l6 6 4-4 8 8" />
          <path d="M17 17h4v-4" />
        </svg>
      );
    case "health":
      return (
        <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke={color} strokeWidth="2.2">
          <path d="M12 5v14M5 12h14" />
          <circle cx="12" cy="12" r="9" />
        </svg>
      );
    case "property":
    case "home":
      return (
        <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke={color} strokeWidth="2.1">
          <path d="M3 10l9-7 9 7v10a1 1 0 0 1-1 1h-5v-6H9v6H4a1 1 0 0 1-1-1V10z" />
        </svg>
      );
    case "vehicle":
      return (
        <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke={color} strokeWidth="2.1">
          <path d="M5 17h14l-1.5-6h-11L5 17z" />
          <circle cx="7.5" cy="17.5" r="2" />
          <circle cx="16.5" cy="17.5" r="2" />
          <path d="M6.5 11l1.5-4h8l1.5 4" />
        </svg>
      );
    case "warning":
    case "court":
      return (
        <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke={color} strokeWidth="2.2">
          <path d="M12 3L2 20h20L12 3z" />
          <path d="M12 9v5M12 17h.01" />
        </svg>
      );
    case "luck":
    case "energy":
      return (
        <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke={color} strokeWidth="2.1">
          <path d="M12 2l2.9 6.26L22 9.27l-5 4.87L18.18 22 12 18.27 5.82 22 7 14.14l-5-4.87 7.1-1.01L12 2z" />
        </svg>
      );
    case "peace":
      return (
        <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke={color} strokeWidth="2.1">
          <circle cx="12" cy="12" r="9" />
          <path d="M12 3v18M12 12l-6.36 6.36M12 12l6.36 6.36" />
        </svg>
      );
    case "friendship":
      return (
        <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke={color} strokeWidth="2.1">
          <circle cx="8" cy="9" r="3" />
          <circle cx="16" cy="9" r="3" />
          <path d="M2 20c0-3 2.5-5 6-5s6 2 6 5M14 15c3.5 0 6 2 6 5" />
        </svg>
      );
    default:
      return (
        <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke={color} strokeWidth="2.1">
          <path d="M12 2c2 3 4 5 4 8a4 4 0 1 1-8 0c0-3 2-5 4-8z" />
          <path d="M5 18h14l-2 3H7l-2-3z" />
        </svg>
      );
  }
};

export const TopicBadgesRow: React.FC<{ topics: string[]; delayFrames?: number; iconBaseUrl?: string }> = ({
  topics,
  delayFrames = 20,
  iconBaseUrl,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const valid = (topics || [])
    .map((t) => t.toLowerCase().trim() as TopicKey)
    .filter((t) => TOPIC_META[t])
    .slice(0, 3);

  if (valid.length === 0) return null;

  return (
    <div style={{ display: "flex", gap: 14, flexWrap: "wrap" }}>
      {valid.map((t, idx) => {
        const meta = TOPIC_META[t];
        const s = spring({
          frame: Math.max(0, frame - (delayFrames + idx * 14)),
          fps,
          config: { damping: 12, stiffness: 140 },
        });
        const floatY = Math.sin((frame + idx * 18) / 14) * 3;
        return (
          <div
            key={`${t}-${idx}`}
            style={{
              transform: `scale(${s}) translateY(${floatY}px)`,
              opacity: s,
              display: "flex",
              alignItems: "center",
              gap: 10,
              padding: "10px 18px",
              borderRadius: 18,
              backgroundColor: meta.bg,
              border: `2px solid ${meta.color}`,
              boxShadow: `0 6px 20px rgba(0,0,0,0.45)`,
            }}
          >
            <Img src={iconBaseUrl ? `${iconBaseUrl}/${t}.png` : staticFile(`topic_icons/${t}.png`)} style={{ width: 44, height: 44, objectFit: "contain" }} />
            <span
              style={{
                color: "#FFFFFF",
                fontSize: 26,
                fontWeight: 700,
                fontFamily: "'Noto Sans Devanagari', sans-serif",
              }}
            >
              {meta.label}
            </span>
          </div>
        );
      })}
    </div>
  );
};

export const TopicShowcaseCard: React.FC<{ topics: string[]; iconBaseUrl?: string }> = ({ topics, iconBaseUrl }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const items = (topics || [])
    .map((t) => t.toLowerCase().trim() as TopicKey)
    .filter((t) => TOPIC_META[t])
    .slice(0, 2);

  if (items.length === 0) return null;

  const pulse = 1 + Math.sin(frame / 18) * 0.015;

  return (
    <div
      style={{
        display: "flex",
        flexDirection: "column",
        gap: 12,
        padding: "20px 24px",
        borderRadius: 26,
        backgroundColor: "rgba(10, 14, 35, 0.88)",
        border: "3px solid rgba(235, 185, 65, 0.85)",
        width: 310,
        alignItems: "center",
        textAlign: "center",
        transform: `scale(${pulse})`,
        boxShadow: "0 12px 32px rgba(0,0,0,0.55)",
      }}
    >
      <div
        style={{
          color: "#FFE082",
          fontSize: 28,
          fontWeight: 800,
          fontFamily: "'Noto Sans Devanagari', sans-serif",
          borderBottom: "2px solid rgba(235, 185, 65, 0.45)",
          paddingBottom: 8,
        }}
      >
        मुख्य विषय व संकेत
      </div>
      {items.map((t, i) => {
        const meta = TOPIC_META[t];
        const s = spring({
          frame: Math.max(0, frame - i * 10),
          fps,
          config: { damping: 12, stiffness: 130 },
        });
        return (
          <div
            key={`${t}-${i}`}
            style={{
              opacity: s,
              transform: `translateX(${(1 - s) * 24}px)`,
              display: "flex",
              alignItems: "center",
              gap: 14,
              padding: "10px 14px",
              borderRadius: 16,
              backgroundColor: meta.bg,
              border: `2px solid ${meta.color}`,
            }}
          >
            <Img src={iconBaseUrl ? `${iconBaseUrl}/${t}.png` : staticFile(`topic_icons/${t}.png`)} style={{ width: 120, height: 120, objectFit: "contain", filter: "drop-shadow(0 0 18px rgba(255,213,79,0.75))" }} />
            <span
              style={{
                color: "#FFE88A",
                fontSize: 32,
                fontWeight: 700,
                fontFamily: "'Noto Sans Devanagari', sans-serif",
              }}
            >
              {meta.label}
            </span>
          </div>
        );
      })}
    </div>
  );
};
