/**
 * Application State, Multi-Angle Filter Engine & Learning Statistics Store (app/js/store.js)
 */
(function (global) {
  "use strict";

  const SETTINGS_KEY = "ede.settings.v2";
  const STATS_KEY = "ede.stats.v2";

  // Four exercise drill modes covering all user-requested combinations + symmetric person table:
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
      desc: "仅练家族中的派生词成员，将规律迁移至同族词汇",
    },
    {
      id: "C",
      name: "模式 C：混合挑战",
      desc: "范围内核心词与派生词全部随机混合，综合检验掌握度",
    },
  ];

  const TRAIT_FILTERS = [
    { id: "avoir", name: "avoir 助动词动词" },
    { id: "etre", name: "être 助动词（非代词式）" },
    { id: "pronominal", name: "代词式动词 (se / s')" },
    { id: "impersonal", name: "含无人称动词 (falloir / pleuvoir)" },
  ];

  function createStore(conjDb, lexDb) {
    const patternById = Object.fromEntries(conjDb.patterns.map((p) => [p.id, p]));
    const familyById = Object.fromEntries(lexDb.families.map((f) => [f.id, f]));
    const verbByName = Object.fromEntries(lexDb.verbs.map((v) => [v.verb, v]));
    const tenseById = Object.fromEntries(conjDb.tenses.map((t) => [t.id, t]));
    const moodById = Object.fromEntries(conjDb.moods.map((m) => [m.id, m]));

    function defaultSettings() {
      return {
        quizFormat: "single",
        fullMatrixScope: "selected", // "selected" | "all_personal" | "all_25"
        lockedVerb: "", // optional specific verb locked for focused drill
        mode: "C",
        tenses: ["present", "passe_compose", "imparfait", "futur", "conditionnel", "subjonctif"],
        persons: [0, 1, 2, 3, 4, 5],
        levels: lexDb.levels.slice(), // ["A1", "A2", "B1", "B2", "C1"]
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
        // Sanitize array references against current DB IDs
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

    function verbTraitTag(v) {
      if (v.pronominal) return "pronominal";
      if (v.aux === "être") return "etre";
      return "avoir";
    }

    /**
     * Multi-dimensional lexicon filter:
     * Filters by Selection Mode (A/B/C), CEFR Level, Difficulty, Grammatical Group,
     * Auxiliary/Pronominal Trait, Conjugation Pattern, Verb Family, and Keyword Search.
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
      const q = (settings.searchQuery || "").trim().toLowerCase();

      return lexDb.verbs.filter((v) => {
        if (!patternSet.has(v.pattern)) return false;
        if (!familySet.has(v.family)) return false;
        if (!levelSet.has(v.level)) return false;
        if (!diffSet.has(v.difficulty)) return false;
        if (!groupSet.has(v.group)) return false;
        if (v.impersonal && !allowImpersonal) return false;
        if (!traitSet.has(verbTraitTag(v))) return false;
        if (settings.mode === "A" && !v.core) return false;
        if (settings.mode === "B" && v.core) return false;
        if (q) {
          const fam = familyById[v.family];
          const pat = patternById[v.pattern];
          const hay = (
            v.verb +
            " " +
            v.zh +
            " " +
            (v.en || "") +
            " " +
            (fam ? fam.name : "") +
            " " +
            (pat ? pat.name : "")
          ).toLowerCase();
          if (hay.indexOf(q) === -1) return false;
        }
        return true;
      });
    }

    /**
     * Get active tense IDs for the current quiz format.
     */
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

    /**
     * Record first-attempt cell result into persistent statistics.
     */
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
      conjDb,
      lexDb,
      patternById,
      familyById,
      verbByName,
      tenseById,
      moodById,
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
      getActiveTenseIds,
      recordAttempt,
    };
  }

  global.AppStore = { createStore };
})(typeof window !== "undefined" ? window : globalThis);
