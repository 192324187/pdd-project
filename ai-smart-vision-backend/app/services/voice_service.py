LANGUAGE_NAMES = {
    "en": "English",
    "te": "Telugu",
    "hi": "Hindi",
    "ml": "Malayalam",
    "ta": "Tamil",
    "kn": "Kannada",
}

_POSITION_LABELS = {
    "en": {"Center": "in front of you", "Left": "on your left", "Right": "on your right"},
    "te": {"Center": "మీ ముందు", "Left": "మీ ఎడమ వైపున", "Right": "మీ కుడి వైపున"},
    "hi": {"Center": "आपके सामने", "Left": "आपके बाईं ओर", "Right": "आपके दाईं ओर"},
    "ml": {"Center": "നിങ്ങളുടെ മുന്നിൽ", "Left": "നിങ്ങളുടെ ഇടതുവശത്ത്", "Right": "നിങ്ങളുടെ വലതുവശത്ത്"},
    "ta": {"Center": "உங்கள் முன்னால்", "Left": "உங்கள் இடது புறம்", "Right": "உங்கள் வலது புறம்"},
    "kn": {"Center": "ನಿಮ್ಮ ಮುಂದೆ", "Left": "ನಿಮ್ಮ ಎಡಭಾಗದಲ್ಲಿ", "Right": "ನಿಮ್ಮ ಬಲಭಾಗದಲ್ಲಿ"},
}

_NO_OBJECTS = {
    "en": "No objects were detected clearly.",
    "te": "స్పష్టంగా ఏ వస్తువులు గుర్తించబడలేదు.",
    "hi": "कोई वस्तु स्पष्ट रूप से दिखाई नहीं दी।",
    "ml": "വ്യക്തമായി വസ്തുക്കളൊന്നും കണ്ടെത്താനായില്ല.",
    "ta": "பொருட்கள் எதுவும் தெளிவாகக் கண்டறியப்படவில்லை.",
    "kn": "ಯಾವುದೇ ವಸ್ತುಗಳು ಸ್ಪಷ್ಟವಾಗಿ ಕಂಡುಬಂದಿಲ್ಲ.",
}

_NO_TEXT = {
    "en": "No readable text was found in the image.",
    "te": "చిత్రంలో చదవగలిగే టెక్స్ట్ ఏదీ కనిపించలేదు.",
    "hi": "छवि में पढ़ने योग्य कोई टेक्स्ट नहीं मिला।",
    "ml": "ചിത്രത്തിൽ വായിക്കാവുന്ന എഴുത്തുകളൊന്നും കണ്ടെത്തിയില്ല.",
    "ta": "படத்தில் படிக்கக்கூடிய உரை எதுவும் இல்லை.",
    "kn": "ಚಿತ್ರದಲ್ಲಿ ಓದಬಹುದಾದ ಯಾವುದೇ ಪಠ್ಯ ಕಂಡುಬಂದಿಲ್ಲ.",
}

_TEXT_PREFIX = {
    "en": "The text says:",
    "te": "టెక్స్ట్ ఇలా ఉంది:",
    "hi": "लिखा हुआ टेक्स्ट है:",
    "ml": "എഴുതിയിരിക്കുന്നത്:",
    "ta": "எழுதப்பட்ட உரை:",
    "kn": "ಪಠ್ಯ ಹೀಗಿದೆ:",
}

_CURRENCY_NOT_MONEY = {
    "en": "Not money. No currency note was detected.",
    "te": "ఇది డబ్బు కాదు. కరెన్సీ నోటు గుర్తించబడలేదు.",
    "hi": "यह पैसे नहीं हैं। कोई मुद्रा नोट नहीं मिला।",
    "ml": "ഇത് പണമല്ല. കറൻസി നോട്ടൊന്നും കണ്ടെത്തിയില്ല.",
    "ta": "இது பணம் அல்ல. ரூபாய் நோட்டு எதுவும் கண்டறியப்படவில்லை.",
    "kn": "ಇದು ಹಣವಲ್ಲ. ಯಾವುದೇ ನೋಟು ಕಂಡುಬಂದಿಲ್ಲ.",
}

_FACE_NO_FACE = {
    "en": "No face detected. Check again.",
    "te": "ముఖం గుర్తించబడలేదు. దయచేసి మళ్ళీ తనిఖీ చేయండి.",
    "hi": "कोई चेहरा दिखाई नहीं दिया। कृपया फिर से जांचें।",
    "ml": "മുഖം കണ്ടെത്താനായില്ല. ദയവായി വീണ്ടും പരിശോധിക്കുക.",
    "ta": "முகம் கண்டறியப்படவில்லை. மீண்டும் சரிபார்க்கவும்.",
    "kn": "ಮುಖ ಕಂಡುಬಂದಿಲ್ಲ. ದಯವಿಟ್ಟು ಮತ್ತೆ ಪರಿಶೀಲಿಸಿ.",
}

_CURRENCY_DETECTED = {
    "en": {10: "This is a ten rupee note.", 20: "This is a twenty rupee note.", 50: "This is a fifty rupee note.", 100: "This is a one hundred rupee note.", 200: "This is a two hundred rupee note.", 500: "This is a five hundred rupee note.", 2000: "This is a two thousand rupee note."},
    "te": {10: "ఇది పది రూపాయల నోటు.", 20: "ఇది ఇరవై రూపాయల నోటు.", 50: "ఇది యాభై రూపాయల నోటు.", 100: "ఇది వంద రూపాయల నోటు.", 200: "ఇది రెండు వందల రూపాయల నోటు.", 500: "ఇది ఐదు వందల రూపాయల నోటు.", 2000: "ఇది రెండు వేల రూపాయల నోటు."},
    "hi": {10: "यह दस रुपये का नोट है।", 20: "यह बीस रुपये का नोट है।", 50: "यह पचास रुपये का नोट है।", 100: "यह सौ रुपये का नोट है।", 200: "यह दो सौ रुपये का नोट है।", 500: "यह पाँच सौ रुपये का नोट है।", 2000: "यह दो हज़ार रुपये का नोट है।"},
    "ml": {10: "ഇത് പത്ത് രൂപ നോട്ടാണ്.", 20: "ഇത് ഇരുപത് രൂപ നോട്ടാണ്.", 50: "ഇത് അമ്പത് രൂപ നോട്ടാണ്.", 100: "ഇത് നൂറ് രൂപ നോട്ടാണ്.", 200: "ഇത് ഇരുന്നൂറ് രൂപ നോട്ടാണ്.", 500: "ഇത് അഞ്ഞൂറ് രൂപ നോട്ടാണ്.", 2000: "ഇത് രണ്ടായിരം രൂപ നോട്ടാണ്."},
    "ta": {10: "இது பத்து ரூபாய் நோட்டு.", 20: "இது இருபது ரூபாய் நோட்டு.", 50: "இது ஐம்பது ரூபாய் நோட்டு.", 100: "இது நூறு ரூபாய் நோட்டு.", 200: "இது இருநூறு ரூபாய் நோட்டு.", 500: "இது ஐந்நூறு ரூபாய் நோட்டு.", 2000: "இது இரண்டாயிரம் ரூபாய் நோட்டு."},
    "kn": {10: "ಇದು ಹತ್ತು ರೂಪಾಯಿ ನೋಟು.", 20: "ಇದು ಇಪ್ಪತ್ತು ರೂಪಾಯಿ ನೋಟು.", 50: "ಇದು ಐವತ್ತು ರೂಪಾಯಿ ನೋಟು.", 100: "ಇದು ನೂರು ರೂಪಾಯಿ ನೋಟು.", 200: "ಇದು ಇನ್ನೂರು ರೂಪಾಯಿ ನೋಟು.", 500: "ಇದು ಐನೂರು ರೂಪಾಯಿ ನೋಟು.", 2000: "ಇದು ಎರಡು ಸಾವಿರ ರೂಪಾಯಿ ನೋಟು."},
}

_FACE_UNKNOWN = {
    "en": "An unknown person is visible.",
    "te": "గుర్తుతెలియని వ్యక్తి కనిపిస్తున్నారు.",
    "hi": "कोई अनजान व्यक्ति सामने है।",
    "ml": "അപരിചിതനായ ഒരാൾ മുന്നിലുണ്ട്.",
    "ta": "அறியப்படாத நபர் ஒருவர் தெரிகிறார்.",
    "kn": "ಅಪರಿಚಿತ ವ್ಯಕ್ತಿ ಕಾಣಿಸುತ್ತಿದ್ದಾರೆ.",
}

_FACE_KNOWN = {
    "en": "{name} is standing in front of you.",
    "te": "మీ ముందు {name} ఉన్నారు.",
    "hi": "आपके सामने {name} खड़े हैं।",
    "ml": "നിങ്ങളുടെ മുന്നിൽ {name} ഉണ്ട്.",
    "ta": "உங்கள் முன்னால் {name} இருக்கிறார்.",
    "kn": "ನಿಮ್ಮ ಮುಂದೆ {name} ಇದ್ದಾರೆ.",
}

_NAV_MESSAGES = {
    "en": {
        "right": "An obstacle is ahead. A clear area appears to be on your right.",
        "left": "An obstacle is ahead. A clear area appears to be on your left.",
        "stop": "An obstacle is ahead and nearby. Please stop and check the area carefully.",
        "careful": "There may be limited space ahead. Please continue carefully.",
        "ahead": "A relatively open pathway may be visible ahead. Please verify with available sensors.",
    },
    "te": {
        "right": "మీ ముందు అడ్డంకి ఉంది. కుడి వైపున ఖాళీ మార్గం ఉంది.",
        "left": "మీ ముందు అడ్డంకి ఉంది. ఎడమ వైపున ఖాళీ మార్గం ఉంది.",
        "stop": "మీ ముందు సమీపంలో అడ్డంకి ఉంది. దయచేసి ఆగి జాగ్రత్తగా గమనించండి.",
        "careful": "ముందు తక్కువ స్థలం ఉంది. దయచేసి జాగ్రత్తగా ముందుకు వెళ్లండి.",
        "ahead": "ముందు మార్గం ఖాళీగా ఉన్నట్లు కనిపిస్తోంది. జాగ్రత్తగా కొనసాగండి.",
    },
    "hi": {
        "right": "आपके सामने रुकावट है। दाईं ओर रास्ता साफ दिख रहा है।",
        "left": "आपके सामने रुकावट है। बाईं ओर रास्ता साफ दिख रहा है।",
        "stop": "आपके सामने पास में रुकावट है। कृपया रुकें और ध्यान से जांचें।",
        "careful": "आगे जगह कम हो सकती है। कृपया सावधानी से आगे बढ़ें।",
        "ahead": "आगे का रास्ता अपेक्षाकृत साफ दिख रहा है। कृपया सावधानी से चलें।",
    },
    "ml": {
        "right": "മുന്നിൽ തടസ്സമുണ്ട്. വലതുവശത്ത് വഴി വ്യക്തമായി കാണുന്നു.",
        "left": "മുന്നിൽ തടസ്സമുണ്ട്. ഇടതുവശത്ത് വഴി വ്യക്തമായി കാണുന്നു.",
        "stop": "മുന്നിൽ അടുത്ത് തടസ്സമുണ്ട്. ദയവായി നിർത്തി ശ്രദ്ധയോടെ പരിശോധിക്കുക.",
        "careful": "മുന്നിൽ സ്ഥലം കുറവായിരിക്കാം. ശ്രദ്ധയോടെ മുന്നോട്ട് പോകുക.",
        "ahead": "മുന്നിലെ വഴി താരതമ്യേന തുറന്നതായി തോന്നുന്നു. ശ്രദ്ധിച്ച് മുന്നോട്ട് പോകുക.",
    },
    "ta": {
        "right": "முன்னால் தடை உள்ளது. வலது புறம் வழி தெளிவாக உள்ளது.",
        "left": "முன்னால் தடை உள்ளது. இடது புறம் வழி தெளிவாக உள்ளது.",
        "stop": "முன்னால் அருகில் தடை உள்ளது. தயவுசெய்து நின்று கவனமாகப் பார்க்கவும்.",
        "careful": "முன்னால் இடம் குறைவாக இருக்கலாம். கவனமாகச் செல்லவும்.",
        "ahead": "முன்னால் பாதை திறந்திருப்பதாகத் தெரிகிறது. கவனமாகத் தொடரவும்.",
    },
    "kn": {
        "right": "ಮುಂದೆ ಅಡಚಣೆ ಇದೆ. ಬಲಭಾಗದಲ್ಲಿ ದಾರಿ ಸ್ಪಷ್ಟವಾಗಿದೆ.",
        "left": "ಮುಂದೆ ಅಡಚಣೆ ಇದೆ. ಎಡಭಾಗದಲ್ಲಿ ದಾರಿ ಸ್ಪಷ್ಟವಾಗಿದೆ.",
        "stop": "ಮುಂದೆ ಹತ್ತಿರದಲ್ಲಿ ಅಡಚಣೆ ಇದೆ. ದಯವಿಟ್ಟು ನಿಂತು ಎಚ್ಚರಿಕೆಯಿಂದ ಪರಿಶೀಲಿಸಿ.",
        "careful": "ಮುಂದೆ ಜಾಗ ಕಡಿಮೆಯಿರಬಹುದು. ದಯವಿಟ್ಟು ಎಚ್ಚರಿಕೆಯಿಂದ ಮುಂದುವರಿಯಿರಿ.",
        "ahead": "ಮುಂದಿನ ದಾರಿ ತೆರೆದಿರುವಂತೆ ಕಾಣುತ್ತಿದೆ. ಎಚ್ಚರಿಕೆಯಿಂದ ಮುಂದುವರಿಯಿರಿ.",
    },
}

_OBSTACLE_NONE = {
    "en": "No clear obstacles were detected. Continue with normal awareness.",
    "te": "స్పష్టమైన అడ్డంకులు ఏవీ గుర్తించబడలేదు. సాధారణ జాగ్రత్తతో కొనసాగండి.",
    "hi": "कोई स्पष्ट रुकावट नहीं मिली। सामान्य सावधानी के साथ आगे बढ़ें।",
    "ml": "വ്യക്തമായ തടസ്സങ്ങളൊന്നും കണ്ടെത്തിയില്ല. സാധാരണ ശ്രദ്ധയോടെ തുടരുക.",
    "ta": "தெளிவான தடைகள் எதுவும் கண்டறியப்படவில்லை. சாதாரண கவனத்துடன் தொடரவும்.",
    "kn": "ಸ್ಪಷ್ಟವಾದ ಅಡಚಣೆಗಳು ಕಂಡುಬಂದಿಲ್ಲ. ಸಾಮಾನ್ಯ ಎಚ್ಚರಿಕೆಯೊಂದಿಗೆ ಮುಂದುವರಿಯಿರಿ.",
}

_OBSTACLE_WARNINGS = {
    "en": {"Center": "Obstacle or person detected in front of you. Please slow down and check the path.", "Left": "Obstacle detected on your left.", "Right": "Obstacle detected on your right."},
    "te": {"Center": "మీ ముందు అడ్డంకి లేదా వ్యక్తి ఉన్నారు. దయచేసి వేగం తగ్గించి చూసుకోండి.", "Left": "మీ ఎడమ వైపున అడ్డంకి గుర్తించబడింది.", "Right": "మీ కుడి వైపున అడ్డంకి గుర్తించబడింది."},
    "hi": {"Center": "आपके सामने कोई रुकावट या व्यक्ति है। कृपया धीमे चलें और रास्ता जांचें।", "Left": "आपके बाईं ओर रुकावट मिली है।", "Right": "आपके दाईं ओर रुकावट मिली है।"},
    "ml": {"Center": "നിങ്ങളുടെ മുന്നിൽ തടസ്സമോ ആളോ ഉണ്ട്. വേഗത കുറച്ച് വഴി പരിശോധിക്കുക.", "Left": "നിങ്ങളുടെ ഇടതുവശത്ത് തടസ്സം കണ്ടെത്തി.", "Right": "നിങ്ങളുടെ വലതുവശത്ത് തടസ്സം കണ്ടെത്തി."},
    "ta": {"Center": "உங்கள் முன்னால் தடை அல்லது நபர் உள்ளார். மெதுவாகச் சென்று வழியைப் பார்க்கவும்.", "Left": "உங்கள் இடது புறம் தடை கண்டறியப்பட்டது.", "Right": "உங்கள் வலது புறம் தடை கண்டறியப்பட்டது."},
    "kn": {"Center": "ನಿಮ್ಮ ಮುಂದೆ ಅಡಚಣೆ ಅಥವಾ ವ್ಯಕ್ತಿ ಇದ್ದಾರೆ. ದಯವಿಟ್ಟು ನಿಧಾನಿಸಿ ದಾರಿಯನ್ನು ಪರಿಶೀಲಿಸಿ.", "Left": "ನಿಮ್ಮ ಎಡಭಾಗದಲ್ಲಿ ಅಡಚಣೆ ಕಂಡುಬಂದಿದೆ.", "Right": "ನಿಮ್ಮ ಬಲಭಾಗದಲ್ಲಿ ಅಡಚಣೆ ಕಂಡುಬಂದಿದೆ."},
}


def normalize_language(language: object = "en") -> str:
    if not isinstance(language, str):
        return "en"
    code = language.strip().lower().split("-")[0]
    return code if code in LANGUAGE_NAMES else "en"


class VoiceService:
    def __init__(self, language: str = "en"):
        self.language = normalize_language(language)

    def object_description(self, objects: list[dict]) -> str:
        if not objects:
            return _NO_OBJECTS.get(self.language, _NO_OBJECTS["en"])
        positions = _POSITION_LABELS.get(self.language, _POSITION_LABELS["en"])
        parts = []
        for item in objects[:5]:
            position = item["position"]
            location = positions.get(position, positions["Center"])
            name = item["name"]
            width = item.get("width_px")
            height = item.get("height_px")
            coverage = item.get("coverage_pct")
            screen_text = str(item.get("screen_text") or "").strip()
            clothing = str(item.get("clothing") or "").strip()
            if self.language == "en":
                article = "an" if name[:1].lower() in "aeiou" else "a"
                wear_note = f", wearing {clothing}" if clothing else ""
                dimensions = ""
                if width is not None and height is not None:
                    cov = f", covering {coverage}% of view" if coverage is not None else ""
                    dimensions = f", measuring {width} by {height} pixels in the image{cov}"
                screen_note = f". Content visible: {screen_text}" if screen_text else ""
                parts.append(f"{article} {name} is {location}{wear_note}{dimensions}{screen_note}")
            elif self.language == "te":
                size_note = f" ({width}×{height} px)" if width is not None and height is not None else ""
                txt_note = f". స్క్రీన్ సమాచారం: {screen_text}" if screen_text else ""
                parts.append(f"{location} {name}{size_note} ఉంది{txt_note}")
            elif self.language == "hi":
                size_note = f" ({width}×{height} px)" if width is not None and height is not None else ""
                txt_note = f". स्क्रीन पर लिखा है: {screen_text}" if screen_text else ""
                parts.append(f"{location} {name}{size_note} है{txt_note}")
            elif self.language == "ml":
                size_note = f" ({width}×{height} px)" if width is not None and height is not None else ""
                txt_note = f". സ്ക്രീനിൽ കാണുന്നത്: {screen_text}" if screen_text else ""
                parts.append(f"{location} {name}{size_note} ഉണ്ട്{txt_note}")
            elif self.language == "ta":
                size_note = f" ({width}×{height} px)" if width is not None and height is not None else ""
                txt_note = f". திரையில் உள்ளது: {screen_text}" if screen_text else ""
                parts.append(f"{location} {name}{size_note} உள்ளது{txt_note}")
            elif self.language == "kn":
                size_note = f" ({width}×{height} px)" if width is not None and height is not None else ""
                txt_note = f". ಪರದೆಯ ಮೇಲಿರುವುದು: {screen_text}" if screen_text else ""
                parts.append(f"{location} {name}{size_note} ಇದೆ{txt_note}")
        joined = ". ".join(parts) + "."
        return joined[0].upper() + joined[1:] if self.language == "en" else joined

    def currency_description(
        self,
        denomination: int | float | None,
        currency_code: str = "INR",
        currency_name: str | None = None,
        country: str | None = None,
    ) -> str:
        if denomination is None:
            return _CURRENCY_NOT_MONEY.get(self.language, _CURRENCY_NOT_MONEY["en"])
        code = (currency_code or "INR").upper()
        if code == "INR":
            table = _CURRENCY_DETECTED.get(self.language, _CURRENCY_DETECTED["en"])
            if int(denomination) in table:
                return table[int(denomination)]
            return f"This is a {denomination} Indian rupee note."
        cname = currency_name or code
        country_part = f" from {country}" if country else ""
        return f"This is {denomination} {cname}{country_part}."

    def face_description(self, identity: str, status: str, matched_names: list[str] | None = None) -> str:
        if status == "No Face":
            return _FACE_NO_FACE.get(self.language, _FACE_NO_FACE["en"])
        if status == "Known Person":
            names = [n for n in (matched_names or []) if n]
            if len(names) > 1 and self.language == "en":
                return f"{', '.join(names[:-1])} and {names[-1]} are visible in front of you."
            template = _FACE_KNOWN.get(self.language, _FACE_KNOWN["en"])
            return template.format(name=names[0] if names else identity)
        return _FACE_UNKNOWN.get(self.language, _FACE_UNKNOWN["en"])

    def ocr_description(self, extracted_text: str) -> str:
        if not extracted_text:
            return _NO_TEXT.get(self.language, _NO_TEXT["en"])
        prefix = _TEXT_PREFIX.get(self.language, _TEXT_PREFIX["en"])
        return f"{prefix} {extracted_text}"

    def navigation_description(self, key: str) -> str:
        table = _NAV_MESSAGES.get(self.language, _NAV_MESSAGES["en"])
        return table.get(key, _NAV_MESSAGES["en"]["ahead"])

    def obstacle_description(self, positions: list[str]) -> str:
        if not positions:
            return _OBSTACLE_NONE.get(self.language, _OBSTACLE_NONE["en"])
        table = _OBSTACLE_WARNINGS.get(self.language, _OBSTACLE_WARNINGS["en"])
        warnings = [table["Center" if pos == "Center" else ("Left" if pos == "Left" else "Right")] for pos in positions]
        return " ".join(dict.fromkeys(warnings))

    def simple(self, message: str) -> str:
        cleaned = " ".join(message.strip().split())
        return cleaned[:500] if cleaned else "Unable to process the image. Please try again."
