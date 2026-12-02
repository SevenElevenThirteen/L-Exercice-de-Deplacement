/**
 * French Verb Conjugation & Grading Engine (app/js/conjugator.js)
 *
 * Bridges window.CONJUGATION_DB (51 patterns, moods, 25 tenses, 146 Verbiste templates)
 * and window.LEXICON_DB (133 families, 7,036 unified A1-C2 verbs) without mixing their schemas.
 */
(function (global) {
  "use strict";

  const VOWEL_RE = /^[aeiouyâàäéèêëîïôöûùüœæ]/i;
  const PERSONS_LABEL = ["je", "tu", "il / elle / on", "nous", "vous", "ils / elles"];
  const PERSONS_SHORT = ["je", "tu", "il/elle", "nous", "vous", "ils/elles"];
  const SUBJECT_BASE = ["je", "tu", "il", "nous", "vous", "ils"];
  const IMP_REFL_SUFFIX = { 1: "-toi", 3: "-nous", 4: "-vous" };

  function startsVowel(word, aspirateH) {
    if (!word) return false;
    const ch = word[0].toLowerCase();
    if (ch === "h") return !aspirateH;
    return VOWEL_RE.test(ch);
  }

  function reflPrefix(person, nextWord, aspirateH) {
    const v = startsVowel(nextWord, aspirateH);
    if (person === 0) return v ? "m'" : "me ";
    if (person === 1) return v ? "t'" : "te ";
    if (person === 2 || person === 5) return v ? "s'" : "se ";
    if (person === 3) return "nous ";
    if (person === 4) return "vous ";
    return "";
  }

  function uniqueList(arr) {
    const out = [];
    for (let i = 0; i < arr.length; i++) {
      if (out.indexOf(arr[i]) === -1) out.push(arr[i]);
    }
    return out;
  }

  /**
   * Generate all 25 tenses for a single verb lemma entry using templates in CONJUGATION_DB.
   * Cached lazily in a bounded LRU Map (max 600 verbs) to keep memory footprint small.
   */
  const MAX_CACHE_SIZE = 600;
  const conjugationCache = new Map();

  function conjugateVerb(verbObj, conjDb) {
    if (conjugationCache.has(verbObj.verb)) {
      const hit = conjugationCache.get(verbObj.verb);
      conjugationCache.delete(verbObj.verb);
      conjugationCache.set(verbObj.verb, hit);
      return hit;
    }

    const templates = conjDb.templates;
    const tmpl = templates[verbObj.template];
    const base = verbObj.base;
    const ending = tmpl.ending;
    const stem = base.slice(0, base.length - ending.length);
    const aspH = !!verbObj.aspirateH;
    const pron = !!verbObj.pronominal;
    const auxName = verbObj.aux;
    const ppAgree = !!verbObj.ppAgree;
    const impType = verbObj.impersonal; // null | "sg" | "3"

    const isAllowedPerson = (p) => {
      if (impType === "sg") return p === 2;
      if (impType === "3") return p === 2 || p === 5;
      return true;
    };

    const buildRawSimple = (key) =>
      tmpl[key].map((slot) => slot.map((suf) => stem + suf));

    const auxTmpl = templates[auxName === "être" ? ":être" : ":avoir"];
    const ppSlots = buildRawSimple("participe_passe");
    const hasPP = ppSlots.length > 0 && ppSlots[0].length > 0;

    function ppVariantsForPerson(person) {
      if (!hasPP) return [];
      const ms = ppSlots[0][0];
      if (!ppAgree) return [ms];
      const mp = (ppSlots[1] && ppSlots[1].length ? ppSlots[1] : ppSlots[0])[0];
      const fs = (ppSlots[2] && ppSlots[2].length ? ppSlots[2] : ppSlots[0])[0];
      const fp = (
        ppSlots[3] && ppSlots[3].length
          ? ppSlots[3]
          : ppSlots[1] && ppSlots[1].length
            ? ppSlots[1]
            : ppSlots[0]
      )[0];
      let res;
      if (person < 3) res = [ms, fs];
      else if (person === 4) res = impType ? [ms] : [mp, fp, ms, fs];
      else res = [mp, fp];
      return uniqueList(res);
    }

    const out = {};

    // 1. Six-person simple tenses
    const simple6 = [
      "present",
      "imparfait",
      "futur",
      "passe_simple",
      "conditionnel",
      "subjonctif",
      "subjonctif_imparfait",
    ];
    for (const key of simple6) {
      const raw = buildRawSimple(key);
      const rows = [];
      for (let p = 0; p < 6; p++) {
        if (!isAllowedPerson(p) || !raw[p] || !raw[p].length) {
          rows.push([]);
          continue;
        }
        rows.push(raw[p].map((f) => (pron ? reflPrefix(p, f, aspH) + f : f)));
      }
      out[key] = rows;
    }

    // 2. Six-person compound tenses
    const compound6 = [
      ["passe_compose", "present"],
      ["plus_que_parfait", "imparfait"],
      ["passe_anterieur", "passe_simple"],
      ["futur_anterieur", "futur"],
      ["conditionnel_passe", "conditionnel"],
      ["conditionnel_passe_2", "subjonctif_imparfait"],
      ["subjonctif_passe", "subjonctif"],
      ["subjonctif_plus_que_parfait", "subjonctif_imparfait"],
    ];
    for (const [targetKey, auxKey] of compound6) {
      if (!hasPP) {
        out[targetKey] = [[], [], [], [], [], []];
        continue;
      }
      const auxRows = auxTmpl[auxKey];
      const rows = [];
      for (let p = 0; p < 6; p++) {
        if (!isAllowedPerson(p) || !auxRows[p] || !auxRows[p].length) {
          rows.push([]);
          continue;
        }
        const pps = ppVariantsForPerson(p);
        const forms = [];
        for (const a of auxRows[p]) {
          const pref = pron ? reflPrefix(p, a, false) : "";
          for (const ppForm of pps) {
            forms.push(pref + a + " " + ppForm);
          }
        }
        rows.push(forms);
      }
      out[targetKey] = rows;
    }

    // 3. Imperative present (mapped onto 6-person indices [1, 3, 4])
    const impRaw = buildRawSimple("imperatif");
    const impRows = [[], [], [], [], [], []];
    if (!impType) {
      const mapIdx = [1, 3, 4];
      for (let sIdx = 0; sIdx < 3; sIdx++) {
        const p = mapIdx[sIdx];
        if (impRaw[sIdx] && impRaw[sIdx].length) {
          impRows[p] = impRaw[sIdx].map((f) => (pron ? f + IMP_REFL_SUFFIX[p] : f));
        }
      }
    }
    out.imperatif = impRows;

    // 4. Imperative past (indices [1, 3, 4]; excluded for pronominal & impersonal)
    const impPasseRows = [[], [], [], [], [], []];
    if (hasPP && !pron && !impType) {
      const auxImp = auxTmpl.imperatif;
      const mapIdx = [1, 3, 4];
      for (let sIdx = 0; sIdx < 3; sIdx++) {
        const p = mapIdx[sIdx];
        if (auxImp[sIdx] && auxImp[sIdx].length) {
          const pps = ppVariantsForPerson(p);
          const forms = [];
          for (const a of auxImp[sIdx]) {
            for (const ppForm of pps) {
              forms.push(a + " " + ppForm);
            }
          }
          impPasseRows[p] = forms;
        }
      }
    }
    out.imperatif_passe = impPasseRows;

    // 5. Periphrastic tenses: Futur proche & Passé récent
    const allerPres = templates[":aller"].present;
    const venirPres = ["viens", "viens", "vient", "venons", "venez", "viennent"];
    const fpRows = [];
    const prRows = [];
    for (let p = 0; p < 6; p++) {
      if (!isAllowedPerson(p)) {
        fpRows.push([]);
        prRows.push([]);
        continue;
      }
      const allerF = allerPres[p][0];
      const venirF = venirPres[p];
      if (pron) {
        const infPron = reflPrefix(p, base, aspH) + base;
        fpRows.push([allerF + " " + infPron]);
        prRows.push([venirF + " de " + infPron]);
      } else {
        fpRows.push([allerF + " " + base]);
        const prep = startsVowel(base, aspH) ? "d'" : "de ";
        prRows.push([venirF + " " + prep + base]);
      }
    }
    out.futur_proche = fpRows;
    out.passe_recent = prRows;

    // 6. Non-personal forms (1-element array [forms])
    const infPresStr = pron ? (startsVowel(base, aspH) ? "s'" : "se ") + base : base;
    out.infinitif_present = [[infPresStr]];

    if (hasPP) {
      let ppsInf = [];
      if (ppAgree) {
        ppsInf.push(ppSlots[0][0]);
        for (let k = 1; k < ppSlots.length; k++) {
          if (ppSlots[k] && ppSlots[k].length) ppsInf.push(ppSlots[k][0]);
        }
        ppsInf = uniqueList(ppsInf);
      } else {
        ppsInf = [ppSlots[0][0]];
      }
      if (pron) {
        out.infinitif_passe = [ppsInf.map((ppF) => "s'être " + ppF)];
      } else {
        const auxInf = auxName === "être" ? "être" : "avoir";
        out.infinitif_passe = [ppsInf.map((ppF) => auxInf + " " + ppF)];
      }
    } else {
      out.infinitif_passe = [[]];
    }

    const pprRaw = buildRawSimple("participe_present");
    if (pprRaw && pprRaw[0] && pprRaw[0].length) {
      const pprForms = pprRaw[0].map((f) =>
        pron ? (startsVowel(f, aspH) ? "s'" : "se ") + f : f
      );
      out.participe_present = [pprForms];
      out.gerondif_present = [impType ? [] : pprForms.map((f) => "en " + f)];
    } else {
      out.participe_present = [[]];
      out.gerondif_present = [[]];
    }

    if (hasPP) {
      const allPP = [];
      for (const slot of ppSlots) {
        for (const item of slot) {
          if (allPP.indexOf(item) === -1) allPP.push(item);
        }
      }
      out.participe_passe = [allPP];
      if (!impType) {
        const ppsGer = ppAgree ? allPP : [ppSlots[0][0]];
        if (pron) {
          out.gerondif_passe = [ppsGer.map((ppF) => "en s'étant " + ppF)];
        } else {
          const auxPpr = auxName === "être" ? "étant" : "ayant";
          out.gerondif_passe = [ppsGer.map((ppF) => "en " + auxPpr + " " + ppF)];
        }
      } else {
        out.gerondif_passe = [[]];
      }
    } else {
      out.participe_passe = [[]];
      out.gerondif_passe = [[]];
    }

    if (conjugationCache.size >= MAX_CACHE_SIZE) {
      const oldestKey = conjugationCache.keys().next().value;
      conjugationCache.delete(oldestKey);
    }
    conjugationCache.set(verbObj.verb, out);
    return out;
  }

  /**
   * Compute display subject prefix for a (verb, tenseMeta, personIdx, firstAnswerForm) tuple.
   */
  function subjectLabelFor(verbObj, tenseMeta, personIdx, firstAnswer) {
    if (!tenseMeta.personal) {
      return "—";
    }
    if (tenseMeta.mood === "imperatif") {
      return "(" + SUBJECT_BASE[personIdx] + ")";
    }
    let subj = SUBJECT_BASE[personIdx];
    // For non-pronominal verbs, je elides to j' before vowel or mute h of the conjugated form
    if (personIdx === 0 && !verbObj.pronominal && firstAnswer) {
      // Note: in compound tenses of aspirate-h verbs (e.g. haïr -> ai haï), firstAnswer[0] is 'a', not 'h'
      const firstWord = firstAnswer.split(/\s+/)[0];
      const useAspH = firstWord.toLowerCase().startsWith("h") ? verbObj.aspirateH : false;
      if (startsVowel(firstWord, useAspH)) {
        subj = "j'";
      }
    }
    if (tenseMeta.mood === "subjonctif") {
      subj = (personIdx === 2 || personIdx === 5 ? "qu'" : "que ") + subj;
    }
    return subj;
  }

  /**
   * Format full readable string combining subject + conjugated form (e.g. "j'ai parlé", "(tu) lève-toi !").
   */
  function formatFullForm(verbObj, tenseMeta, personIdx, formStr) {
    if (!formStr) return "—";
    if (!tenseMeta.personal) return formStr;
    if (tenseMeta.mood === "imperatif") {
      return "(" + SUBJECT_BASE[personIdx] + ") " + formStr + " !";
    }
    const subj = subjectLabelFor(verbObj, tenseMeta, personIdx, formStr);
    return subj.endsWith("'") ? subj + formStr : subj + " " + formStr;
  }

  // ---------- Input Normalization & Grading ----------

  function normalizeText(s) {
    return String(s || "")
      .normalize("NFC")
      .toLowerCase()
      .replace(/[’‘`´]/g, "'")
      .replace(/[!?.]+$/g, "")
      .replace(/\s*-\s*/g, "-")
      .replace(/\s+/g, " ")
      .trim();
  }

  function stripSubjectPrefix(s, isPronominal, tenseMeta) {
    let out = s;
    // Strip optional subjunctive que / qu'
    out = out.replace(/^qu'\s*/, "").replace(/^que\s+/, "");
    // Strip optional parenthesized imperative subject e.g. "(tu) parle"
    if (tenseMeta && tenseMeta.mood === "imperatif") {
      out = out.replace(/^\((?:tu|nous|vous)\)\s*/, "");
      return out.trim();
    }
    if (tenseMeta && !tenseMeta.personal) {
      return out.trim();
    }
    // Be careful with pronominal "nous nous levons" vs user typing only "nous levons"!
    // If pronominal, only strip doubled subject "nous nous ..." -> "nous ..." or "je me ..." -> "me ..."
    if (isPronominal) {
      out = out
        .replace(/^je\s+(?=m'|me\s)/, "")
        .replace(/^tu\s+(?=t'|te\s)/, "")
        .replace(/^(?:il|elle|on)\s+(?=s'|se\s)/, "")
        .replace(/^nous\s+(?=nous\s)/, "")
        .replace(/^vous\s+(?=vous\s)/, "")
        .replace(/^(?:ils|elles)\s+(?=s'|se\s)/, "");
      return out.trim();
    }
    return out
      .replace(/^(?:j'\s*|je\s+|tu\s+|il\s+|elle\s+|on\s+|nous\s+|vous\s+|ils\s+|elles\s+)/, "")
      .trim();
  }

  function stripAccentsAndHyphens(s) {
    return s
      .replace(/œ/g, "oe")
      .replace(/æ/g, "ae")
      .replace(/-/g, " ")
      .normalize("NFD")
      .replace(/[\u0300-\u036f]/g, "")
      .replace(/\s+/g, " ")
      .trim();
  }

  /**
   * Judge user input against accepted answer array.
   * Returns:
   *   "empty"  - blank input
   *   "ok"     - exact match
   *   "accent" - matches modulo accents / ligatures / imperative hyphen
   *   "bad"    - wrong conjugation
   */
  function judgeAnswer(rawInput, acceptedForms, verbObj, tenseMeta) {
    const normRaw = normalizeText(rawInput);
    if (!normRaw) return "empty";
    const cleaned = stripSubjectPrefix(normRaw, !!verbObj.pronominal, tenseMeta);
    const accNorm = acceptedForms.map(normalizeText);
    if (accNorm.indexOf(cleaned) !== -1) return "ok";

    const relaxedUser = stripAccentsAndHyphens(cleaned);
    const accRelaxed = accNorm.map(stripAccentsAndHyphens);
    if (accRelaxed.indexOf(relaxedUser) !== -1) return "accent";
    return "bad";
  }

  /**
   * Build concise diagnostic stem summary for error feedback & dictionary view.
   */
  function buildStemSummary(verbObj, conjDb) {
    const forms = conjugateVerb(verbObj, conjDb);
    const parts = [];
    const p1 = forms.present[0][0];
    const p3 = forms.present[2][0];
    const p4 = forms.present[3][0];
    const p6 = forms.present[5][0];
    if (verbObj.impersonal) {
      parts.push(`现在时 il：${p3 || "—"}`);
    } else if (p1 && p4 && p6) {
      parts.push(`现在时 (je / nous / ils)：${p1} / ${p4} / ${p6}`);
    } else if (p1 || p3 || p6) {
      parts.push(`现在时：${[p1, p3, p4, p6].filter(Boolean).join(" / ")}`);
    }
    const imp = (forms.imparfait[0][0] || forms.imparfait[2][0] || "").replace(/(?:ais|ait)$/, "-");
    if (imp) parts.push(`未完成词干：${imp}`);
    const fut = (forms.futur[0][0] || forms.futur[2][0] || "").replace(/(?:ai|a)$/, "-");
    if (fut) parts.push(`将来词干：${fut}`);
    const subj = forms.subjonctif[0][0] || forms.subjonctif[2][0];
    if (subj) parts.push(`虚拟现在：${subj}`);
    if (verbObj.participle) {
      parts.push(`过去分词：${verbObj.participle}（助动词 ${verbObj.aux}${verbObj.pronominal ? " · 代词式" : ""}）`);
    } else {
      parts.push("无过去分词（无复合时态）");
    }
    return parts.join(" · ");
  }

  global.Conjugator = {
    PERSONS_LABEL,
    PERSONS_SHORT,
    SUBJECT_BASE,
    startsVowel,
    conjugateVerb,
    subjectLabelFor,
    formatFullForm,
    normalizeText,
    stripAccents: stripAccentsAndHyphens,
    stripSubjectPrefix,
    judgeAnswer,
    buildStemSummary,
  };
})(typeof window !== "undefined" ? window : globalThis);
