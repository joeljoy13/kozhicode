"""Centralized Kozhicode language registry.

Editing values here updates parser/highlighter/autocomplete behavior.
"""

KEYWORDS = {
    "PRINT": "parayeda",
    "VAR": "pani",
    "INPUT": "ketto",
    "IF": "aada",
    "ELSE": "allenkil",
    "ELIF": "pinne_aada",
    "END": "vere_onnum_illa",
    "FUNC": "cheyyu",
    "RETURN": "thirichu_kodu",
    "CALL": "poyi_nokku",
    "WHILE": "loop_adi",
    "FOR": "round_adichu",
    "BREAK": "mathi",
    "CONTINUE": "po_da",
    "IMPORT": "eduthu_vaa",
    "CLASS": "sambhavam",
    "TRY": "nokkikko",
    "EXCEPT": "prashnam_vannal",
    "TRUE": "mass_anu",
    "FALSE": "shokam_anu",
    "PASS": "scene_illa",
}

MEME_BUILTINS = {
    "adi_poli": "Prints a fire reaction.",
    "kidilan": "Prints a rocket reaction.",
    "ayyo": "Prints an error-style message.",
    "polikkam": "Clears the output console.",
}

APP_VERSION = "2.0.0"
