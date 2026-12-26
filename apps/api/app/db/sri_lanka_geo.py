# Authoritative list of Sri Lanka's 9 Provinces and 25 Districts (ISO 3166-2:LK codes)

PROVINCES = [
    {"code": "LK-1", "name_en": "Western", "name_si": "බස්නාහිර පළාත", "name_ta": "மேல் மாகாணம்"},
    {"code": "LK-2", "name_en": "Central", "name_si": "මධ්‍යම පළාත", "name_ta": "மத்திய மாகாணம்"},
    {"code": "LK-3", "name_en": "Southern", "name_si": "දකුණු පළාත", "name_ta": "தென் மாகாணம்"},
    {"code": "LK-4", "name_en": "Northern", "name_si": "උතුරු පළාත", "name_ta": "வடக்கு மாகாணம்"},
    {"code": "LK-5", "name_en": "Eastern", "name_si": "නැගෙනහිර පළාත", "name_ta": "கிழக்கு மாகாணம்"},
    {"code": "LK-6", "name_en": "North Western", "name_si": "වයඹ පළාත", "name_ta": "வடமேல் மாகாணம்"},
    {"code": "LK-7", "name_en": "North Central", "name_si": "උතුරු මැද පළාත", "name_ta": "வடமத்திய மாகாணம்"},
    {"code": "LK-8", "name_en": "Uva", "name_si": "ඌව පළාත", "name_ta": "ஊவா மாகாணம்"},
    {"code": "LK-9", "name_en": "Sabaragamuwa", "name_si": "සබරගමුව පළාත", "name_ta": "சபரகமுவ மாகாணம்"},
]

DISTRICTS = [
    # Western (3)
    {"code": "LK-11", "province_code": "LK-1", "name_en": "Colombo", "name_si": "කොළඹ", "name_ta": "கொழும்பு"},
    {"code": "LK-12", "province_code": "LK-1", "name_en": "Gampaha", "name_si": "ගම්පහ", "name_ta": "கம்பஹா"},
    {"code": "LK-13", "province_code": "LK-1", "name_en": "Kalutara", "name_si": "කළුතර", "name_ta": "களுத்துறை"},
    # Central (3)
    {"code": "LK-21", "province_code": "LK-2", "name_en": "Kandy", "name_si": "මහනුවර", "name_ta": "கண்டி"},
    {"code": "LK-22", "province_code": "LK-2", "name_en": "Matale", "name_si": "මාතලේ", "name_ta": "மாத்தளை"},
    {"code": "LK-23", "province_code": "LK-2", "name_en": "Nuwara Eliya", "name_si": "නුවරඑළිය", "name_ta": "நுவரெலியா"},
    # Southern (3)
    {"code": "LK-31", "province_code": "LK-3", "name_en": "Galle", "name_si": "ගාල්ල", "name_ta": "காலி"},
    {"code": "LK-32", "province_code": "LK-3", "name_en": "Matara", "name_si": "මාතර", "name_ta": "மாத்தறை"},
    {"code": "LK-33", "province_code": "LK-3", "name_en": "Hambantota", "name_si": "හම්බන්තොට", "name_ta": "அம்பாந்தோட்டை"},
    # Northern (5)
    {"code": "LK-41", "province_code": "LK-4", "name_en": "Jaffna", "name_si": "යාපනය", "name_ta": "யாழ்ப்பாணம்"},
    {"code": "LK-42", "province_code": "LK-4", "name_en": "Kilinochchi", "name_si": "කිලිනොච්චිය", "name_ta": "கிளிநொச்சி"},
    {"code": "LK-43", "province_code": "LK-4", "name_en": "Mannar", "name_si": "මන්නාරම", "name_ta": "மன்னார்"},
    {"code": "LK-44", "province_code": "LK-4", "name_en": "Vavuniya", "name_si": "වවුනියාව", "name_ta": "வவுனியா"},
    {"code": "LK-45", "province_code": "LK-4", "name_en": "Mullaitivu", "name_si": "මුලතිව්", "name_ta": "முல்லைத்தீவு"},
    # Eastern (3)
    {"code": "LK-51", "province_code": "LK-5", "name_en": "Batticaloa", "name_si": "මඩකලපුව", "name_ta": "மட்டக்களப்பு"},
    {"code": "LK-52", "province_code": "LK-5", "name_en": "Ampara", "name_si": "අම්පාර", "name_ta": "அம்பாறை"},
    {"code": "LK-53", "province_code": "LK-5", "name_en": "Trincomalee", "name_si": "ත්‍රිකුණාමලය", "name_ta": "திருகோணமலை"},
    # North Western (2)
    {"code": "LK-61", "province_code": "LK-6", "name_en": "Kurunegala", "name_si": "කුරුණෑගල", "name_ta": "குருநாகல்"},
    {"code": "LK-62", "province_code": "LK-6", "name_en": "Puttalam", "name_si": "පුත්තලම", "name_ta": "புத்தளம்"},
    # North Central (2)
    {"code": "LK-71", "province_code": "LK-7", "name_en": "Anuradhapura", "name_si": "අනුරාධපුරය", "name_ta": "அனுராதபுரம்"},
    {"code": "LK-72", "province_code": "LK-7", "name_en": "Polonnaruwa", "name_si": "පොළොන්නරුව", "name_ta": "பொலன்னறுவை"},
    # Uva (2)
    {"code": "LK-81", "province_code": "LK-8", "name_en": "Badulla", "name_si": "බදුල්ල", "name_ta": "பதுளை"},
    {"code": "LK-82", "province_code": "LK-8", "name_en": "Monaragala", "name_si": "මොනරාගල", "name_ta": "மொனராகலை"},
    # Sabaragamuwa (2)
    {"code": "LK-91", "province_code": "LK-9", "name_en": "Ratnapura", "name_si": "රත්නපුර", "name_ta": "இரத்தினபுரி"},
    {"code": "LK-92", "province_code": "LK-9", "name_en": "Kegalle", "name_si": "කෑගල්ල", "name_ta": "கேகாலை"},
]
