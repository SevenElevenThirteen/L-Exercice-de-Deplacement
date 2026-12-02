"""Build complete offline pedagogical metadata for all 7,012 French verbs (7,036 lemmas).

NOTE: Does NOT modify any frontend files under app/.
Outputs offline datasets under verbs/:
  - verbs/verbs-fr-metadata.csv  (Tabular pedagogical metadata for all 7,012 base verbs)
  - verbs/lexicon_full.json      (Structured 51 patterns, families, and 7,036 lemmas compatible with lexicon_db schema)

Usage:
  python tools/build_full_metadata.py
"""

from __future__ import annotations

import csv
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))

import build_data as bd  # noqa: E402

VERBS_DIR = ROOT / "verbs"
SUPP_JSON = VERBS_DIR / "source" / "pedagogical_supplement.json"
OUT_CSV = VERBS_DIR / "verbs-fr-metadata.csv"
OUT_JSON = VERBS_DIR / "lexicon_full.json"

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


def assign_extended_family(base: str, tname: str, pid: str, curated_families: dict, pattern_by_id: dict) -> tuple[str, str, str]:
    """Return (family_id, family_name, family_note) for an extended verb."""
    def cfam(prefix: str) -> tuple[str, str, str]:
        for fid, fobj in curated_families.items():
            if fid.startswith(prefix):
                return fid, fobj["name"], fobj["note"]
        raise KeyError(prefix)

    if pid == "VENIR_TENIR":
        return cfam("VENIR_TENIR:1:" if base.endswith("venir") else "VENIR_TENIR:2:")
    if pid in ("PRENDRE", "METTRE", "FAIRE", "VOIR", "RECEVOIR", "ENVOYER", "COURIR", "ACQUERIR", "DIRE", "LIRE", "ECRIRE", "VAINCRE", "MOUVOIR", "VALOIR", "ASSEOIR"):
        return cfam(f"{pid}:1:")
    if pid == "CONDUIRE":
        idx = 2 if (base.endswith("struire") or base.endswith("cuire")) else (3 if tname in ("nui:re", "lu:ire") else 1)
        return cfam(f"CONDUIRE:{idx}:")
    if pid == "INDRE":
        idx = 2 if base.endswith("aindre") else (3 if base.endswith("oindre") else 1)
        return cfam(f"INDRE:{idx}:")
    if pid == "PARTIR_DORMIR":
        idx = (
            2 if base.endswith("dormir")
            else 4 if base.endswith("servir")
            else 1 if base.endswith(("partir", "sortir"))
            else 3
        )
        return cfam(f"PARTIR_DORMIR:{idx}:")
    if pid == "OUVRIR_CUEILLIR":
        idx = 2 if tname in ("cueill:ir", "assaill:ir", "saill:ir") else 1
        return cfam(f"OUVRIR_CUEILLIR:{idx}:")
    if pid == "RENDRE_BATTRE_ROMPRE":
        idx = (
            3 if tname == "bat:tre"
            else 4 if tname == "rom:pre"
            else 1 if base.endswith("tendre")
            else 2
        )
        return cfam(f"RENDRE_BATTRE_ROMPRE:{idx}:")
    if pid == "ER_STD":
        if base.endswith("porter"):
            return cfam("ER_STD:2:")
        if base.endswith("poser"):
            return cfam("ER_STD:3:")
        if base.endswith("donner"):
            return cfam("ER_STD:4:")
        if base.endswith("garder"):
            return cfam("ER_STD:5:")
        if base.endswith(("trouver", "chercher")):
            return cfam("ER_STD:6:")
        if base.endswith(("penser", "passer")):
            return cfam("ER_STD:7:")
        if base.endswith("montrer"):
            return cfam("ER_STD:8:")
        if base.endswith("tourner"):
            return cfam("ER_STD:9:")
        if base.endswith("iser"):
            return "ER_STD:EXT:iser", "-iser 现代派生家族（使动/化）", "以 -iser 结尾的现代构词第一组动词"
        if base.endswith("ifier"):
            return "ER_STD:EXT:ifier", "-ifier 使动派生家族（使成为）", "以 -ifier 结尾的使动第一组动词（注意 nous -iions）"
        if base.endswith("ier"):
            return "ER_STD:EXT:ier", "-ier 元音词干家族（nous -iions）", "词干以 -i 结尾，未完成过去时与虚拟式复数双写 ii"
        if base.endswith(("uer", "ouer")) and not base.endswith(("quer", "guer")):
            return "ER_STD:EXT:uer_ouer", "-uer / -ouer 元音词干家族", "词干以元音 -u/-ou 结尾，单数词尾 -e 不发音"
        if base.endswith("éer"):
            return "ER_STD:EXT:eer", "-éer 双元音词干家族（过去分词 -éé）", "词干以 -é 结尾，阴性过去分词出现三连音符 -éée"
        if base.endswith(("onner", "oter", "iller", "ailler", "ouiller")):
            return "ER_STD:EXT:freq", "-onner / -oter / -iller 反复与指小家族", "常见反复体、指小体与拟声派生第一组动词"
        norm_ch = {"É": "E", "È": "E", "Ê": "E", "À": "A", "Â": "A", "Î": "I", "Ô": "O", "Œ": "O", "Û": "U"}.get(base[0].upper(), base[0].upper())
        return f"ER_STD:EXT:{norm_ch}", f"第一组标准规则扩展（{norm_ch} 组）", f"首字母 {norm_ch} 的标准第一组 -er 动词"
    if pid == "IR2":
        if base.endswith("agir"):
            return cfam("IR2:2:")
        return "IR2:EXT:finir", "第二组 -ir 规则扩展家族（-issons）", "遵循标准 -issons 扩展词缀的第二组动词"
    if pid == "GER":
        return "GER:EXT:manger", "-ger 正字法扩展家族（g → ge）", "a/o 前加 e 保持软音 [ʒ] 的第一组动词"
    if pid == "CER":
        if base.endswith("placer"):
            return cfam("CER:2:")
        return "CER:EXT:placer", "-cer 正字法扩展家族（c → ç）", "a/o 前变软音符 ç 的第一组动词"
    if pid == "YER":
        if base.endswith("ayer"):
            return cfam("YER:1:")
        if base.endswith("eyer"):
            return "YER:EXT:grasseyer", "-eyer 家族（词干保留 y）", "-eyer 结尾动词在静音词尾前保留 y 不变 i"
        return cfam("YER:2:")
    if pid == "APPELER_JETER":
        return cfam("APPELER_JETER:1:" if base.endswith("eler") else "APPELER_JETER:2:")
    if pid == "E_GRAVE":
        if base.endswith("lever"):
            return cfam("E_GRAVE:2:")
        if base.endswith("mener"):
            return cfam("E_GRAVE:3:")
        return "E_GRAVE:EXT:peler_semer", "词干静音 e → è 扩展家族（peler / semer / harceler）", "静音词尾及将来时前倒数第二音节 e 变开音 è"
    if pid == "E_ACUTE_GRAVE":
        if base.endswith("céder"):
            return cfam("E_ACUTE_GRAVE:3:")
        return "E_ACUTE_GRAVE:EXT:secher_celebrer", "词干闭音 é → è 扩展家族（sécher / célébrer / régler）", "现在时静音词尾前 é 变 è，将来时/条件式保留 é"
    if pid == "VETIR":
        return "VETIR:1:vêtir", "vêtir / revêtir 家族", "穿衣与披覆词根 -vêt- 家族"
    if pid == "FAILLIR_ECHOIR":
        return "FAILLIR_ECHOIR:1:faillir", "faillir / échoir / déchoir 家族", "古典与半缺省第三组动词家族"
    if pid == "DEFECTIF_LITTERAIRE":
        return "DEFECTIF_LITTERAIRE:1:gésir", "gésir / ouïr / braire 缺省动词家族", "书面语与成语中保留的缺省动词"

    return cfam(f"{pid}:1:")


def build_full():
    if not SUPP_JSON.exists():
        raise SystemExit(f"Missing supplement file: {SUPP_JSON}")

    supp = json.loads(SUPP_JSON.read_text(encoding="utf-8"))
    zh_by_base: dict[str, str] = supp["zh"]
    en_by_base: dict[str, str] = supp["en"]
    band_by_base: dict[str, int] = supp["band"]
    refl_only_bases: set[str] = set(supp["refl_only"])
    can_pron_bases: set[str] = set(supp["can_pronominal"])

    all_templates = bd.load_xml_templates()
    verbs_xml = bd.load_xml_verbs()

    pattern_by_id = {}
    tmpl_to_pat = {}
    curated_by_base = {}
    curated_families = {}

    for pat in bd.PATTERNS_SPEC:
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
            curated_families[fid] = {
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
                base, pron, aux, pp_agree, impers = bd.parse_lemma(lemma, opts_raw)
                tname = verbs_xml[base]["template"]
                if tname != "d:ire":
                    tmpl_to_pat[tname] = pid
                curated_by_base.setdefault(base, []).append({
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

    families_all = dict(curated_families)
    csv_rows = []
    full_lemmas = []

    def make_lemma_obj(
        *,
        lemma: str,
        base: str,
        zh: str,
        en: str,
        level: str,
        band: int,
        tier: str,
        pid: str,
        fid: str,
        group: str,
        difficulty: int,
        is_core: bool,
        pronominal: bool,
        can_pronominal: bool,
        aux: str,
        pp_agree: bool,
        impersonal: str | None,
        tname: str,
        asp_h: bool,
        pp0: str,
    ) -> dict:
        obj = {
            "verb": lemma,
            "base": base,
            "pronominal": pronominal,
            "canPronominal": can_pronominal,
            "zh": zh,
            "en": en,
            "level": level,
            "frequencyBand": band,
            "tier": tier,
            "pattern": pid,
            "family": fid,
            "group": group,
            "difficulty": difficulty,
            "core": is_core,
            "aux": aux,
            "ppAgree": pp_agree,
            "template": tname,
            "aspirateH": asp_h,
            "elide": bd.starts_vowel(base, asp_h),
            "impersonal": impersonal,
            "participle": pp0,
        }
        conj = bd.conjugate_verb_reference(obj, all_templates)
        assert len(conj) == len(bd.TENSES), lemma
        return obj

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

        if base in curated_by_base:
            c_list = curated_by_base[base]
            non_pron = [c for c in c_list if not c["pronominal"]]
            pron_list = [c for c in c_list if c["pronominal"]]
            primary = non_pron[0] if non_pron else c_list[0]
            if pron_list:
                can_pron = True

            pid = primary["pattern"]
            pat = pattern_by_id[pid]
            fid = primary["family"]
            fname = primary["family_name"]
            refl_zh = pron_list[0]["zh"] if (non_pron and pron_list) else ""

            csv_rows.append({
                "verb": primary["lemma"],
                "base": base,
                "zh": primary["zh"],
                "refl_zh": refl_zh,
                "en": en_clean,
                "level": primary["level"],
                "frequency_band": band,
                "tier": "core_385",
                "pattern": pid,
                "family": fid,
                "family_name": fname,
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

            # Add ALL curated entries for this base (including reflexive siblings like se lever) to full_lemmas
            for c_ent in c_list:
                c_pat = pattern_by_id[c_ent["pattern"]]
                c_fid = c_ent["family"]
                l_obj = make_lemma_obj(
                    lemma=c_ent["lemma"],
                    base=base,
                    zh=c_ent["zh"],
                    en=en_clean,
                    level=c_ent["level"],
                    band=band,
                    tier="core_385",
                    pid=c_ent["pattern"],
                    fid=c_fid,
                    group=c_pat["group"],
                    difficulty=c_pat["difficulty"],
                    is_core=c_ent["core"],
                    pronominal=c_ent["pronominal"],
                    can_pronominal=can_pron,
                    aux=c_ent["aux"],
                    pp_agree=c_ent["pp_agree"],
                    impersonal=c_ent["impersonal"],
                    tname=tname,
                    asp_h=asp_h,
                    pp0=pp0,
                )
                full_lemmas.append(l_obj)
                families_all[c_fid]["members"].append(c_ent["lemma"])
        else:
            pid = tmpl_to_pat[tname]
            pat = pattern_by_id[pid]
            fid, fname, fnote = assign_extended_family(base, tname, pid, curated_families, pattern_by_id)
            if fid not in families_all:
                families_all[fid] = {
                    "id": fid,
                    "name": fname,
                    "note": fnote,
                    "pattern": pid,
                    "core": base,
                    "members": [],
                }

            pronominal = base in refl_only_bases
            if pronominal:
                pref = "s'" if bd.starts_vowel(base, asp_h) else "se "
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

            is_core = families_all[fid]["core"] == lemma or (not families_all[fid]["members"] and fid not in curated_families)
            if is_core and fid not in curated_families:
                families_all[fid]["core"] = lemma

            csv_rows.append({
                "verb": lemma,
                "base": base,
                "zh": zh,
                "refl_zh": "",
                "en": en_clean,
                "level": level,
                "frequency_band": band,
                "tier": "extended",
                "pattern": pid,
                "family": fid,
                "family_name": fname,
                "group": pat["group"],
                "difficulty": pat["difficulty"],
                "core": int(is_core),
                "pronominal": int(pronominal),
                "can_pronominal": int(can_pron),
                "aux": aux,
                "pp_agree": int(pp_agree),
                "impersonal": impersonal or "",
                "aspirate_h": int(asp_h),
                "template": tname,
                "participle": pp0,
            })

            l_obj = make_lemma_obj(
                lemma=lemma,
                base=base,
                zh=zh,
                en=en_clean,
                level=level,
                band=band,
                tier="extended",
                pid=pid,
                fid=fid,
                group=pat["group"],
                difficulty=pat["difficulty"],
                is_core=is_core,
                pronominal=pronominal,
                can_pronominal=can_pron,
                aux=aux,
                pp_agree=pp_agree,
                impersonal=impersonal,
                tname=tname,
                asp_h=asp_h,
                pp0=pp0,
            )
            full_lemmas.append(l_obj)
            families_all[fid]["members"].append(lemma)

    # Wire family IDs into patterns
    for fid, fobj in families_all.items():
        if fobj["members"]:
            pattern_by_id[fobj["pattern"]]["families"].append(fid)

    # Write CSV
    fieldnames = [
        "verb", "base", "zh", "refl_zh", "en", "level", "frequency_band", "tier",
        "pattern", "family", "family_name", "group", "difficulty", "core",
        "pronominal", "can_pronominal", "aux", "pp_agree", "impersonal",
        "aspirate_h", "template", "participle",
    ]
    with open(OUT_CSV, "w", encoding="utf-8", newline="") as cf:
        writer = csv.DictWriter(cf, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(csv_rows)

    # Write structured full JSON
    full_payload = {
        "version": "2.1-full-offline",
        "note": "全量法语动词教学元数据库（离线构建，未接入 app/ 前端）。包含 51 个变位模型、146 套模板映射、127 个词根/形态学家族及全部 7,036 个动词词条。",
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
        "patterns": list(pattern_by_id.values()),
        "families": [f for f in families_all.values() if f["members"]],
        "verbs": full_lemmas,
    }
    OUT_JSON.write_text(json.dumps(full_payload, ensure_ascii=False, indent=2), encoding="utf-8")

    print(
        f"Successfully built offline full verb metadata:\n"
        f"  - {OUT_CSV.relative_to(ROOT)} ({OUT_CSV.stat().st_size / 1024:.1f} KB): {len(csv_rows)} base verbs\n"
        f"  - {OUT_JSON.relative_to(ROOT)} ({OUT_JSON.stat().st_size / 1024:.1f} KB): "
        f"{len(full_payload['patterns'])} patterns, {len(full_payload['families'])} families, {len(full_lemmas)} total lemmas\n"
        f"  - Level breakdown (base verbs): {dict(Counter(r['level'] for r in csv_rows))}"
    )


if __name__ == "__main__":
    build_full()
