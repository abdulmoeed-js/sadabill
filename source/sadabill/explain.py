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

CREDIT_EN = "This month it is a credit, so it lowers your bill."
CREDIT_UR = "اس ماہ یہ کٹوتی ہے، اس لیے آپ کا بل کم ہوتا ہے۔"


def explain(line_type: str, amount: float | None = None) -> dict[str, str]:
    """English and Urdu label + explanation for a charge or tax line type."""
    ur_label, en, ur = EXPLANATIONS.get(line_type, EXPLANATIONS["other"])
    if amount is not None and amount < 0:
        en, ur = f"{en} {CREDIT_EN}", f"{ur} {CREDIT_UR}"
    return {"ur_label": ur_label, "en": en, "ur": ur}
