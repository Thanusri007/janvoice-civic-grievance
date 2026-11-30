"""Multilingual prompts for JanVoice stateful grievance agent."""

from typing import Dict

PROMPTS: Dict[str, Dict[str, str]] = {
    "en": {
        "welcome": "Welcome to JanVoice. Please tell us your civic problem in your own words.",
        "ask_complaint": "Please describe your civic problem.",
        "ask_category": "What type of problem are you reporting? Please choose or say a category.",
        "ask_state": "Which state is your village or town in?",
        "ask_district": "Which district is it in?",
        "ask_village": "What is the name of your village, town, or ward?",
        "review": "Please review your grievance summary below. You can edit any detail or press Confirm & Save Complaint.",
        "saved": "Your grievance has been saved in the JanVoice local demonstration database. Your reference ID is {reference_id}.",
    },
    "te": {
        "welcome": "జనవాయిస్‌కు స్వాగతం. దయచేసి మీ సమస్యను మీ స్వంత మాటల్లో చెప్పండి.",
        "ask_complaint": "దయచేసి మీ పౌర సమస్యను వివరించండి.",
        "ask_category": "మీరు ఏ రకమైన సమస్యను నివేదిస్తున్నారు? దయచేసి ఒక వర్గాన్ని ఎంచుకోండి.",
        "ask_state": "మీ గ్రామం లేదా పట్టణం ఏ రాష్ట్రంలో ఉంది?",
        "ask_district": "ఇది ఏ జిల్లాలో ఉంది?",
        "ask_village": "మీ గ్రామం, పట్టణం లేదా వార్డు పేరు ఏమిటి?",
        "review": "దయచేసి మీ ఫిర్యాదు సారాంశాన్ని పరిశీలించండి. అవసరమైతే మార్చవచ్చు లేదా నిర్ధారించి సేవ్ చేయండి.",
        "saved": "మీ ఫిర్యాదు జనవాయిస్ స్థానిక డెమో డేటాబేస్‌లో సేవ్ చేయబడింది. మీ రిఫరెన్స్ ఐడి: {reference_id}.",
    },
    "hi": {
        "welcome": "जनवॉइस में आपका स्वागत है। कृपया अपनी नागरिक समस्या अपने शब्दों में बताएं।",
        "ask_complaint": "कृपया अपनी समस्या का विवरण बताएं।",
        "ask_category": "आप किस प्रकार की समस्या की रिपोर्ट कर रहे हैं? कृपया एक श्रेणी चुनें।",
        "ask_state": "आपका गाँव या शहर किस राज्य में है?",
        "ask_district": "यह किस जिले में है?",
        "ask_village": "आपके गाँव, कस्बे या वार्ड का नाम क्या है?",
        "review": "कृपया नीचे अपनी शिकायत का सारांश देखें। आप किसी भी जानकारी को बदल सकते हैं या सबमिट करने की पुष्टि कर सकते हैं।",
        "saved": "आपकी शिकायत जनवॉइस के स्थानीय डेमो डेटाबेस में सहेजी गई है। आपकी संदर्भ आईडी {reference_id} है।",
    },
    "ta": {
        "welcome": "ஜன்வாய்ஸுக்கு வரவேற்கிறோம். உங்கள் குடிமைப் பிரச்சினையை உங்கள் சொந்த வார்த்தைகளில் கூறுங்கள்.",
        "ask_complaint": "தயவுசெய்து உங்கள் பிரச்சினையை விவரிக்கவும்.",
        "ask_category": "நீங்கள் எந்த வகையான பிரச்சினையைப் புகாரளிக்கிறீர்கள்? ஒரு வகையைத் தேர்ந்தெடுக்கவும்.",
        "ask_state": "உங்கள் கிராமம் அல்லது நகரம் எந்த மாநிலத்தில் உள்ளது?",
        "ask_district": "இது எந்த மாவட்டத்தில் உள்ளது?",
        "ask_village": "உங்கள் கிராமம், நகரம் அல்லது வார்டின் பெயர் என்ன?",
        "review": "கீழே உள்ள உங்கள் புகார் சுருக்கத்தைச் சரிபார்க்கவும். தேவைப்பட்டால் திருத்தலாம் அல்லது உறுதிப்படுத்தி சேமிக்கவும்.",
        "saved": "உங்கள் புகார் ஜன்வாய்ஸ் உள்ளூர் டெமோ தரவுத்தளத்தில் சேமிக்கப்பட்டது. உங்கள் குறிப்பு எண்: {reference_id}.",
    },
    "ml": {
        "welcome": "ജൻവോയ്‌സിലേക്ക് സ്വാഗതം. നിങ്ങളുടെ പ്രാദേശിക പ്രശ്നം സ്വന്തം വാക്കുകളിൽ പറയുക.",
        "ask_complaint": "ദയവായി നിങ്ങളുടെ പ്രശ്നം വിവരിക്കുക.",
        "ask_category": "ഏത് തരത്തിലുള്ള പ്രശ്നമാണ് നിങ്ങൾ അറിയിക്കുന്നത്? ദയവായി ഒരു വിഭാഗം തിരഞ്ഞെടുക്കുക.",
        "ask_state": "നിങ്ങളുടെ ഗ്രാമം അല്ലെങ്കിൽ നഗരം ഏത് സംസ്ഥാനത്താണ്?",
        "ask_district": "ഇത് ഏത് ജില്ലയിലാണ്?",
        "ask_village": "നിങ്ങളുടെ ഗ്രാമത്തിന്റെയോ പട്ടണത്തിന്റെയോ വാർഡിന്റെയോ പേര് എന്താണ്?",
        "review": "ചുവടെയുള്ള നിങ്ങളുടെ പരാതി സംഗ്രഹം പരിശോധിക്കുക. ആവശ്യമെങ്കിൽ തിരുത്താം അല്ലെങ്കിൽ സ്ഥിരീകരിച്ച് സേവ് ചെയ്യാം.",
        "saved": "നിങ്ങളുടെ പരാതി ജൻവോയ്‌സ് ലോക്കൽ ഡെമോ ഡാറ്റാബേസിൽ സംരക്ഷിച്ചു. നിങ്ങളുടെ റഫറൻസ് ഐഡി: {reference_id}.",
    },
}


def get_prompt(language: str, key: str, **kwargs: str) -> str:
    lang_prompts = PROMPTS.get(language, PROMPTS["en"])
    template = lang_prompts.get(key, PROMPTS["en"][key])
    return template.format(**kwargs) if kwargs else template
