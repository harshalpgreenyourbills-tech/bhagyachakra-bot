import React from "react";
import { Composition } from "remotion";
import {
  FestivalSpecialComp,
  OneLinerShortComp,
  RashiSegmentComp,
  ShortEnergeticComp,
  TickerStripComp,
} from "./BhagyaChakraCompositions";
import { V11DynamicSceneComp } from "./V11DynamicScenes";

export const RemotionRoot: React.FC = () => {
  return (
    <>
      <Composition
        id="V11DynamicScene"
        component={V11DynamicSceneComp}
        durationInFrames={1200}
        fps={24}
        width={1920}
        height={1080}
        defaultProps={{
          bgVideoFile: "",
          chakraFile: "",
          deityFile: "",
          zodiacFile: "",
          swamiFile: "",
          rashiIndex: 1,
          rashiLabel: "मेष राशी",
          heading: "मेष राशी - आजचे भविष्य",
          highlights: ["आर्थिक लाभ", "आरोग्य उत्तम", "विशेष उपाय: दिवा लावा"],
          topics: ["money", "career", "remedy"],
          scores: { health: 84, wealth: 91, love: 79 },
          luckyColorName: "केशरी",
          luckyColorHex: "#FF9800",
          luckyNumber: "९",
          isIntro: false,
          showCta: false,
          dateBadge: "३ जाने. २०२७",
          tickerText: "॥ श्री स्वामी समर्थ ॥",
          durationSec: 30,
          sceneType: "money" as const,
          mood: "positive" as const,
          v11Hook: "धनलाभ ८६%",
          targetPct: 86,
          highlightRashiIdx: 0,
        }}
      />
      <Composition
        id="RashiSegment"
        component={RashiSegmentComp}
        durationInFrames={360}
        fps={24}
        width={1920}
        height={1080}
        defaultProps={{
          bgVideoUrl: "",
          chakraUrl: "",
          deityUrl: "",
          zodiacUrl: "",
          swamiUrl: "",
          relatedPhotoUrl: "",
          rashiIndex: 1,
          rashiLabel: "मेष राशी",
          heading: "मेष राशी - आजचे भविष्य",
          highlights: ["आर्थिक लाभ", "आरोग्य उत्तम", "विशेष उपाय: दिवा लावा"],
          topics: ["money", "career", "remedy"],
          scores: { health: 84, wealth: 91, love: 79 },
          luckyColorName: "केशरी",
          luckyColorHex: "#FF9800",
          luckyNumber: "९",
          isIntro: false,
          showCta: true,
          hideTopBar: false,
          isDedicatedSingleRashi: false,
          dateBadge: "",
          tickerText: "",
          durationSec: 15,
        }}
      />
      <Composition
        id="FestivalSpecial"
        component={FestivalSpecialComp}
        durationInFrames={480}
        fps={24}
        width={1920}
        height={1080}
        defaultProps={{
          bgVideoUrl: "",
          chakraUrl: "",
          deityUrl: "",
          zodiacUrl: "",
          swamiUrl: "",
          relatedPhotoUrl: "",
          festivalName: "मोक्षदा एकादशी व गीता जयंती",
          rashiIndex: 0,
          rashiLabel: "",
          heading: "शुभ मुहूर्त व पूजा विधी",
          highlights: ["अचूक शुभ मुहूर्त", "काय करावे आणि काय टाळावे", "सण-विशेष महाउपाय"],
          topics: ["remedy", "money", "family"],
          isIntro: false,
          isMuhurat: false,
        }}
      />
      <Composition
        id="TickerStrip"
        component={TickerStripComp}
        durationInFrames={720}
        fps={24}
        width={1920}
        height={84}
        defaultProps={{
          tickerText:
            "॥ श्री स्वामी समर्थ ॥ • दररोज अचूक पंचांग व १२ राशींचे भविष्य पाहण्यासाठी भाग्यचक्र चॅनेल सबस्क्राईब करा • कमेंटमध्ये श्री स्वामी समर्थ नक्की लिहा 🙏",
          swamiUrl: "",
        }}
      />
      <Composition
        id="ShortEnergetic"
        component={ShortEnergeticComp}
        durationInFrames={1080}
        fps={24}
        width={1080}
        height={1920}
        defaultProps={{
          bgVideoUrl: "",
          chakraUrl: "",
          deityUrl: "",
          zodiacUrl: "",
          swamiUrl: "",
          relatedPhotoUrl: "",
          rashiLabel: "मेष राशी",
          heading: "आजच्या ३ भाग्यवान राशी",
          highlights: ["अचानक धनलाभाचे योग", "शुभ रंग: केशरी"],
          narration: "श्री स्वामी समर्थ आज या तीन राशींचे नशीब चमकणार आहे",
          topics: ["money"],
          isHook: false,
          showCta: true,
        }}
      />
      <Composition
        id="OneLinerShort"
        component={OneLinerShortComp}
        durationInFrames={960}
        fps={24}
        width={1080}
        height={1920}
        defaultProps={{
          bgVideoUrl: "",
          chakraUrl: "",
          swamiUrl: "",
          dayNum: "१९",
          monthYear: "डिसेंबर २०२६",
          lines: [],
          startTimes: [],
        }}
      />
    </>
  );
};
