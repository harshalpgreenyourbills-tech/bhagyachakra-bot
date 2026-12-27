# भाग्यचक्र V10 सेटअप मार्गदर्शक (एकाच कमिटमध्ये सर्व!)

## या पॅचमध्ये काय-काय आहे?
1. **`generate_and_upload.py`**:
   - वार्षिक २०२७ क्रॅश फिक्स (`parse_rashi_index()` + स्पष्ट पूर्णांक JSON स्कीमा).
   - Gemini TTS मधील `400 INVALID_ARGUMENT` फिक्स (`system_instruction` काढले).
   - सर्व लाँग (Daily, Weekly, Monthly, Festival, Annual) साठी **एकसारखा Daily Long पॅटर्न थंबनेल** (चक्र नाही, प्रकाशमान सुवर्ण ग्लो, स्वामी ~145% मोठे `600px`, पट्टीशिवाय मोठे `॥ श्री स्वामी समर्थ ॥`, आणि Weekly साठी छोटी हुक लाइन).
   - 24 Topic PNG आयकॉन्स लपणे बंद (`hideTopicBadges: False`) + `topicIconBaseUrl` जोडले.
   - सर्व लाँगमध्ये राशी लोगंखाली राशीचे नाव स्पष्ट दिसेल.
2. **`.github/workflows/daily_long.yml`**:
   - Daily Long स्क्रिप्ट लांबी `17000` -> **`20000`** कॅरेक्टर्स.
3. **`remotion/src/TopicIcons.tsx` & `BhagyaChakraCompositions.tsx`**:
   - २४ खरे PNG आयकॉन्स दाखवण्यासाठी सपोर्ट (नसल्यास SVG फॉलबॅक).
4. **`analytics_optimizer.py`**:
   - नुसते आकडे नाही तर **Gemini AI कारणमीमांसा** (काय चालले/का, कुठे गळती झाली, पुढच्या ७ दिवसांसाठी ३ ठोस प्रयोग).
5. **`comments_manager.py` + `.github/workflows/comments_auto_reply.yml`**:
   - दिवसातून **१ वेळा (सकाळी ११:०० IST)** न दिलेले कमेंट्स शोधून AI रिप्लाय सुचवणे.
   - Telegram वर `Approve / Reject / Modify` + `Proceed / Go` बटण.
   - स्मार्ट वेळ: ६ पूर्वी `Proceed` → संध्याकाळी ६–८ IST; ६–८ दरम्यान → लगेच (२५–७५ सेकंद रँडम गॅप); ८ नंतर → उद्या सकाळी ८:३०–१०:३० IST.
   - टीप: YouTube API मध्ये Creator Heart/Like एंडपॉइंट नसल्याने Telegram मध्ये थेट कमेंट लिंक दिली आहे.
6. **`docs/custom_video_form.html` + `.github/workflows/custom_video.yml`**:
   - Telegram Mini App साठी एकाच पेजचा Google Form सारखा फॉर्म (multiple YouTube links + instructions box + नेहमी `Unlisted` किंवा `Scheduled`).
7. **`replace_old_thumbnails.py` + `.github/workflows/replace_old_thumbnails.yml`**:
   - जुन्या लाँग व्हिडिओंवर नवीन V10 थंबनेल लावण्यासाठी सुरक्षित एकदाची स्क्रिप्ट (`dry_run` बाय डिफॉल्ट `true`).
8. **`get_youtube_token.py`**:
   - नवीन **`youtube.force-ssl`** स्कोप जोडला आहे (कमेंट्स रिप्लाय व थंबनेल बदलण्यासाठी अनिवार्य!).

## कमिट केल्यानंतर फक्त हे २ स्टेप करा:
1. लॅपटॉपवर `python get_youtube_token.py` चालवा आणि आलेले नवीन **`YOUTUBE_REFRESH_TOKEN`** GitHub Secrets मध्ये अपडेट करा.
2. **Actions → Daily YouTube Comments Review & Auto-Reply → Run workflow** मध्ये `mode: check_scope` निवडून टेस्ट करा.
