"""Build separated Conjugation DB and Lexicon DB for the French Verb Conjugation Trainer.

Reads:
  - verbs/source/conjugations-fr.xml  (Verbiste conjugation templates)
  - verbs/source/verbs-fr.xml         (Verbiste verb -> template + English gloss)
  - tools/lexicon_source.py           (Curated patterns, morphological families, A1-C1 lemmas)

Outputs:
  - app/data/conjugation_db.js        (Moods, 25 Tenses, 48 Conjugation Patterns, Verbiste Templates)
  - app/data/lexicon_db.js            (93 Verb Families, 385 A1-C1 Verb Lemmas)

Usage:
  python tools/build_data.py
"""

from __future__ import annotations

import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))

from lexicon_source import PATTERNS_SPEC  # noqa: E402

SRC_DIR = ROOT / "verbs" / "source"
OUT_DIR = ROOT / "app" / "data"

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


def p_forms(p_elem: ET.Element) -> list[str]:
    """Extract suffix strings from a <p> node.
    Note: <p><i/></p> represents an empty string suffix '', whereas <p/> is defective [].
    """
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
    impersonal = opts.get("impersonal", None)  # None | "sg" | "3"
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

    # Auxiliary raw tables (:avoir / :être have stem "")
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
            out = [ms, fs]
        elif person == 4:
            out = [mp, fp, ms, fs] if not impersonal else [ms]
        else:
            out = [mp, fp]
        # deduplicate preserving order
        seen_p = []
        for x in out:
            if x not in seen_p:
                seen_p.append(x)
        return seen_p

    out: dict[str, list[list[str]]] = {}

    # 1. Six-person simple tenses
    for key in ("present", "imparfait", "futur", "passe_simple", "conditionnel", "subjonctif", "subjonctif_imparfait"):
        raw = build_raw_simple(key)
        tense_rows = []
        for p in range(6):
            if p not in allowed_persons or not raw[p]:
                tense_rows.append([])
                continue
            forms = []
            for f in raw[p]:
                if pron:
                    forms.append(refl_prefix(p, f, asp_h) + f)
                else:
                    forms.append(f)
            tense_rows.append(forms)
        out[key] = tense_rows

    # 2. Six-person compound tenses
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

    # 3. Imperative present (mapped onto 6-person array at indices 1, 3, 4)
    imp_raw = build_raw_simple("imperatif")
    imp_rows = [[] for _ in range(6)]
    if not impersonal:
        for slot_idx, p in enumerate((1, 3, 4)):
            if slot_idx < len(imp_raw) and imp_raw[slot_idx]:
                forms = []
                for f in imp_raw[slot_idx]:
                    if pron:
                        forms.append(f + IMP_REFL_SUFFIX[p])
                    else:
                        forms.append(f)
                imp_rows[p] = forms
    out["imperatif"] = imp_rows

    # 4. Imperative past (indices 1, 3, 4; non-existent for pronominal & impersonal verbs)
    imp_passe_rows = [[] for _ in range(6)]
    if has_pp and not pron and not impersonal:
        aux_imp = aux_tmpl["imperatif"]
        for slot_idx, p in enumerate((1, 3, 4)):
            if slot_idx < len(aux_imp) and aux_imp[slot_idx]:
                pps = pp_variants_for_person(p)
                forms = [f"{a} {pp_form}" for a in aux_imp[slot_idx] for pp_form in pps]
                imp_passe_rows[p] = forms
    out["imperatif_passe"] = imp_passe_rows

    # 5. Periphrastic tenses: Futur proche (aller + inf) & Passé récent (venir de + inf)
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
            # de before me/m'/te/t'/se/s'/nous/vous never elides because they start with m, t, s, n, v!
            pr_rows.append([f"{venir_f} de {inf_pron}"])
        else:
            fp_rows.append([f"{aller_f} {base}"])
            prep = "d'" if starts_vowel(base, asp_h) else "de "
            pr_rows.append([f"{venir_f} {prep}{base}"])
    out["futur_proche"] = fp_rows
    out["passe_recent"] = pr_rows

    # 6. Non-personal forms (1-slot list [forms])
    inf_pres_str = (("s'" if starts_vowel(base, asp_h) else "se ") + base) if pron else base
    out["infinitif_present"] = [[inf_pres_str]]

    if has_pp:
        pps_inf = pp_variants_for_person(0) if not pp_agree else []
        if pp_agree:
            # Accept ms, fs, mp, fp in infinitive past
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
        ppr_forms = [
            (("s'" if starts_vowel(f, asp_h) else "se ") + f) if pron else f
            for f in ppr_raw[0]
        ]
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


def build():
    all_templates = load_xml_templates()
    verbs_xml = load_xml_verbs()

    needed_templates = {":avoir", ":être", ":aller", "t:enir"}
    patterns_out = []
    families_out = []
    verbs_out = []

    for pat in PATTERNS_SPEC:
        pid = pat["id"]
        fam_ids = []
        for fam_idx, (fam_name, fam_note, entries) in enumerate(pat["families"]):
            core_lemma = entries[0][0]
            fid = f"{pid}:{fam_idx + 1}:{core_lemma}"
            fam_ids.append(fid)
            member_lemmas = [e[0] for e in entries]
            families_out.append({
                "id": fid,
                "name": fam_name,
                "note": fam_note,
                "pattern": pid,
                "core": core_lemma,
                "members": member_lemmas,
            })

            for idx, entry in enumerate(entries):
                lemma, zh, level = entry[0], entry[1], entry[2]
                opts_raw = entry[3] if len(entry) > 3 else None
                base, pronominal, aux, pp_agree, impersonal = parse_lemma(lemma, opts_raw)
                info = verbs_xml.get(base)
                if not info:
                    raise SystemExit(f"Base verb not found in XML: {base} (from {lemma})")
                tname = info["template"]
                needed_templates.add(tname)
                asp_h = info["aspirate_h"]
                elide = starts_vowel(base, asp_h)
                tmpl = all_templates[tname]
                ending = tmpl["ending"]
                stem = base[: len(base) - len(ending)]
                pp0 = (stem + tmpl["participe_passe"][0][0]) if tmpl["participe_passe"][0] else ""

                v_obj = {
                    "verb": lemma,
                    "base": base,
                    "pronominal": pronominal,
                    "zh": zh,
                    "en": info["en"],
                    "level": level,
                    "pattern": pid,
                    "family": fid,
                    "group": pat["group"],
                    "difficulty": pat["difficulty"],
                    "core": idx == 0,
                    "aux": aux,
                    "ppAgree": pp_agree,
                    "template": tname,
                    "aspirateH": asp_h,
                    "elide": elide,
                    "impersonal": impersonal,
                    "participle": pp0,
                }
                # Validate full 25-tense generation on every verb
                conj = conjugate_verb_reference(v_obj, all_templates)
                assert len(conj) == len(TENSES), (lemma, len(conj))
                verbs_out.append(v_obj)

        patterns_out.append({
            "id": pid,
            "name": pat["name"],
            "group": pat["group"],
            "difficulty": pat["difficulty"],
            "rule": pat["rule"],
            "core": pat["families"][0][2][0][0],
            "families": fam_ids,
        })

    selected_templates = {k: all_templates[k] for k in sorted(needed_templates)}

    conjugation_db = {
        "version": "2.0",
        "moods": MOODS,
        "tenses": TENSES,
        "tensePresets": TENSE_PRESETS,
        "patterns": patterns_out,
        "templates": selected_templates,
    }

    lexicon_db = {
        "version": "2.0",
        "levels": ["A1", "A2", "B1", "B2", "C1"],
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
        "window.CONJUGATION_DB = " + json.dumps(conjugation_db, ensure_ascii=False) + ";\n",
        encoding="utf-8",
    )
    lex_path.write_text(
        "// 由 tools/build_data.py 自动生成，请勿手工修改。\n"
        "// 动词家族与词汇数据库（与变位数据库通过 pattern / template 关联）\n"
        "window.LEXICON_DB = " + json.dumps(lexicon_db, ensure_ascii=False) + ";\n",
        encoding="utf-8",
    )

    # Remove legacy single-file data.js if present once new data dir is built?
    # Keep clean note: we will remove legacy app/data.js during frontend refactor.
    print(
        f"Built databases successfully:\n"
        f"  - {conj_path.relative_to(ROOT)} ({conj_path.stat().st_size / 1024:.1f} KB): "
        f"{len(MOODS)} moods, {len(TENSES)} tenses, {len(patterns_out)} patterns, {len(selected_templates)} templates\n"
        f"  - {lex_path.relative_to(ROOT)} ({lex_path.stat().st_size / 1024:.1f} KB): "
        f"{len(families_out)} families, {len(verbs_out)} verbs"
    )


if __name__ == "__main__":
    build()
