import React from "react";
import { Composition } from "remotion";
import { RashiSegmentComp, ShortEnergeticComp } from "./BhagyaChakraCompositions";

export const RemotionRoot: React.FC = () => {
  return (
    <>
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
        }}
      />
      <Composition
        id="ShortEnergetic"
        component={ShortEnergeticComp}
        durationInFrames={240}
        fps={24}
        width={1080}
        height={1920}
        defaultProps={{
          bgVideoUrl: "",
          chakraUrl: "",
          deityUrl: "",
          zodiacUrl: "",
          rashiLabel: "मेष राशी",
          heading: "आजच्या ३ भाग्यवान राशी",
          highlights: ["अचानक धनलाभाचे योग", "शुभ रंग: केशरी"],
          narration: "श्री स्वामी समर्थ आज या तीन राशींचे नशीब चमकणार आहे",
          topics: ["money"],
          isHook: false,
        }}
      />
    </>
  );
};
