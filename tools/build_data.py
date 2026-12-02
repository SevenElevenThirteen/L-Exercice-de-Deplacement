"""Build unified Conjugation DB and full 7,036-verb Lexicon DB for the French Verb Conjugation Trainer.

Reads:
  - verbs/source/conjugations-fr.xml        (146 Verbiste conjugation templates)
  - verbs/source/verbs-fr.xml               (Verbiste verb -> template + English gloss)
  - verbs/source/pedagogical_supplement.json (Chinese glosses, cleaned English glosses, frequency bands, pronominal flags)
  - tools/lexicon_source.py                 (Core patterns, morphological families, curated lemmas)

Outputs:
  - app/data/conjugation_db.js              (6 Moods, 25 Tenses, 51 Conjugation Patterns, all 146 Templates)
  - app/data/lexicon_db.js                  (133 Verb Families, all 7,036 unified A1-C2 Verb Lemmas)
  - verbs/verbs-fr-metadata.csv             (Tabular reference export of all 7,012 base verbs)

Usage:
  python tools/build_data.py
"""

from __future__ import annotations

import csv
import json
import sys
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))

from lexicon_source import PATTERNS_SPEC  # noqa: E402

SRC_DIR = ROOT / "verbs" / "source"
VERBS_DIR = ROOT / "verbs"
OUT_DIR = ROOT / "app" / "data"
SUPP_JSON = SRC_DIR / "pedagogical_supplement.json"
META_CSV = VERBS_DIR / "verbs-fr-metadata.csv"

VOWELS = set("aeiouyâàäéèêëîïôöûùüœæ")

MISSING_VERBS = {
    "refaire": {"template": "f:aire", "aspirate_h": False, "en": "redo; remake"},
}

MOODS = [
    {"id": "indicatif", "name": "Indicatif", "zh": "直陈式", "personal": True},
    {"id": "conditionnel", "name": "Conditionnel", "zh": "条件式", "personal": True},
    {"id": "subjonctif", "name": "Subjonctif", "zh": "虚拟式", "personal": True},
    {"id": "imperatif", "name": "Impératif", "zh": "命令式", "personal": True},
    {"id": "periphrase", "name": "Périphrases", "zh": "近将来 / 近过去", "personal": True},
    {"id": "impersonnel", "name": "Modes impersonnels", "zh": "非人称语式（不定式·分词·副动词）", "personal": False},
]

TENSES = [
    # ---- Indicatif (8) ----
    {"id": "present", "mood": "indicatif", "name": "Présent", "zh": "直陈式现在时", "stage": 1, "personal": True, "compound": False, "persons": [0, 1, 2, 3, 4, 5], "formula": "现在时词干 + 现在时词尾"},
    {"id": "passe_compose", "mood": "indicatif", "name": "Passé composé", "zh": "复合过去时", "stage": 1, "personal": True, "compound": True, "aux_tense": "present", "persons": [0, 1, 2, 3, 4, 5], "formula": "avoir / être (现在时) + 过去分词"},
    {"id": "imparfait", "mood": "indicatif", "name": "Imparfait", "zh": "未完成过去时", "stage": 1, "personal": True, "compound": False, "persons": [0, 1, 2, 3, 4, 5], "formula": "nous 现在时词干 + -ais, -ais, -ait, -ions, -iez, -aient"},
    {"id": "plus_que_parfait", "mood": "indicatif", "name": "Plus-que-parfait", "zh": "愈过去时", "stage": 3, "personal": True, "compound": True, "aux_tense": "imparfait", "persons": [0, 1, 2, 3, 4, 5], "formula": "avoir / être (未完成过去时) + 过去分词"},
    {"id": "passe_simple", "mood": "indicatif", "name": "Passé simple", "zh": "简单过去时", "stage": 3, "personal": True, "compound": False, "persons": [0, 1, 2, 3, 4, 5], "formula": "文学历史过去时词干 + 专属词尾"},
    {"id": "passe_anterieur", "mood": "indicatif", "name": "Passé antérieur", "zh": "先过去时", "stage": 4, "personal": True, "compound": True, "aux_tense": "passe_simple", "persons": [0, 1, 2, 3, 4, 5], "formula": "avoir / être (简单过去时) + 过去分词"},
    {"id": "futur", "mood": "indicatif", "name": "Futur simple", "zh": "简单将来时", "stage": 1, "personal": True, "compound": False, "persons": [0, 1, 2, 3, 4, 5], "formula": "将来时词干 + -ai, -as, -a, -ons, -ez, -ont"},
    {"id": "futur_anterieur", "mood": "indicatif", "name": "Futur antérieur", "zh": "先将来时", "stage": 3, "personal": True, "compound": True, "aux_tense": "futur", "persons": [0, 1, 2, 3, 4, 5], "formula": "avoir / être (简单将来时) + 过去分词"},
    # ---- Conditionnel (3) ----
    {"id": "conditionnel", "mood": "conditionnel", "name": "Conditionnel présent", "zh": "条件式现在时", "stage": 2, "personal": True, "compound": False, "persons": [0, 1, 2, 3, 4, 5], "formula": "将来时词干 + 未完成过去时词尾"},
    {"id": "conditionnel_passe", "mood": "conditionnel", "name": "Conditionnel passé (1re forme)", "zh": "条件式过去时", "stage": 3, "personal": True, "compound": True, "aux_tense": "conditionnel", "persons": [0, 1, 2, 3, 4, 5], "formula": "avoir / être (条件式现在时) + 过去分词"},
    {"id": "conditionnel_passe_2", "mood": "conditionnel", "name": "Conditionnel passé (2e forme)", "zh": "条件式过去时（第二式）", "stage": 4, "personal": True, "compound": True, "aux_tense": "subjonctif_imparfait", "persons": [0, 1, 2, 3, 4, 5], "formula": "avoir / être (虚拟式未完成过去时) + 过去分词"},
    # ---- Subjonctif (4) ----
    {"id": "subjonctif", "mood": "subjonctif", "name": "Subjonctif présent", "zh": "虚拟式现在时", "stage": 2, "personal": True, "compound": False, "persons": [0, 1, 2, 3, 4, 5], "formula": "que + 虚拟式词干 + -e, -es, -e, -ions, -iez, -ent"},
    {"id": "subjonctif_passe", "mood": "subjonctif", "name": "Subjonctif passé", "zh": "虚拟式过去时", "stage": 3, "personal": True, "compound": True, "aux_tense": "subjonctif", "persons": [0, 1, 2, 3, 4, 5], "formula": "que + avoir / être (虚拟式现在时) + 过去分词"},
    {"id": "subjonctif_imparfait", "mood": "subjonctif", "name": "Subjonctif imparfait", "zh": "虚拟式未完成过去时", "stage": 4, "personal": True, "compound": False, "persons": [0, 1, 2, 3, 4, 5], "formula": "que + 简单过去时词干 + -sse, -sses, -^t, -ssions..."},
    {"id": "subjonctif_plus_que_parfait", "mood": "subjonctif", "name": "Subjonctif plus-que-parfait", "zh": "虚拟式愈过去时", "stage": 4, "personal": True, "compound": True, "aux_tense": "subjonctif_imparfait", "persons": [0, 1, 2, 3, 4, 5], "formula": "que + avoir / être (虚拟式未完成过去时) + 过去分词"},
    # ---- Impératif (2) ----
    {"id": "imperatif", "mood": "imperatif", "name": "Impératif présent", "zh": "命令式现在时", "stage": 2, "personal": True, "compound": False, "persons": [1, 3, 4], "formula": "仅 tu / nous / vous（无主语代词；第一组 tu 去 -s）"},
    {"id": "imperatif_passe", "mood": "imperatif", "name": "Impératif passé", "zh": "命令式过去时", "stage": 4, "personal": True, "compound": True, "aux_tense": "imperatif", "persons": [1, 3, 4], "formula": "avoir / être (命令式现在时) + 过去分词（代词式无此形式）"},
    # ---- Périphrases temporelles (2) ----
    {"id": "futur_proche", "mood": "periphrase", "name": "Futur proche", "zh": "最近将来时", "stage": 2, "personal": True, "compound": False, "persons": [0, 1, 2, 3, 4, 5], "formula": "aller (现在时) + 不定式"},
    {"id": "passe_recent", "mood": "periphrase", "name": "Passé récent", "zh": "最近过去时", "stage": 2, "personal": True, "compound": False, "persons": [0, 1, 2, 3, 4, 5], "formula": "venir (现在时) + de / d' + 不定式"},
    # ---- Modes impersonnels (6) ----
    {"id": "infinitif_present", "mood": "impersonnel", "name": "Infinitif présent", "zh": "现在不定式", "stage": 4, "personal": False, "compound": False, "persons": [0], "formula": "动词原形（代词式含 se / s'）"},
    {"id": "infinitif_passe", "mood": "impersonnel", "name": "Infinitif passé", "zh": "过去不定式", "stage": 4, "personal": False, "compound": True, "persons": [0], "formula": "avoir / être (不定式) + 过去分词"},
    {"id": "participe_present", "mood": "impersonnel", "name": "Participe présent", "zh": "现在分词", "stage": 3, "personal": False, "compound": False, "persons": [0], "formula": "词干 + -ant（不变性数）"},
    {"id": "participe_passe", "mood": "impersonnel", "name": "Participe passé", "zh": "过去分词", "stage": 2, "personal": False, "compound": False, "persons": [0], "formula": "阳性单数主形式（支持阴复数及复合分词）"},
    {"id": "gerondif_present", "mood": "impersonnel", "name": "Gérondif présent", "zh": "现在副动词", "stage": 3, "personal": False, "compound": False, "persons": [0], "formula": "en + 现在分词"},
    {"id": "gerondif_passe", "mood": "impersonnel", "name": "Gérondif passé", "zh": "过去副动词", "stage": 4, "personal": False, "compound": True, "persons": [0], "formula": "en + ayant / étant + 过去分词"},
]

TENSE_PRESETS = [
    {
        "id": "stage1",
        "name": "第一阶段（基础 4 时态）",
        "desc": "Présent · Passé composé · Imparfait · Futur simple",
        "tenses": ["present", "passe_compose", "imparfait", "futur"],
    },
    {
        "id": "stage2",
        "name": "进阶常用（7 时态）",
        "desc": "基础 4 时态 + 条件式现在 + 虚拟式现在 + 命令式现在",
        "tenses": ["present", "passe_compose", "imparfait", "futur", "conditionnel", "subjonctif", "imperatif"],
    },
    {
        "id": "prd_core",
        "name": "PRD 核心（11 时态）",
        "desc": "含愈过去、先将来、条件过去、虚拟过去、简单过去",
        "tenses": [
            "present", "passe_compose", "imparfait", "plus_que_parfait",
            "futur", "futur_anterieur", "passe_simple",
            "conditionnel", "conditionnel_passe", "subjonctif", "subjonctif_passe",
        ],
    },
    {
        "id": "bescherelle_personal",
        "name": "Bescherelle 全人称时态（17 时态）",
        "desc": "直陈式(8) + 条件式(3) + 虚拟式(4) + 命令式(2)",
        "tenses": [
            "present", "passe_compose", "imparfait", "plus_que_parfait",
            "passe_simple", "passe_anterieur", "futur", "futur_anterieur",
            "conditionnel", "conditionnel_passe", "conditionnel_passe_2",
            "subjonctif", "subjonctif_passe", "subjonctif_imparfait", "subjonctif_plus_que_parfait",
            "imperatif", "imperatif_passe",
        ],
    },
    {
        "id": "all_personal",
        "name": "全部人称时态（19 时态，含近将来/近过去）",
        "desc": "Bescherelle 17 人称时态 + Futur proche + Passé récent",
        "tenses": [t["id"] for t in TENSES if t["personal"]],
    },
    {
        "id": "all_25",
        "name": "法语全语式全时态（全部 25 项）",
        "desc": "包含所有人称时态 + 不定式、现在/过去分词、副动词",
        "tenses": [t["id"] for t in TENSES],
    },
]

XML_SIMPLE_PATHS = {
    "infinitif_present": ("Infinitif", "infinitif-présent"),
    "present": ("Indicatif", "présent"),
    "imparfait": ("Indicatif", "imparfait"),
    "futur": ("Indicatif", "futur-simple"),
    "passe_simple": ("Indicatif", "passé-simple"),
    "conditionnel": ("Conditionnel", "présent"),
    "subjonctif": ("Subjonctif", "présent"),
    "subjonctif_imparfait": ("Subjonctif", "imparfait"),
    "imperatif": ("Imperatif", "imperatif-présent"),
    "participe_present": ("Participe", "participe-présent"),
    "participe_passe": ("Participe", "participe-passé"),
}

EXTRA_PATTERNS = [
    {
        "id": "VETIR",
        "name": "vêtir / revêtir / dévêtir 型（单数保留 t · 过去分词 -u）",
        "group": "g3",
        "difficulty": 3,
        "rule": "单数保留词根 t（je vêts, tu vêts, il vêt），复数不加 -iss-（nous vêtons, vous vêtez, ils vêtent）；过去分词 vêtu。",
        "core": "vêtir",
    },
    {
        "id": "FAILLIR_ECHOIR",
        "name": "faillir / échoir / déchoir / choir 型（古典与半缺省变化）",
        "group": "g3",
        "difficulty": 3,
        "rule": "多用于复合过去时、简单过去时或第三人称：过去分词分别为 failli / échu / déchu / chu（如 j'ai failli, le délai est échu）。",
        "core": "faillir",
    },
    {
        "id": "DEFECTIF_LITTERAIRE",
        "name": "gésir / ouïr / braire / bruire 型（书面与古雅缺省动词）",
        "group": "g3",
        "difficulty": 3,
        "rule": "仅保留部分时态或第三人称形式的书面/历史缺省动词（如 ci-gît, il brait, il bruit, ouï, il appert）。",
        "core": "gésir",
    },
]

EXTRA_TEMPLATE_TO_PATTERN = {
    "s:écher": "E_ACUTE_GRAVE",
    "ali:éner": "E_ACUTE_GRAVE",
    "imp:étrer": "E_ACUTE_GRAVE",
    "rév:éler": "E_ACUTE_GRAVE",
    "l:éguer": "E_ACUTE_GRAVE",
    "cél:ébrer": "E_ACUTE_GRAVE",
    "l:éser": "E_ACUTE_GRAVE",
    "diss:équer": "E_ACUTE_GRAVE",
    "int:égrer": "E_ACUTE_GRAVE",
    "cr:émer": "E_ACUTE_GRAVE",
    "r:égler": "E_ACUTE_GRAVE",
    "r:égner": "E_ACUTE_GRAVE",
    "rec:éper": "E_ACUTE_GRAVE",
    "héb:éter": "E_ACUTE_GRAVE",
    "enfi:évrer": "E_ACUTE_GRAVE",
    "ex:écrer": "E_ACUTE_GRAVE",
    "s:emer": "E_GRAVE",
    "dép:ecer": "E_GRAVE",
    "s:evrer": "E_GRAVE",
    "rec:eper": "E_GRAVE",
    "harc:eler": "E_GRAVE",
    "grasse:yer": "YER",
    "référenci:er": "ER_STD",
    "grêl:er": "ER_STD",
    "brumass:er": "ER_STD",
    "nei:ger": "GER",
    "fl:eurir": "IR2",
    "amu:ïr": "IR2",
    "chauv:ir": "IR2",
    "adv:enir": "VENIR_TENIR",
    "saill:ir": "OUVRIR_CUEILLIR",
    "ass:oir": "ASSEOIR",
    "s:eoir": "ASSEOIR",
    "surs:eoir": "ASSEOIR",
    "surs:oir": "ASSEOIR",
    "p:aître": "CONNAITRE_NAITRE",
    "recr:oître": "CONNAITRE_NAITRE",
    "par:aître": "CONNAITRE_NAITRE",
    "éclo:re": "CONCLURE_CLORE",
    "forclo:re": "CONCLURE_CLORE",
    "oi:ndre": "INDRE",
    "poi:ndre": "INDRE",
    "circonc:ire": "RIRE_SUFFIRE",
    "fri:re": "RIRE_SUFFIRE",
    "fou:tre": "RENDRE_BATTRE_ROMPRE",
    "s:ourdre": "RENDRE_BATTRE_ROMPRE",
    "vêt:ir": "VETIR",
    "fa:illir": "FAILLIR_ECHOIR",
    "éch:oir": "FAILLIR_ECHOIR",
    "déch:oir": "FAILLIR_ECHOIR",
    "ch:oir": "FAILLIR_ECHOIR",
    "g:ésir": "DEFECTIF_LITTERAIRE",
    "o:uïr": "DEFECTIF_LITTERAIRE",
    "bra:ire": "DEFECTIF_LITTERAIRE",
    "brui:re": "DEFECTIF_LITTERAIRE",
    "cha:loir": "DEFECTIF_LITTERAIRE",
    "app:aroir": "DEFECTIF_LITTERAIRE",
}

ETRE_NON_PRONOMINAL = {
    "aller",
    "venir", "revenir", "devenir", "redevenir", "parvenir", "intervenir", "survenir", "advenir",
    "arriver",
    "partir", "repartir",
    "entrer", "rentrer",
    "sortir", "ressortir",
    "monter", "remonter",
    "descendre", "redescendre",
    "tomber", "retomber",
    "rester",
    "retourner",
    "naître", "renaître",
    "mourir", "décéder",
    "échoir", "éclore", "choir",
}

IMPERSONAL_SG = {
    "falloir", "neiger", "bruiner", "grêler", "venter", "tonner",
    "neigeoter", "pleuviner", "pleuvoter", "pluviner", "chaloir", "apparoir",
    "bruinasser", "crachiner", "dracher", "verglacer",
}

IMPERSONAL_3 = {
    "pleuvoir", "advenir", "incomber", "échoir", "sourdre", "poindre",
    "braire", "bruire", "seoir", "messeoir",
}

PRONOMINAL_PP_INVARIABLE = {
    "arroger", "complaire", "déplaire", "plaire", "entredire", "entre-nuire",
    "mentir", "nuire", "parler", "rappeler", "ressembler", "rire", "sourire",
    "succéder", "suffire", "survivre", "téléphoner",
}

LEVEL_RANK = {"A1": 1, "A2": 2, "B1": 3, "B2": 4, "C1": 5, "C2": 6}


def p_forms(p_elem: ET.Element) -> list[str]:
    return [i.text or "" for i in p_elem.findall("i")]


def load_xml_templates() -> dict[str, dict]:
    tree = ET.parse(SRC_DIR / "conjugations-fr.xml")
    templates = {}
    for tmpl in tree.getroot().findall("template"):
        name = tmpl.get("name")
        ending = name.split(":", 1)[1]
        entry = {"ending": ending}
        for key, (mood_tag, tense_tag) in XML_SIMPLE_PATHS.items():
            node = tmpl.find(mood_tag).find(tense_tag)
            entry[key] = [p_forms(p) for p in node.findall("p")]
        templates[name] = entry
    return templates


def load_xml_verbs() -> dict[str, dict]:
    tree = ET.parse(SRC_DIR / "verbs-fr.xml")
    res = {}
    for v in tree.getroot().findall("v"):
        inf = v.findtext("i")
        res[inf] = {
            "template": v.findtext("t"),
            "aspirate_h": v.find("aspirate-h") is not None,
            "en": (v.findtext("en") or "").strip(),
        }
    res.update(MISSING_VERBS)
    return res


def parse_lemma(raw_lemma: str, opts_raw):
    pronominal = False
    base = raw_lemma
    if raw_lemma.startswith("se "):
        pronominal = True
        base = raw_lemma[3:]
    elif raw_lemma.startswith("s'"):
        pronominal = True
        base = raw_lemma[2:]

    opts = {}
    if isinstance(opts_raw, str):
        opts["aux"] = opts_raw
    elif isinstance(opts_raw, dict):
        opts = dict(opts_raw)

    aux = opts.get("aux", "être" if pronominal else "avoir")
    pp_agree = opts.get("pp_agree", aux == "être")
    impersonal = opts.get("impersonal", None)
    return base, pronominal, aux, pp_agree, impersonal


def starts_vowel(word: str, aspirate_h: bool = False) -> bool:
    if not word:
        return False
    ch = word[0].lower()
    if ch == "h":
        return not aspirate_h
    return ch in VOWELS


def refl_prefix(person: int, next_word: str, aspirate_h: bool = False) -> str:
    vowel = starts_vowel(next_word, aspirate_h)
    if person == 0:
        return "m'" if vowel else "me "
    if person == 1:
        return "t'" if vowel else "te "
    if person in (2, 5):
        return "s'" if vowel else "se "
    if person == 3:
        return "nous "
    if person == 4:
        return "vous "
    raise ValueError(person)


IMP_REFL_SUFFIX = {1: "-toi", 3: "-nous", 4: "-vous"}


def conjugate_verb_reference(verb_obj: dict, templates: dict[str, dict]) -> dict[str, list[list[str]]]:
    """Reference Python implementation of all 25 tenses (mirrors app/js/conjugator.js)."""
    tname = verb_obj["template"]
    tmpl = templates[tname]
    base = verb_obj["base"]
    ending = tmpl["ending"]
    assert base.endswith(ending), (base, tname)
    stem = base[: len(base) - len(ending)]
    asp_h = verb_obj["aspirateH"]
    pron = verb_obj["pronominal"]
    aux_name = verb_obj["aux"]
    pp_agree = verb_obj["ppAgree"]
    impersonal = verb_obj["impersonal"]

    allowed_persons = {0, 1, 2, 3, 4, 5}
    if impersonal == "sg":
        allowed_persons = {2}
    elif impersonal == "3":
        allowed_persons = {2, 5}

    def build_raw_simple(key: str) -> list[list[str]]:
        return [[stem + s for s in slot] for slot in tmpl[key]]

    aux_tmpl = templates[":être" if aux_name == "être" else ":avoir"]
    pp_slots = build_raw_simple("participe_passe")
    has_pp = len(pp_slots) > 0 and len(pp_slots[0]) > 0

    def pp_variants_for_person(person: int) -> list[str]:
        if not has_pp:
            return []
        ms = pp_slots[0][0]
        if not pp_agree:
            return [ms]
        mp = (pp_slots[1] if len(pp_slots) > 1 and pp_slots[1] else pp_slots[0])[0]
        fs = (pp_slots[2] if len(pp_slots) > 2 and pp_slots[2] else pp_slots[0])[0]
        fp = (pp_slots[3] if len(pp_slots) > 3 and pp_slots[3] else (pp_slots[1] if len(pp_slots) > 1 and pp_slots[1] else pp_slots[0]))[0]
        if person < 3:
            out_p = [ms, fs]
        elif person == 4:
            out_p = [mp, fp, ms, fs] if not impersonal else [ms]
        else:
            out_p = [mp, fp]
        seen_p = []
        for x in out_p:
            if x not in seen_p:
                seen_p.append(x)
        return seen_p

    out: dict[str, list[list[str]]] = {}

    for key in ("present", "imparfait", "futur", "passe_simple", "conditionnel", "subjonctif", "subjonctif_imparfait"):
        raw = build_raw_simple(key)
        tense_rows = []
        for p in range(6):
            if p not in allowed_persons or not raw[p]:
                tense_rows.append([])
                continue
            tense_rows.append([(refl_prefix(p, f, asp_h) + f) if pron else f for f in raw[p]])
        out[key] = tense_rows

    compound_6 = [
        ("passe_compose", "present"),
        ("plus_que_parfait", "imparfait"),
        ("passe_anterieur", "passe_simple"),
        ("futur_anterieur", "futur"),
        ("conditionnel_passe", "conditionnel"),
        ("conditionnel_passe_2", "subjonctif_imparfait"),
        ("subjonctif_passe", "subjonctif"),
        ("subjonctif_plus_que_parfait", "subjonctif_imparfait"),
    ]
    for target_key, aux_key in compound_6:
        if not has_pp:
            out[target_key] = [[] for _ in range(6)]
            continue
        aux_rows = aux_tmpl[aux_key]
        tense_rows = []
        for p in range(6):
            if p not in allowed_persons or not aux_rows[p]:
                tense_rows.append([])
                continue
            pps = pp_variants_for_person(p)
            forms = []
            for a in aux_rows[p]:
                pref = refl_prefix(p, a, False) if pron else ""
                for pp_form in pps:
                    forms.append(f"{pref}{a} {pp_form}")
            tense_rows.append(forms)
        out[target_key] = tense_rows

    imp_raw = build_raw_simple("imperatif")
    imp_rows = [[] for _ in range(6)]
    if not impersonal:
        for slot_idx, p in enumerate((1, 3, 4)):
            if slot_idx < len(imp_raw) and imp_raw[slot_idx]:
                imp_rows[p] = [(f + IMP_REFL_SUFFIX[p]) if pron else f for f in imp_raw[slot_idx]]
    out["imperatif"] = imp_rows

    imp_passe_rows = [[] for _ in range(6)]
    if has_pp and not pron and not impersonal:
        aux_imp = aux_tmpl["imperatif"]
        for slot_idx, p in enumerate((1, 3, 4)):
            if slot_idx < len(aux_imp) and aux_imp[slot_idx]:
                pps = pp_variants_for_person(p)
                imp_passe_rows[p] = [f"{a} {pp_form}" for a in aux_imp[slot_idx] for pp_form in pps]
    out["imperatif_passe"] = imp_passe_rows

    aller_pres = templates[":aller"]["present"]
    venir_pres = ["viens", "viens", "vient", "venons", "venez", "viennent"]
    fp_rows, pr_rows = [], []
    for p in range(6):
        if p not in allowed_persons:
            fp_rows.append([])
            pr_rows.append([])
            continue
        aller_f = aller_pres[p][0]
        venir_f = venir_pres[p]
        if pron:
            inf_pron = refl_prefix(p, base, asp_h) + base
            fp_rows.append([f"{aller_f} {inf_pron}"])
            pr_rows.append([f"{venir_f} de {inf_pron}"])
        else:
            fp_rows.append([f"{aller_f} {base}"])
            prep = "d'" if starts_vowel(base, asp_h) else "de "
            pr_rows.append([f"{venir_f} {prep}{base}"])
    out["futur_proche"] = fp_rows
    out["passe_recent"] = pr_rows

    inf_pres_str = (("s'" if starts_vowel(base, asp_h) else "se ") + base) if pron else base
    out["infinitif_present"] = [[inf_pres_str]]

    if has_pp:
        pps_inf = pp_variants_for_person(0) if not pp_agree else []
        if pp_agree:
            for cand in [pp_slots[0][0]] + [s[0] for s in pp_slots[1:] if s]:
                if cand not in pps_inf:
                    pps_inf.append(cand)
        if pron:
            out["infinitif_passe"] = [[f"s'être {pp_f}" for pp_f in pps_inf]]
        else:
            aux_inf = "être" if aux_name == "être" else "avoir"
            out["infinitif_passe"] = [[f"{aux_inf} {pp_f}" for pp_f in pps_inf]]
    else:
        out["infinitif_passe"] = [[]]

    ppr_raw = build_raw_simple("participe_present")
    if ppr_raw and ppr_raw[0]:
        ppr_forms = [(("s'" if starts_vowel(f, asp_h) else "se ") + f) if pron else f for f in ppr_raw[0]]
        out["participe_present"] = [ppr_forms]
        out["gerondif_present"] = [[f"en {f}" for f in ppr_forms] if not impersonal else []]
    else:
        out["participe_present"] = [[]]
        out["gerondif_present"] = [[]]

    if has_pp:
        all_pp = []
        for slot in pp_slots:
            for item in slot:
                if item not in all_pp:
                    all_pp.append(item)
        out["participe_passe"] = [all_pp]
        if not impersonal:
            pps_ger = all_pp if pp_agree else [pp_slots[0][0]]
            if pron:
                out["gerondif_passe"] = [[f"en s'étant {pp_f}" for pp_f in pps_ger]]
            else:
                aux_ppr = "étant" if aux_name == "être" else "ayant"
                out["gerondif_passe"] = [[f"en {aux_ppr} {pp_f}" for pp_f in pps_ger]]
        else:
            out["gerondif_passe"] = [[]]
    else:
        out["participe_passe"] = [[]]
        out["gerondif_passe"] = [[]]

    return out


def assign_family(base: str, tname: str, pid: str, base_families: dict) -> tuple[str, str, str]:
    """Assign family (id, name, note) for a verb not listed in PATTERNS_SPEC."""
    def bfam(prefix: str) -> tuple[str, str, str]:
        for fid, fobj in base_families.items():
            if fid.startswith(prefix):
                return fid, fobj["name"], fobj["note"]
        raise KeyError(prefix)

    if pid == "VENIR_TENIR":
        return bfam("VENIR_TENIR:1:" if base.endswith("venir") else "VENIR_TENIR:2:")
    if pid in ("PRENDRE", "METTRE", "FAIRE", "VOIR", "RECEVOIR", "ENVOYER", "COURIR", "ACQUERIR", "DIRE", "LIRE", "ECRIRE", "VAINCRE", "MOUVOIR", "VALOIR", "ASSEOIR"):
        return bfam(f"{pid}:1:")
    if pid == "CONDUIRE":
        idx = 2 if (base.endswith("struire") or base.endswith("cuire")) else (3 if tname in ("nui:re", "lu:ire") else 1)
        return bfam(f"CONDUIRE:{idx}:")
    if pid == "INDRE":
        idx = 2 if base.endswith("aindre") else (3 if base.endswith("oindre") else 1)
        return bfam(f"INDRE:{idx}:")
    if pid == "PARTIR_DORMIR":
        idx = (
            2 if base.endswith("dormir")
            else 4 if base.endswith("servir")
            else 1 if base.endswith(("partir", "sortir"))
            else 3
        )
        return bfam(f"PARTIR_DORMIR:{idx}:")
    if pid == "OUVRIR_CUEILLIR":
        idx = 2 if tname in ("cueill:ir", "assaill:ir", "saill:ir") else 1
        return bfam(f"OUVRIR_CUEILLIR:{idx}:")
    if pid == "RENDRE_BATTRE_ROMPRE":
        idx = (
            3 if tname == "bat:tre"
            else 4 if tname == "rom:pre"
            else 1 if base.endswith("tendre")
            else 2
        )
        return bfam(f"RENDRE_BATTRE_ROMPRE:{idx}:")
    if pid == "ER_STD":
        if base.endswith("porter"):
            return bfam("ER_STD:2:")
        if base.endswith("poser"):
            return bfam("ER_STD:3:")
        if base.endswith("donner"):
            return bfam("ER_STD:4:")
        if base.endswith("garder"):
            return bfam("ER_STD:5:")
        if base.endswith(("trouver", "chercher")):
            return bfam("ER_STD:6:")
        if base.endswith(("penser", "passer")):
            return bfam("ER_STD:7:")
        if base.endswith("montrer"):
            return bfam("ER_STD:8:")
        if base.endswith("tourner"):
            return bfam("ER_STD:9:")
        if base.endswith("iser"):
            return "ER_STD:iser", "-iser 派生家族（现代使动/化）", "以 -iser 结尾的高产第一组动词"
        if base.endswith("ifier"):
            return "ER_STD:ifier", "-ifier 派生家族（使成为）", "以 -ifier 结尾的使动第一组动词（nous -iions）"
        if base.endswith("ier"):
            return "ER_STD:ier", "-ier 元音词干家族（nous -iions）", "词干以 -i 结尾，未完成过去时与虚拟式复数双写 ii"
        if base.endswith(("uer", "ouer")) and not base.endswith(("quer", "guer")):
            return "ER_STD:uer_ouer", "-uer / -ouer 元音词干家族", "词干以元音 -u/-ou 结尾，单数词尾 -e 不发音"
        if base.endswith("éer"):
            return "ER_STD:eer", "-éer 双元音词干家族（过去分词 -éé）", "词干以 -é 结尾，阴性过去分词出现三连音符 -éée"
        if base.endswith(("onner", "oter", "iller", "ailler", "ouiller")):
            return "ER_STD:freq", "-onner / -oter / -iller 反复与指小家族", "常见反复体、指小体与拟声派生第一组动词"
        norm_ch = {"É": "E", "È": "E", "Ê": "E", "À": "A", "Â": "A", "Î": "I", "Ô": "O", "Œ": "O", "Û": "U"}.get(base[0].upper(), base[0].upper())
        return f"ER_STD:{norm_ch}", f"第一组标准规则（{norm_ch} 组）", f"首字母 {norm_ch} 的标准第一组 -er 动词"
    if pid == "IR2":
        if base.endswith("agir"):
            return bfam("IR2:2:")
        return "IR2:finir_ext", "第二组 -ir 规则家族（-issons 通用组）", "遵循标准 -issons 扩展词缀的第二组动词"
    if pid == "GER":
        return "GER:manger_ext", "-ger 规则家族（g → ge 通用组）", "a/o 前加 e 保持软音 [ʒ] 的第一组动词"
    if pid == "CER":
        if base.endswith("placer"):
            return bfam("CER:2:")
        return "CER:placer_ext", "-cer 规则家族（c → ç 通用组）", "a/o 前变软音符 ç 的第一组动词"
    if pid == "YER":
        if base.endswith("ayer"):
            return bfam("YER:1:")
        if base.endswith("eyer"):
            return "YER:grasseyer", "-eyer 家族（词干保留 y）", "-eyer 结尾动词在静音词尾前保留 y 不变 i"
        return bfam("YER:2:")
    if pid == "APPELER_JETER":
        return bfam("APPELER_JETER:1:" if base.endswith("eler") else "APPELER_JETER:2:")
    if pid == "E_GRAVE":
        if base.endswith("lever"):
            return bfam("E_GRAVE:2:")
        if base.endswith("mener"):
            return bfam("E_GRAVE:3:")
        return "E_GRAVE:peler_semer", "词干静音 e → è 家族（peler / semer / harceler）", "静音词尾及将来时前倒数第二音节 e 变开音 è"
    if pid == "E_ACUTE_GRAVE":
        if base.endswith("céder"):
            return bfam("E_ACUTE_GRAVE:3:")
        return "E_ACUTE_GRAVE:secher_celebrer", "词干闭音 é → è 家族（sécher / célébrer / régler）", "现在时静音词尾前 é 变 è，将来时/条件式保留 é"
    if pid == "VETIR":
        return "VETIR:1:vêtir", "vêtir / revêtir 家族", "穿衣与披覆词根 -vêt- 家族"
    if pid == "FAILLIR_ECHOIR":
        return "FAILLIR_ECHOIR:1:faillir", "faillir / échoir / déchoir 家族", "古典与半缺省第三组动词家族"
    if pid == "DEFECTIF_LITTERAIRE":
        return "DEFECTIF_LITTERAIRE:1:gésir", "gésir / ouïr / braire 缺省动词家族", "书面语与成语中保留的缺省动词"

    return bfam(f"{pid}:1:")


def build():
    supp = json.loads(SUPP_JSON.read_text(encoding="utf-8"))
    zh_by_base: dict[str, str] = supp["zh"]
    en_by_base: dict[str, str] = supp["en"]
    band_by_base: dict[str, int] = supp["band"]
    refl_only_bases: set[str] = set(supp["refl_only"])
    can_pron_bases: set[str] = set(supp["can_pronominal"])

    all_templates = load_xml_templates()
    verbs_xml = load_xml_verbs()

    pattern_by_id = {}
    tmpl_to_pat = {}
    spec_by_base = {}
    base_families = {}

    for pat in PATTERNS_SPEC:
        pid = pat["id"]
        pattern_by_id[pid] = {
            "id": pid,
            "name": pat["name"],
            "group": pat["group"],
            "difficulty": pat["difficulty"],
            "rule": pat["rule"],
            "core": pat["families"][0][2][0][0],
            "families": [],
        }
        for fam_idx, (fam_name, fam_note, entries) in enumerate(pat["families"]):
            core_lemma = entries[0][0]
            fid = f"{pid}:{fam_idx + 1}:{core_lemma}"
            base_families[fid] = {
                "id": fid,
                "name": fam_name,
                "note": fam_note,
                "pattern": pid,
                "core": core_lemma,
                "members": [],
            }
            for idx, entry in enumerate(entries):
                lemma, zh, level = entry[0], entry[1], entry[2]
                opts_raw = entry[3] if len(entry) > 3 else None
                base, pron, aux, pp_agree, impers = parse_lemma(lemma, opts_raw)
                tname = verbs_xml[base]["template"]
                if tname != "d:ire":
                    tmpl_to_pat[tname] = pid
                spec_by_base.setdefault(base, []).append({
                    "lemma": lemma,
                    "base": base,
                    "pronominal": pron,
                    "zh": zh,
                    "level": level,
                    "pattern": pid,
                    "family": fid,
                    "family_name": fam_name,
                    "core": idx == 0,
                    "aux": aux,
                    "pp_agree": pp_agree,
                    "impersonal": impers,
                })

    for epat in EXTRA_PATTERNS:
        pattern_by_id[epat["id"]] = dict(epat, families=[])

    tmpl_to_pat.update(EXTRA_TEMPLATE_TO_PATTERN)
    tmpl_to_pat["d:ire"] = "DIRE"

    families_all = dict(base_families)
    verbs_out = []
    csv_rows = []

    def build_verb_obj(
        *,
        lemma: str,
        base: str,
        zh: str,
        en: str,
        level: str,
        pid: str,
        fid: str,
        group: str,
        difficulty: int,
        is_core: bool,
        pronominal: bool,
        aux: str,
        pp_agree: bool,
        impersonal: str | None,
        tname: str,
        asp_h: bool,
        pp0: str,
    ) -> dict:
        v_obj = {
            "verb": lemma,
            "base": base,
            "pronominal": pronominal,
            "zh": zh,
            "en": en,
            "level": level,
            "pattern": pid,
            "family": fid,
            "group": group,
            "difficulty": difficulty,
            "core": is_core,
            "aux": aux,
            "ppAgree": pp_agree,
            "template": tname,
            "aspirateH": asp_h,
            "elide": starts_vowel(base, asp_h),
            "impersonal": impersonal,
            "participle": pp0,
        }
        conj = conjugate_verb_reference(v_obj, all_templates)
        assert len(conj) == len(TENSES), lemma
        return v_obj

    for base in sorted(verbs_xml.keys()):
        vxml = verbs_xml[base]
        tname = vxml["template"]
        asp_h = vxml["aspirate_h"]
        tmpl = all_templates[tname]
        ending = tmpl["ending"]
        stem = base[: len(base) - len(ending)]
        pp0 = (stem + tmpl["participe_passe"][0][0]) if tmpl["participe_passe"][0] else ""
        en_clean = en_by_base.get(base) or (vxml["en"] if vxml["en"].lower() != base.lower() else "")
        band = band_by_base.get(base, 0)
        can_pron = base in can_pron_bases

        if base in spec_by_base:
            c_list = spec_by_base[base]
            non_pron = [c for c in c_list if not c["pronominal"]]
            pron_list = [c for c in c_list if c["pronominal"]]
            primary = non_pron[0] if non_pron else c_list[0]
            if pron_list:
                can_pron = True
            pid = primary["pattern"]
            pat = pattern_by_id[pid]
            refl_zh = pron_list[0]["zh"] if (non_pron and pron_list) else ""

            csv_rows.append({
                "verb": primary["lemma"],
                "base": base,
                "zh": primary["zh"],
                "refl_zh": refl_zh,
                "en": en_clean,
                "level": primary["level"],
                "frequency_band": band,
                "pattern": pid,
                "family": primary["family"],
                "family_name": primary["family_name"],
                "group": pat["group"],
                "difficulty": pat["difficulty"],
                "core": int(primary["core"]),
                "pronominal": int(primary["pronominal"]),
                "can_pronominal": int(can_pron),
                "aux": primary["aux"],
                "pp_agree": int(primary["pp_agree"]),
                "impersonal": primary["impersonal"] or "",
                "aspirate_h": int(asp_h),
                "template": tname,
                "participle": pp0,
            })

            for c_ent in c_list:
                c_pat = pattern_by_id[c_ent["pattern"]]
                c_fid = c_ent["family"]
                v_obj = build_verb_obj(
                    lemma=c_ent["lemma"],
                    base=base,
                    zh=c_ent["zh"],
                    en=en_clean,
                    level=c_ent["level"],
                    pid=c_ent["pattern"],
                    fid=c_fid,
                    group=c_pat["group"],
                    difficulty=c_pat["difficulty"],
                    is_core=c_ent["core"],
                    pronominal=c_ent["pronominal"],
                    aux=c_ent["aux"],
                    pp_agree=c_ent["pp_agree"],
                    impersonal=c_ent["impersonal"],
                    tname=tname,
                    asp_h=asp_h,
                    pp0=pp0,
                )
                verbs_out.append(v_obj)
                families_all[c_fid]["members"].append(c_ent["lemma"])
        else:
            pid = tmpl_to_pat[tname]
            pat = pattern_by_id[pid]
            fid, fname, fnote = assign_family(base, tname, pid, base_families)
            if fid not in families_all:
                families_all[fid] = {
                    "id": fid,
                    "name": fname,
                    "note": fnote,
                    "pattern": pid,
                    "core": "",
                    "members": [],
                }

            pronominal = base in refl_only_bases
            if pronominal:
                pref = "s'" if starts_vowel(base, asp_h) else "se "
                lemma = pref + base
                can_pron = True
                aux = "être"
                pp_agree = base not in PRONOMINAL_PP_INVARIABLE
            else:
                lemma = base
                aux = "être" if base in ETRE_NON_PRONOMINAL else "avoir"
                pp_agree = aux == "être"

            impersonal = "sg" if base in IMPERSONAL_SG else ("3" if base in IMPERSONAL_3 else None)
            level = "A2" if band == 5 else ("B1" if band == 4 else ("B2" if band == 3 else ("C1" if band == 2 else "C2")))
            zh = zh_by_base.get(base, "").strip()
            if not zh:
                raise SystemExit(f"Missing Chinese gloss for verb: {base}")

            csv_rows.append({
                "verb": lemma,
                "base": base,
                "zh": zh,
                "refl_zh": "",
                "en": en_clean,
                "level": level,
                "frequency_band": band,
                "pattern": pid,
                "family": fid,
                "family_name": fname,
                "group": pat["group"],
                "difficulty": pat["difficulty"],
                "core": 0,  # Finalized below after choosing optimal representative core verb per new family
                "pronominal": int(pronominal),
                "can_pronominal": int(can_pron),
                "aux": aux,
                "pp_agree": int(pp_agree),
                "impersonal": impersonal or "",
                "aspirate_h": int(asp_h),
                "template": tname,
                "participle": pp0,
            })

            v_obj = build_verb_obj(
                lemma=lemma,
                base=base,
                zh=zh,
                en=en_clean,
                level=level,
                pid=pid,
                fid=fid,
                group=pat["group"],
                difficulty=pat["difficulty"],
                is_core=False,
                pronominal=pronominal,
                aux=aux,
                pp_agree=pp_agree,
                impersonal=impersonal,
                tname=tname,
                asp_h=asp_h,
                pp0=pp0,
            )
            verbs_out.append(v_obj)
            families_all[fid]["members"].append(lemma)

    # Ensure every new family has an optimal representative core verb (highest CEFR frequency, non-pronominal preferred, shortest)
    verb_by_lemma = {v["verb"]: v for v in verbs_out}
    csv_by_lemma = {r["verb"]: r for r in csv_rows}
    preferred_cores = {
        "VETIR:1:vêtir": "vêtir",
        "FAILLIR_ECHOIR:1:faillir": "faillir",
        "DEFECTIF_LITTERAIRE:1:gésir": "gésir",
    }

    families_out = []
    for fid, fobj in families_all.items():
        if not fobj["members"]:
            continue
        if fid not in base_families:
            if fid in preferred_cores and preferred_cores[fid] in verb_by_lemma:
                chosen_core = preferred_cores[fid]
            else:
                chosen_core = min(
                    fobj["members"],
                    key=lambda m: (
                        LEVEL_RANK[verb_by_lemma[m]["level"]],
                        1 if verb_by_lemma[m]["pronominal"] else 0,
                        len(m),
                        m,
                    ),
                )
            fobj["core"] = chosen_core
            verb_by_lemma[chosen_core]["core"] = True
            if chosen_core in csv_by_lemma:
                csv_by_lemma[chosen_core]["core"] = 1
            # Move core verb to front of members list for consistent display
            fobj["members"].remove(chosen_core)
            fobj["members"].insert(0, chosen_core)
        else:
            # Ensure base_family core verb is at index 0 of members
            c_lemma = fobj["core"]
            if c_lemma in fobj["members"]:
                fobj["members"].remove(c_lemma)
                fobj["members"].insert(0, c_lemma)

        # Verify invariant: exactly 1 core verb per family
        core_cnt = sum(1 for m in fobj["members"] if verb_by_lemma[m]["core"])
        assert core_cnt == 1, f"Family {fid} has {core_cnt} core verbs!"

        pattern_by_id[fobj["pattern"]]["families"].append(fid)
        families_out.append(fobj)

    patterns_out = list(pattern_by_id.values())
    all_sorted_templates = {k: all_templates[k] for k in sorted(all_templates)}

    conjugation_db = {
        "version": "3.0",
        "moods": MOODS,
        "tenses": TENSES,
        "tensePresets": TENSE_PRESETS,
        "patterns": patterns_out,
        "templates": all_sorted_templates,
    }

    lexicon_db = {
        "version": "3.0",
        "levels": ["A1", "A2", "B1", "B2", "C1", "C2"],
        "groups": [
            {"id": "aux", "name": "助动词 (être / avoir)"},
            {"id": "g1", "name": "第一组 (-er)"},
            {"id": "g2", "name": "第二组 (-ir / -issons)"},
            {"id": "g3", "name": "第三组 (不规则动词)"},
        ],
        "difficulties": [
            {"id": 1, "name": "规则动词", "desc": "标准词尾无词干畸变"},
            {"id": 2, "name": "特殊变化", "desc": "正字法微调、重音交替或规律型第三组"},
            {"id": 3, "name": "高度不规则", "desc": "多词干交替、特殊分词或特殊将来/虚拟词干"},
        ],
        "families": families_out,
        "verbs": verbs_out,
    }

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    conj_path = OUT_DIR / "conjugation_db.js"
    lex_path = OUT_DIR / "lexicon_db.js"

    conj_path.write_text(
        "// 由 tools/build_data.py 自动生成，请勿手工修改。\n"
        "// 变位模型与模板数据库（源自 Verbiste / verbecc，GPL-2.0-or-later）\n"
        "window.CONJUGATION_DB = " + json.dumps(conjugation_db, ensure_ascii=False, separators=(",", ":")) + ";\n",
        encoding="utf-8",
    )
    lex_path.write_text(
        "// 由 tools/build_data.py 自动生成，请勿手工修改。\n"
        "// 统一动词家族与全量词汇数据库（7,036 词条，与变位数据库通过 pattern / template 关联）\n"
        "window.LEXICON_DB = " + json.dumps(lexicon_db, ensure_ascii=False, separators=(",", ":")) + ";\n",
        encoding="utf-8",
    )

    # Also keep verbs/verbs-fr-metadata.csv synced (unified schema, no tier column)
    fieldnames = [
        "verb", "base", "zh", "refl_zh", "en", "level", "frequency_band",
        "pattern", "family", "family_name", "group", "difficulty", "core",
        "pronominal", "can_pronominal", "aux", "pp_agree", "impersonal",
        "aspirate_h", "template", "participle",
    ]
    with open(META_CSV, "w", encoding="utf-8", newline="") as cf:
        writer = csv.DictWriter(cf, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(csv_rows)

    print(
        f"Built unified databases successfully:\n"
        f"  - {conj_path.relative_to(ROOT)} ({conj_path.stat().st_size / 1024:.1f} KB): "
        f"{len(MOODS)} moods, {len(TENSES)} tenses, {len(patterns_out)} patterns, {len(all_sorted_templates)} templates\n"
        f"  - {lex_path.relative_to(ROOT)} ({lex_path.stat().st_size / 1024:.1f} KB): "
        f"{len(families_out)} families, {len(verbs_out)} verbs (levels: {dict(Counter(v['level'] for v in verbs_out))})\n"
        f"  - {META_CSV.relative_to(ROOT)} ({META_CSV.stat().st_size / 1024:.1f} KB): {len(csv_rows)} base verbs"
    )


if __name__ == "__main__":
    build()
