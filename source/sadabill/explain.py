"""Plain-language explanations of each charge and tax type, in English and Urdu.

Fixed text, not model output: the same line type always gets the same explanation, nothing is sent to an
API, and the wording can be reviewed once. Keys match CHARGE_LABELS and TAX_LABELS in facts.py.
"""

from __future__ import annotations

# type -> (Urdu label, English explanation, Urdu explanation)
EXPLANATIONS: dict[str, tuple[str, str, str]] = {
    # charges
    "energy": (
        "توانائی چارجز",
        "The cost of the units you used, at your tariff's per-unit rates.",
        "آپ کے استعمال شدہ یونٹس کی قیمت، آپ کے ٹیرف کے فی یونٹ ریٹ کے مطابق۔",
    ),
    "fixed": (
        "مقررہ چارجز",
        "A fixed monthly charge for your connection, paid even in a month when you use few units.",
        "آپ کے کنکشن کا ماہانہ مقررہ چارج، جو کم یونٹس استعمال ہونے پر بھی لگتا ہے۔",
    ),
    "fpa": (
        "فیول پرائس ایڈجسٹمنٹ",
        "The difference between the fuel cost assumed in the tariff and the actual fuel cost of making "
        "electricity in an earlier month. It can add to your bill or reduce it.",
        "ٹیرف میں طے شدہ ایندھن کی لاگت اور پچھلے مہینے بجلی بنانے کی اصل لاگت کا فرق۔ اس سے بل بڑھ "
        "بھی سکتا ہے اور کم بھی ہو سکتا ہے۔",
    ),
    "quarterly_adjustment": (
        "سہ ماہی ایڈجسٹمنٹ",
        "A NEPRA-approved adjustment that recovers or returns the difference in power companies' costs over "
        "a quarter. It can add to your bill or reduce it.",
        "نیپرا کی منظور شدہ ایڈجسٹمنٹ، جو بجلی کمپنیوں کے تین ماہ کے اخراجات کا فرق وصول یا واپس کرتی ہے۔ "
        "اس سے بل بڑھ بھی سکتا ہے اور کم بھی ہو سکتا ہے۔",
    ),
    "surcharge": (
        "سرچارج",
        "An extra per-unit surcharge set by the government on top of the tariff.",
        "ٹیرف کے علاوہ حکومت کی طرف سے فی یونٹ اضافی سرچارج۔",
    ),
    "meter_rent": (
        "میٹر کرایہ",
        "Monthly rent or service charge for the meter.",
        "میٹر کا ماہانہ کرایہ یا سروس چارج۔",
    ),
    "subsidy": (
        "سبسڈی",
        "A subsidy or relief that lowers your bill.",
        "سبسڈی یا رعایت جو آپ کا بل کم کرتی ہے۔",
    ),
    "other": (
        "دیگر چارج",
        "Another charge printed on your bill. Its exact name is on the paper bill.",
        "بل پر درج کوئی اور چارج۔ اس کا اصل نام کاغذی بل پر دیکھیں۔",
    ),
    # taxes
    "gst": (
        "سیلز ٹیکس",
        "General sales tax charged on your electricity charges.",
        "بجلی کے چارجز پر لگنے والا جنرل سیلز ٹیکس۔",
    ),
    "electricity_duty": (
        "بجلی ڈیوٹی",
        "A provincial duty on electricity, charged as a share of your energy cost.",
        "بجلی پر صوبائی ڈیوٹی، جو بجلی کی لاگت کے ایک حصے کے طور پر لگتی ہے۔",
    ),
    "income_tax": (
        "انکم ٹیکس",
        "Advance income tax collected through the bill. Whether it applies depends on the bill amount and "
        "on tax-filer status.",
        "بل کے ذریعے وصول کیا جانے والا ایڈوانس انکم ٹیکس۔ یہ بل کی رقم اور ٹیکس فائلر ہونے پر منحصر ہے۔",
    ),
    "municipal_tax": (
        "میونسپل ٹیکس",
        "A local-government tax collected through the bill.",
        "مقامی حکومت کا ٹیکس جو بل کے ذریعے وصول کیا جاتا ہے۔",
    ),
    "other_tax": (
        "دیگر ٹیکس",
        "Another tax or duty printed on your bill. Its exact name is on the paper bill.",
        "بل پر درج کوئی اور ٹیکس یا ڈیوٹی۔ اس کا اصل نام کاغذی بل پر دیکھیں۔",
    ),
}

# One-line versions for the tap-to-explain rows: (English, Urdu). Same facts as above, fewer words.
SHORT: dict[str, tuple[str, str]] = {
    "energy": ("The units you used, at your tariff's rates.", "استعمال شدہ یونٹس کی قیمت، آپ کے ٹیرف کے مطابق۔"),
    "fixed": ("Monthly charge for your connection, however little you use.", "کنکشن کا ماہانہ مقررہ چارج۔"),
    "fpa": ("Fuel cost change from an earlier month. Can go up or down.",
            "پچھلے مہینے کی ایندھن لاگت کا فرق۔ کم یا زیادہ ہو سکتا ہے۔"),
    "quarterly_adjustment": ("NEPRA's quarterly cost correction. Can go up or down.",
                             "نیپرا کی سہ ماہی ایڈجسٹمنٹ۔ کم یا زیادہ ہو سکتی ہے۔"),
    "surcharge": ("Extra per-unit charge set by the government.", "حکومت کا فی یونٹ اضافی چارج۔"),
    "meter_rent": ("Monthly rent for the meter.", "میٹر کا ماہانہ کرایہ۔"),
    "subsidy": ("Relief that lowers your bill.", "رعایت جو بل کم کرتی ہے۔"),
    "other": ("Another charge. Its name is on the paper bill.", "کوئی اور چارج۔ نام کاغذی بل پر دیکھیں۔"),
    "gst": ("Sales tax on your electricity charges.", "بجلی کے چارجز پر سیلز ٹیکس۔"),
    "electricity_duty": ("Provincial duty, a share of your energy cost.", "بجلی پر صوبائی ڈیوٹی۔"),
    "income_tax": ("Advance income tax. Depends on your filer status.", "ایڈوانس انکم ٹیکس۔ فائلر ہونے پر منحصر۔"),
    "municipal_tax": ("Local government tax.", "مقامی حکومت کا ٹیکس۔"),
    "other_tax": ("Another tax. Its name is on the paper bill.", "کوئی اور ٹیکس۔ نام کاغذی بل پر دیکھیں۔"),
}


def explain_short(line_type: str, amount: float | None = None) -> dict[str, str]:
    """One-line English and Urdu explanation; credits say so in two words."""
    en, ur = SHORT.get(line_type, SHORT["other_tax" if line_type.endswith("tax") else "other"])
    if amount is not None and amount < 0:
        en, ur = f"Credit: lowers your bill. {en}", f"کٹوتی: بل کم کرتی ہے۔ {ur}"
    return {"en": en, "ur": ur, "ur_label": EXPLANATIONS.get(line_type, EXPLANATIONS["other"])[0]}


CREDIT_EN = "This month it is a credit, so it lowers your bill."
CREDIT_UR = "اس ماہ یہ کٹوتی ہے، اس لیے آپ کا بل کم ہوتا ہے۔"


def explain(line_type: str, amount: float | None = None) -> dict[str, str]:
    """English and Urdu label + explanation for a charge or tax line type."""
    ur_label, en, ur = EXPLANATIONS.get(line_type, EXPLANATIONS["other"])
    if amount is not None and amount < 0:
        en, ur = f"{en} {CREDIT_EN}", f"{ur} {CREDIT_UR}"
    return {"ur_label": ur_label, "en": en, "ur": ur}


def row_speech(line_type: str, lang: str, credit: bool = False, label: str | None = None) -> str:
    """What the listen button on a tap-to-explain row says: the line's name, then its one-line explanation.

    No amount, so the same words (and the same ready-made clip, see voice.py) serve every bill."""
    short = explain_short(line_type, -1 if credit else None)
    if lang.startswith("ur"):
        return f"{short['ur_label']}۔ {short['ur']}"
    return f"{label or line_type.replace('_', ' ').capitalize()}. {short['en']}"
