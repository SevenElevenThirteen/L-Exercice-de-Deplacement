/**
 * Application State, Precomputed Search Index, Multi-Angle Filter Engine & Learning Statistics Store (app/js/store.js)
 */
(function (global) {
  "use strict";

  const SETTINGS_KEY = "ede.settings.v3";
  const STATS_KEY = "ede.stats.v2";

  const LEVEL_ORDER = { A1: 1, A2: 2, B1: 3, B2: 4, C1: 5, C2: 6 };

  // Four exercise drill modes:
  const QUIZ_FORMATS = [
    {
      id: "single",
      name: "随机时态 · 随机人称",
      shortName: "单空快练",
      desc: "随机抽取 1 个时态与 1 个人称进行快速主动回忆",
    },
    {
      id: "tense_all_persons",
      name: "随机时态 · 全部人称",
      shortName: "单时态全人称",
      desc: "随机抽取 1 个时态，完整填写该时态下所有人称的变位",
    },
    {
      id: "person_all_tenses",
      name: "随机人称 · 全部时态",
      shortName: "单人称全时态",
      desc: "随机抽取 1 个人称，纵向填写该人称在所选各时态的变位",
    },
    {
      id: "full_matrix",
      name: "全部时态 · 全部人称",
      shortName: "全时态全人称总表",
      desc: "完整矩阵表训练：填写该动词在各时态、所有人称下的完整变位",
    },
  ];

  // PRD Selection Modes (Mode A / B / C):
  const SELECTION_MODES = [
    {
      id: "A",
      name: "模式 A：模型训练",
      desc: "仅练每个动词家族的核心代表词，专注掌握变位规律",
    },
    {
      id: "B",
      name: "模式 B：词汇扩展",
      desc: "仅练家族中的派生与扩展成员，将规律迁移至全词库",
    },
    {
      id: "C",
      name: "模式 C：混合挑战",
      desc: "范围内核心词与全部成员随机混合，综合检验掌握度",
    },
  ];

  const TRAIT_FILTERS = [
    { id: "avoir", name: "avoir 助动词动词" },
    { id: "etre", name: "être 助动词（非代词式）" },
    { id: "pronominal", name: "代词式动词 (se / s')" },
    { id: "impersonal", name: "含无人称动词 (falloir / pleuvoir 等)" },
  ];

  function foldFrench(s) {
    return String(s || "")
      .normalize("NFC")
      .toLowerCase()
      .replace(/[’‘`´]/g, "'")
      .replace(/œ/g, "oe")
      .replace(/æ/g, "ae")
      .normalize("NFD")
      .replace(/[\u0300-\u036f]/g, "")
      .trim();
  }

  function verbTraitTag(v) {
    if (v.pronominal) return "pronominal";
    if (v.aux === "être") return "etre";
    return "avoir";
  }

  function createStore(conjDb, lexDb) {
    const patternById = Object.fromEntries(conjDb.patterns.map((p) => [p.id, p]));
    const familyById = Object.fromEntries(lexDb.families.map((f) => [f.id, f]));
    const verbByName = Object.fromEntries(lexDb.verbs.map((v) => [v.verb, v]));
    const tenseById = Object.fromEntries(conjDb.tenses.map((t) => [t.id, t]));
    const moodById = Object.fromEntries(conjDb.moods.map((m) => [m.id, m]));

    // Precompute O(1) counts & fast in-memory search index across all 7,036 verbs
    const levelCounts = Object.create(null);
    const difficultyCounts = Object.create(null);
    const groupCounts = Object.create(null);

    const searchEntries = lexDb.verbs.map((v) => {
      levelCounts[v.level] = (levelCounts[v.level] || 0) + 1;
      difficultyCounts[v.difficulty] = (difficultyCounts[v.difficulty] || 0) + 1;
      groupCounts[v.group] = (groupCounts[v.group] || 0) + 1;

      const verbLower = v.verb.toLowerCase();
      const baseLower = v.base.toLowerCase();
      const ppLower = (v.participle || "").toLowerCase();
      const normVerb = foldFrench(verbLower);
      const normBase = foldFrench(baseLower);
      const normPP = foldFrench(ppLower);
      const zhLower = (v.zh || "").toLowerCase();
      const zhSenses = zhLower.split("；").map((x) => x.trim()).filter(Boolean);
      const enLower = (v.en || "").toLowerCase();
      const fam = familyById[v.family];
      const pat = patternById[v.pattern];
      const metaLower = ((fam ? fam.name : "") + " " + (pat ? pat.name : "")).toLowerCase();
      const hay =
        verbLower + " " + normVerb + " " + baseLower + " " + normBase + " " +
        ppLower + " " + normPP + " " + zhLower + " " + enLower + " " + metaLower;

      v._hay = hay;
      v._trait = verbTraitTag(v);

      return {
        v,
        verbLower,
        baseLower,
        ppLower,
        normVerb,
        normBase,
        normPP,
        zhLower,
        zhSenses,
        enLower,
        metaLower,
        hay,
        lvlRank: LEVEL_ORDER[v.level] || 9,
      };
    });

    // Precompute family search haystack & pattern total verb count
    const patternVerbCounts = Object.create(null);
    for (const f of lexDb.families) {
      f._hay = (f.name + " " + f.note + " " + foldFrench(f.core) + " " + f.members.slice(0, 60).join(" ").toLowerCase() + " " + foldFrench(f.members.slice(0, 60).join(" "))).toLowerCase();
      patternVerbCounts[f.pattern] = (patternVerbCounts[f.pattern] || 0) + f.members.length;
    }

    function defaultSettings() {
      return {
        quizFormat: "single",
        fullMatrixScope: "selected", // "selected" | "all_personal" | "all_25"
        lockedVerb: "", // optional specific verb locked for focused drill
        mode: "C",
        tenses: ["present", "passe_compose", "imparfait", "futur", "conditionnel", "subjonctif"],
        persons: [0, 1, 2, 3, 4, 5],
        levels: lexDb.levels.slice(), // ["A1", "A2", "B1", "B2", "C1", "C2"]
        difficulties: [1, 2, 3],
        groups: lexDb.groups.map((g) => g.id),
        traits: ["avoir", "etre", "pronominal", "impersonal"],
        patterns: conjDb.patterns.map((p) => p.id),
        families: lexDb.families.map((f) => f.id),
        searchQuery: "",
        accentLenient: false,
      };
    }

    function emptyStats() {
      return {
        total: 0,
        correct: 0,
        patterns: {},
        families: {},
        verbs: {},
        tenses: {},
        errors: {},
      };
    }

    function loadJson(key, fallbackFn) {
      try {
        const raw = localStorage.getItem(key);
        if (!raw) return fallbackFn();
        const parsed = JSON.parse(raw);
        const base = fallbackFn();
        const merged = Object.assign(base, parsed);
        if (Array.isArray(merged.tenses)) {
          merged.tenses = merged.tenses.filter((id) => !!tenseById[id]);
          if (!merged.tenses.length) merged.tenses = base.tenses;
        }
        if (Array.isArray(merged.patterns)) {
          merged.patterns = merged.patterns.filter((id) => !!patternById[id]);
        }
        if (Array.isArray(merged.families)) {
          merged.families = merged.families.filter((id) => !!familyById[id]);
        }
        return merged;
      } catch (_e) {
        return fallbackFn();
      }
    }

    let settings = loadJson(SETTINGS_KEY, defaultSettings);
    let stats = loadJson(STATS_KEY, emptyStats);

    function saveSettings() {
      try {
        localStorage.setItem(SETTINGS_KEY, JSON.stringify(settings));
      } catch (_e) {}
    }

    function saveStats() {
      try {
        localStorage.setItem(STATS_KEY, JSON.stringify(stats));
      } catch (_e) {}
    }

    function resetSettings() {
      settings = defaultSettings();
      saveSettings();
      return settings;
    }

    function resetStats() {
      stats = emptyStats();
      saveStats();
      return stats;
    }

    /**
     * Multi-dimensional lexicon filter (< 1 ms over 7,036 verbs using precomputed _hay & _trait)
     */
    function getFilteredVerbs(ignoreLocked) {
      if (!ignoreLocked && settings.lockedVerb && verbByName[settings.lockedVerb]) {
        return [verbByName[settings.lockedVerb]];
      }
      const patternSet = new Set(settings.patterns);
      const familySet = new Set(settings.families);
      const levelSet = new Set(settings.levels);
      const diffSet = new Set(settings.difficulties);
      const groupSet = new Set(settings.groups);
      const traitSet = new Set(settings.traits);
      const allowImpersonal = traitSet.has("impersonal");
      const qRaw = (settings.searchQuery || "").trim().toLowerCase();
      const qFold = qRaw ? foldFrench(qRaw) : "";

      return lexDb.verbs.filter((v) => {
        if (!patternSet.has(v.pattern)) return false;
        if (!familySet.has(v.family)) return false;
        if (!levelSet.has(v.level)) return false;
        if (!diffSet.has(v.difficulty)) return false;
        if (!groupSet.has(v.group)) return false;
        if (v.impersonal && !allowImpersonal) return false;
        if (!traitSet.has(v._trait)) return false;
        if (settings.mode === "A" && !v.core) return false;
        if (settings.mode === "B" && v.core) return false;
        if (qRaw) {
          if (v._hay.indexOf(qRaw) === -1 && (!qFold || v._hay.indexOf(qFold) === -1)) {
            return false;
          }
        }
        return true;
      });
    }

    /**
     * Fast ranked search across all 7,036 verbs for the Dictionary view & Quick-Lock bar.
     * Supports:
     *   - Exact & accent-insensitive French infinitive (e.g. "etre" -> "être", "accroupir" -> "s'accroupir")
     *   - Past participle reverse lookup (e.g. "vécu"/"vecu" -> "vivre", "pris" -> "prendre")
     *   - Prefix match prioritized by CEFR level (A1 -> C2)
     *   - Chinese gloss, English gloss, family & pattern name search
     */
    function searchVerbs(query, opts) {
      const o = opts || {};
      const lvl = o.level || "";
      const pid = o.pattern || "";
      const grp = o.group || "";
      const trait = o.trait || "";
      const limit = o.limit || 30;
      const poolSet = o.poolSet || null;

      const qRaw = String(query || "").trim().toLowerCase().replace(/[’‘`´]/g, "'");
      const qStripped = qRaw.replace(/^(?:se\s+|s')/, "");
      const qNorm = foldFrench(qRaw);
      const qNormStripped = foldFrench(qStripped);

      const scored = [];

      for (let i = 0; i < searchEntries.length; i++) {
        const e = searchEntries[i];
        const v = e.v;
        if (lvl && v.level !== lvl) continue;
        if (pid && v.pattern !== pid) continue;
        if (grp && v.group !== grp) continue;
        if (trait) {
          if (trait === "impersonal") {
            if (!v.impersonal) continue;
          } else if (v._trait !== trait) {
            continue;
          }
        }
        if (poolSet && !poolSet.has(v.verb)) continue;

        if (!qRaw) {
          scored.push({ v, score: v.core ? 0 : 1, lvlRank: e.lvlRank });
          continue;
        }

        let score = 99;
        if (e.verbLower === qRaw || e.baseLower === qRaw || (qStripped && e.baseLower === qStripped)) {
          score = 0;
        } else if (e.normVerb === qNorm || e.normBase === qNorm || (qNormStripped && e.normBase === qNormStripped)) {
          score = 1;
        } else if (e.ppLower && (e.ppLower === qRaw || e.normPP === qNorm)) {
          score = 2;
        } else if (
          e.verbLower.startsWith(qRaw) ||
          e.baseLower.startsWith(qRaw) ||
          (qNorm && (e.normVerb.startsWith(qNorm) || e.normBase.startsWith(qNorm))) ||
          (qNormStripped && qNormStripped.length >= 2 && e.normBase.startsWith(qNormStripped))
        ) {
          score = 3;
        } else if (e.zhSenses.includes(qRaw)) {
          score = 4;
        } else if (e.zhSenses.some((s) => s.startsWith(qRaw))) {
          score = 5;
        } else if (
          e.zhLower.indexOf(qRaw) !== -1 ||
          e.verbLower.indexOf(qRaw) !== -1 ||
          (qNorm && e.normVerb.indexOf(qNorm) !== -1) ||
          (e.ppLower && qNorm.length >= 2 && e.normPP.startsWith(qNorm))
        ) {
          score = 6;
        } else if (e.enLower.indexOf(qRaw) !== -1 || e.metaLower.indexOf(qRaw) !== -1) {
          score = 7;
        }

        if (score < 99) {
          scored.push({ v, score, lvlRank: e.lvlRank });
        }
      }

      scored.sort((a, b) => {
        if (a.score !== b.score) return a.score - b.score;
        if (a.lvlRank !== b.lvlRank) return a.lvlRank - b.lvlRank;
        if (a.v.core !== b.v.core) return a.v.core ? -1 : 1;
        if (a.v.base.length !== b.v.base.length) return a.v.base.length - b.v.base.length;
        return a.v.verb < b.v.verb ? -1 : a.v.verb > b.v.verb ? 1 : 0;
      });

      const items = [];
      const cap = Math.min(limit, scored.length);
      for (let i = 0; i < cap; i++) {
        items.push(scored[i].v);
      }
      return { total: scored.length, items };
    }

    function getActiveTenseIds() {
      if (settings.quizFormat === "full_matrix") {
        if (settings.fullMatrixScope === "all_25") {
          return conjDb.tenses.map((t) => t.id);
        }
        if (settings.fullMatrixScope === "all_personal") {
          return conjDb.tenses.filter((t) => t.personal).map((t) => t.id);
        }
      }
      return settings.tenses.slice();
    }

    function recordAttempt(verbObj, tenseId, personIdx, isCorrect, rawInput) {
      stats.total += 1;
      if (isCorrect) stats.correct += 1;

      const bump = (bucket, key) => {
        if (!bucket[key]) bucket[key] = { n: 0, c: 0 };
        bucket[key].n += 1;
        if (isCorrect) bucket[key].c += 1;
      };

      bump(stats.patterns, verbObj.pattern);
      bump(stats.families, verbObj.family);
      bump(stats.verbs, verbObj.verb);
      bump(stats.tenses, tenseId);

      if (!isCorrect) {
        const errKey = verbObj.verb + "|" + tenseId + "|" + personIdx;
        if (!stats.errors[errKey]) stats.errors[errKey] = { n: 0, last: "" };
        stats.errors[errKey].n += 1;
        stats.errors[errKey].last = rawInput || "（未填/跳过）";
      }
      saveStats();
    }

    return {
      QUIZ_FORMATS,
      SELECTION_MODES,
      TRAIT_FILTERS,
      patternById,
      familyById,
      verbByName,
      tenseById,
      moodById,
      levelCounts,
      difficultyCounts,
      groupCounts,
      patternVerbCounts,
      get settings() {
        return settings;
      },
      get stats() {
        return stats;
      },
      saveSettings,
      saveStats,
      resetSettings,
      resetStats,
      getFilteredVerbs,
      searchVerbs,
      getActiveTenseIds,
      recordAttempt,
    };
  }

  global.AppStore = { createStore };
})(typeof window !== "undefined" ? window : globalThis);
