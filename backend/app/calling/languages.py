"""
Shared Sarvam language configuration for browser voice sessions.
"""

from __future__ import annotations

from typing import Final

DEFAULT_LANGUAGE: Final[str] = "en-IN"

SUPPORTED_LANGUAGE_CODES: Final[tuple[str, ...]] = (
    "en-IN",
    "hi-IN",
    "bn-IN",
    "ta-IN",
    "te-IN",
    "kn-IN",
    "ml-IN",
    "mr-IN",
    "gu-IN",
    "pa-IN",
    "od-IN",
)

LANGUAGE_NAMES: Final[dict[str, str]] = {
    "en-IN": "English (India)",
    "hi-IN": "Hindi",
    "bn-IN": "Bengali",
    "ta-IN": "Tamil",
    "te-IN": "Telugu",
    "kn-IN": "Kannada",
    "ml-IN": "Malayalam",
    "mr-IN": "Marathi",
    "gu-IN": "Gujarati",
    "pa-IN": "Punjabi",
    "od-IN": "Odia",
}

# Inference: Sarvam Bulbul speakers can be selected independently of the
# target language, so we assign a distinct default speaker per language.
LANGUAGE_SPEAKERS: Final[dict[str, str]] = {
    "en-IN": "ishita",
    "hi-IN": "shubh",
    "bn-IN": "pooja",
    "ta-IN": "kavya",
    "te-IN": "kavitha",
    "kn-IN": "priya",
    "ml-IN": "niharika",
    "mr-IN": "shruti",
    "gu-IN": "rupali",
    "pa-IN": "kabir",
    "od-IN": "soham",
}

TRIAGE_FIRST_MESSAGES: Final[dict[str, str]] = {
    "en-IN": "Hello, I am your CARELOOP health assistant. I am here to help explain your triage result and next steps.",
    "hi-IN": "नमस्ते, मैं आपका CARELOOP हेल्थ असिस्टेंट हूँ। मैं आपकी ट्रायेज़ रिपोर्ट और अगले कदमों में मदद करने के लिए यहां हूं।",
    "bn-IN": "নমস্কার, আমি আপনার CARELOOP হেলথ অ্যাসিস্ট্যান্ট। আমি আপনার ট্রায়াজ ফলাফল এবং পরবর্তী পদক্ষেপ বুঝিয়ে দিতে এখানে আছি।",
    "ta-IN": "வணக்கம், நான் உங்கள் CARELOOP ஹெல்த் அசிஸ்டன்ட். உங்கள் ட்ரையேஜ் முடிவு மற்றும் அடுத்த படிகளை விளக்க நான் இங்கே இருக்கிறேன்.",
    "te-IN": "నమస్కారం, నేను మీ CARELOOP హెల్త్ అసిస్టెంట్. మీ ట్రయాజ్ ఫలితం మరియు తదుపరి చేయాల్సిన పనుల గురించి సహాయం చేయడానికి నేను ఇక్కడ ఉన్నాను.",
    "kn-IN": "ನಮಸ್ಕಾರ, ನಾನು ನಿಮ್ಮ CARELOOP ಹೆಲ್ತ್ ಅಸಿಸ್ಟೆಂಟ್. ನಿಮ್ಮ ಟ್ರಯಾಜ್ ಫಲಿತಾಂಶ ಮತ್ತು ಮುಂದಿನ ಹಂತಗಳಲ್ಲಿ ಸಹಾಯ ಮಾಡಲು ನಾನು ಇಲ್ಲಿದ್ದೇನೆ.",
    "ml-IN": "നമസ്കാരം, ഞാൻ നിങ്ങളുടെ CARELOOP ഹെൽത്ത് അസിസ്റ്റന്റ് ആണ്. നിങ്ങളുടെ ട്രയാജ് ഫലവും അടുത്ത നടപടികളും വിശദീകരിക്കാൻ ഞാൻ ഇവിടെ ഉണ്ട്.",
    "mr-IN": "नमस्कार, मी तुमचा CARELOOP हेल्थ असिस्टंट आहे. मी तुमच्या ट्रायेज निकालाबद्दल आणि पुढील पायऱ्यांबद्दल मदत करण्यासाठी इथे आहे.",
    "gu-IN": "નમસ્તે, હું તમારો CARELOOP હેલ્થ આસિસ્ટન્ટ છું. તમારા ટ્રાયેજ પરિણામ અને આગળના પગલાં સમજાવવા માટે હું અહીં છું.",
    "pa-IN": "ਸਤ ਸ੍ਰੀ ਅਕਾਲ, ਮੈਂ ਤੁਹਾਡਾ CARELOOP ਹੈਲਥ ਅਸਿਸਟੈਂਟ ਹਾਂ। ਮੈਂ ਤੁਹਾਡੇ ਟ੍ਰਾਇਏਜ਼ ਨਤੀਜੇ ਅਤੇ ਅਗਲੇ ਕਦਮਾਂ ਵਿੱਚ ਮਦਦ ਲਈ ਇੱਥੇ ਹਾਂ।",
    "od-IN": "ନମସ୍କାର, ମୁଁ ଆପଣଙ୍କ CARELOOP ହେଲ୍ଥ ଆସିସ୍ଟାଣ୍ଟ। ଆପଣଙ୍କ ଟ୍ରାଇଏଜ ଫଳାଫଳ ଏବଂ ପରବର୍ତ୍ତୀ ପଦକ୍ଷେପ ବୁଝାଇବାକୁ ମୁଁ ଏଠାରେ ଅଛି।",
}

BOOKING_FIRST_MESSAGES: Final[dict[str, str]] = {
    "en-IN": "Hello, I am your CARELOOP booking assistant. I am here to help arrange your appointment with a clinic.",
    "hi-IN": "नमस्ते, मैं आपका CARELOOP बुकिंग असिस्टेंट हूं। मैं आपकी क्लिनिक अपॉइंटमेंट तय करने में मदद करने के लिए यहां हूं।",
    "bn-IN": "নমস্কার, আমি আপনার CARELOOP বুকিং অ্যাসিস্ট্যান্ট। আমি আপনার ক্লিনিক অ্যাপয়েন্টমেন্ট ঠিক করতে সাহায্য করতে এখানে আছি।",
    "ta-IN": "வணக்கம், நான் உங்கள் CARELOOP புக்கிங் அசிஸ்டன்ட். உங்கள் கிளினிக் அப்பாயின்ட்மென்ட் ஏற்பாடு செய்ய நான் இங்கே இருக்கிறேன்.",
    "te-IN": "నమస్కారం, నేను మీ CARELOOP బుకింగ్ అసిస్టెంట్. మీ క్లినిక్ అపాయింట్‌మెంట్ ఏర్పాటు చేయడానికి నేను ఇక్కడ ఉన్నాను.",
    "kn-IN": "ನಮಸ್ಕಾರ, ನಾನು ನಿಮ್ಮ CARELOOP ಬುಕಿಂಗ್ ಅಸಿಸ್ಟೆಂಟ್. ನಿಮ್ಮ ಕ್ಲಿನಿಕ್ ಅಪಾಯಿಂಟ್‌ಮೆಂಟ್ ವ್ಯವಸ್ಥೆ ಮಾಡಲು ನಾನು ಇಲ್ಲಿದ್ದೇನೆ.",
    "ml-IN": "നമസ്കാരം, ഞാൻ നിങ്ങളുടെ CARELOOP ബുക്കിംഗ് അസിസ്റ്റന്റ് ആണ്. നിങ്ങളുടെ ക്ലിനിക് അപ്പോയിന്റ്‌മെന്റ് ക്രമീകരിക്കാൻ ഞാൻ ഇവിടെ ഉണ്ട്.",
    "mr-IN": "नमस्कार, मी तुमचा CARELOOP बुकिंग असिस्टंट आहे. मी तुमची क्लिनिक अपॉइंटमेंट ठरवण्यासाठी इथे आहे.",
    "gu-IN": "નમસ્તે, હું તમારો CARELOOP બુકિંગ આસિસ્ટન્ટ છું. તમારી ક્લિનિક એપોઇન્ટમેન્ટ ગોઠવવા માટે હું અહીં છું.",
    "pa-IN": "ਸਤ ਸ੍ਰੀ ਅਕਾਲ, ਮੈਂ ਤੁਹਾਡਾ CARELOOP ਬੁਕਿੰਗ ਅਸਿਸਟੈਂਟ ਹਾਂ। ਮੈਂ ਤੁਹਾਡੀ ਕਲੀਨਿਕ ਅਪਾਇੰਟਮੈਂਟ ਸੈਟ ਕਰਨ ਲਈ ਇੱਥੇ ਹਾਂ।",
    "od-IN": "ନମସ୍କାର, ମୁଁ ଆପଣଙ୍କ CARELOOP ବୁକିଂ ଆସିସ୍ଟାଣ୍ଟ। ଆପଣଙ୍କ କ୍ଲିନିକ ଆପଏଣ୍ଟମେଣ୍ଟ ବ୍ୟବସ୍ଥା କରିବାକୁ ମୁଁ ଏଠାରେ ଅଛି।",
}


def normalize_language_code(language: str | None) -> str:
    cleaned = str(language or "").strip()
    if cleaned in SUPPORTED_LANGUAGE_CODES:
        return cleaned
    return DEFAULT_LANGUAGE


def get_language_name(language: str | None) -> str:
    code = normalize_language_code(language)
    return LANGUAGE_NAMES.get(code, LANGUAGE_NAMES[DEFAULT_LANGUAGE])


def get_language_speaker(language: str | None) -> str:
    code = normalize_language_code(language)
    return LANGUAGE_SPEAKERS.get(code, LANGUAGE_SPEAKERS[DEFAULT_LANGUAGE])


def get_first_message(session_type: str, language: str | None) -> str:
    code = normalize_language_code(language)
    source = BOOKING_FIRST_MESSAGES if session_type == "booking" else TRIAGE_FIRST_MESSAGES
    return source.get(code, source[DEFAULT_LANGUAGE])
