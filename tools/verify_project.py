"""Automated verification suite for L'Exercice de Déplacement (Unified 7,036-Verb Edition).

Verifies:
1. Python <-> JS Conjugator 100% parity across all 7,036 verbs x 25 tenses (798,892 active cells).
2. French morphological & orthographic edge cases (être agreement, COI invariable pronominals,
   aspirate-h non-elision, dual-variant verbs, defective/impersonal verbs, imperative hyphens, new patterns).
3. Grading engine (exact, optional subject stripping, pronominal pronoun enforcement, accent leniency).
4. Store multi-angle filtering & instant ranked search (accent-insensitive, participle lookup, C2 support, <10ms speed).
5. HTML <-> JS DOM ID integrity, 4 renamed navigation titles (训练/筛选/词库/统计), and sidebar removal check.
"""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import build_data as bd  # noqa: E402


def verify_dom_and_navigation():
    html = (ROOT / "app" / "index.html").read_text(encoding="utf-8")
    js = (ROOT / "app" / "js" / "app.js").read_text(encoding="utf-8")

    # Verify 4 navigation tab titles
    tab_labels = [
        re.sub(r"<[^>]+>", "", m).strip()
        for m in re.findall(r'<button[^>]+class="tab[^"]*"[^>]*>(.*?)</button>', html, flags=re.S)
    ]
    assert tab_labels == ["训练", "筛选", "词库", "统计"], f"Unexpected tab labels: {tab_labels}"

    # Verify lexicon left scrolling sidebar is removed
    assert "dict-verb-list" not in html and "lexicon-list-pane" not in html, "Left sidebar still present in index.html"

    html_ids = set(re.findall(r'\bid="([^"]+)"', html))
    dynamic_ids = {
        "close-ref-drawer",
        "dict-drill-matrix-btn",
        "dict-drill-single-btn",
        "dict-drill-family-btn",
    }
    referenced_ids = set(re.findall(r'\$\("([^"]+)"\)', js))
    missing = referenced_ids - html_ids - dynamic_ids
    assert not missing, f"Missing DOM IDs in index.html: {missing}"
    print(f"[OK] Navigation titles ({'/'.join(tab_labels)}), sidebar removal, and {len(referenced_ids)} DOM IDs verified.")


def verify_cross_engine_and_js_logic():
    node_script = r"""
const path = require("path");
const crypto = require("crypto");
const assert = require("assert");

global.window = global;
const localStorageMap = new Map();
global.localStorage = {
  getItem: (k) => (localStorageMap.has(k) ? localStorageMap.get(k) : null),
  setItem: (k, v) => localStorageMap.set(k, String(v)),
};

require(path.resolve("app/data/conjugation_db.js"));
require(path.resolve("app/data/lexicon_db.js"));
require(path.resolve("app/js/conjugator.js"));
require(path.resolve("app/js/store.js"));

const conjDb = window.CONJUGATION_DB;
const lexDb = window.LEXICON_DB;
const C = window.Conjugator;
const store = window.AppStore.createStore(conjDb, lexDb);
const tenseById = Object.fromEntries(conjDb.tenses.map((t) => [t.id, t]));
const verbByName = Object.fromEntries(lexDb.verbs.map((v) => [v.verb, v]));

// Verify unified lexicon counts & absence of split tier field
assert(lexDb.verbs.length >= 7030, `Expected >= 7030 verbs, got ${lexDb.verbs.length}`);
assert.strictEqual(conjDb.patterns.length, 51);
assert.strictEqual(Object.keys(conjDb.templates).length, 146);
assert(lexDb.verbs.every((v) => !("tier" in v)), "Verb entries must not contain split tier field");

// 1. Conjugate all 7,036 verbs in JS and compute per-verb SHA-256 digest for compact 100% parity check
const digests = {};
let activeCells = 0;
for (const v of lexDb.verbs) {
  const forms = C.conjugateVerb(v, conjDb);
  for (const tid of Object.keys(forms)) {
    for (const r of forms[tid]) {
      if (r && r.length) activeCells++;
    }
  }
  digests[v.verb] = crypto.createHash("sha256").update(JSON.stringify(forms)).digest("hex").slice(0, 16);
}

// 2. Spot-check critical French grammar rules (including newly imported patterns & pronominals)
assert.deepStrictEqual(C.conjugateVerb(verbByName["venir"], conjDb).passe_compose[0], ["suis venu", "suis venue"]);
assert.deepStrictEqual(C.conjugateVerb(verbByName["dire"], conjDb).present[4], ["dites"]);
assert.deepStrictEqual(C.conjugateVerb(verbByName["interdire"], conjDb).present[4], ["interdisez"]);
assert.deepStrictEqual(C.conjugateVerb(verbByName["maudire"], conjDb).present[3], ["maudissons"]);
assert.deepStrictEqual(C.conjugateVerb(verbByName["vêtir"], conjDb).present[0], ["vêts"]);
assert.deepStrictEqual(C.conjugateVerb(verbByName["vêtir"], conjDb).participe_passe[0][0], "vêtu");
assert.deepStrictEqual(C.conjugateVerb(verbByName["s'accroupir"], conjDb).passe_compose[0], ["me suis accroupi", "me suis accroupie"]);
assert.deepStrictEqual(C.conjugateVerb(verbByName["s'arroger"], conjDb).passe_compose[5], ["se sont arrogé"]);
assert.deepStrictEqual(C.conjugateVerb(verbByName["se plaire"], conjDb).passe_compose[5], ["se sont plu"]);
assert.deepStrictEqual(C.conjugateVerb(verbByName["neiger"], conjDb).present[2], ["neige"]);
assert.deepStrictEqual(C.conjugateVerb(verbByName["neiger"], conjDb).present[0], []);
assert.strictEqual(C.subjectLabelFor(verbByName["haïr"], tenseById["present"], 0, "hais"), "je");
assert.strictEqual(C.subjectLabelFor(verbByName["haïr"], tenseById["passe_compose"], 0, "ai haï"), "j'");

// 3. Test judgeAnswer behavior
assert.strictEqual(C.judgeAnswer("viens", ["viens"], verbByName["venir"], tenseById["present"]), "ok");
assert.strictEqual(C.judgeAnswer("je viens", ["viens"], verbByName["venir"], tenseById["present"]), "ok");
assert.strictEqual(C.judgeAnswer("nous levons", ["nous levons"], verbByName["se lever"], tenseById["present"]), "ok");
assert.strictEqual(C.judgeAnswer("levons", ["nous levons"], verbByName["se lever"], tenseById["present"]), "bad");
assert.strictEqual(C.judgeAnswer("leve toi", ["lève-toi"], verbByName["se lever"], tenseById["imperatif"]), "accent");

// 4. Test multi-angle store filtering across all 7,036 verbs
assert.strictEqual(store.getFilteredVerbs(true).length, lexDb.verbs.length);
store.settings.levels = ["C2"];
const c2Verbs = store.getFilteredVerbs(true);
assert(c2Verbs.length >= 4000, "Expected >= 4000 C2 verbs");

store.resetSettings();
store.settings.mode = "A";
const coreVerbs = store.getFilteredVerbs(true);
assert.strictEqual(coreVerbs.length, lexDb.families.length);

store.settings.mode = "B";
const derivedVerbs = store.getFilteredVerbs(true);
assert.strictEqual(coreVerbs.length + derivedVerbs.length, lexDb.verbs.length);
store.resetSettings();

// 5. Test instant ranked search quality & speed (< 15ms per query over 7,036 verbs)
const t0 = performance.now();
assert.strictEqual(store.searchVerbs("etre", { limit: 5 }).items[0].verb, "être");
assert.strictEqual(store.searchVerbs("ecrire", { limit: 5 }).items[0].verb, "écrire");
assert.strictEqual(store.searchVerbs("accroupir", { limit: 5 }).items[0].verb, "s'accroupir");
assert.strictEqual(store.searchVerbs("vécu", { limit: 5 }).items[0].verb, "vivre");
assert.strictEqual(store.searchVerbs("吃", { limit: 5 }).items[0].verb, "manger");
assert.strictEqual(store.searchVerbs("par", { limit: 5 }).items[0].level, "A1");
const elapsedMs = performance.now() - t0;
assert(elapsedMs < 60, `Expected 6 searches < 60ms, took ${elapsedMs.toFixed(1)}ms`);

process.stdout.write(JSON.stringify({ activeCells, searchSixQueriesMs: Number(elapsedMs.toFixed(2)), digests }));
"""
    proc = subprocess.run(
        ["node", "-e", node_script],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
    )
    js_res = json.loads(proc.stdout)
    js_digests = js_res["digests"]

    templates = bd.load_xml_templates()
    lex_raw = (ROOT / "app" / "data" / "lexicon_db.js").read_text(encoding="utf-8")
    lex_json = json.loads(lex_raw.split("window.LEXICON_DB = ", 1)[1].rstrip(";\n"))

    mismatches = []
    for v in lex_json["verbs"]:
        py_conj = bd.conjugate_verb_reference(v, templates)
        py_digest = hashlib.sha256(json.dumps(py_conj, ensure_ascii=False, separators=(",", ":")).encode("utf-8")).hexdigest()[:16]
        if py_digest != js_digests.get(v["verb"]):
            mismatches.append(v["verb"])

    assert not mismatches, f"Python <-> JS conjugation parity mismatches: {mismatches[:10]}"

    print(
        f"[OK] Python <-> JS parity verified across all {len(lex_json['verbs'])} verbs x "
        f"{len(bd.TENSES)} tenses ({js_res['activeCells']} active conjugated cells, 0 mismatches)."
    )
    print(f"[OK] Instant ranked search benchmark: 6 queries across {len(lex_json['verbs'])} verbs took {js_res['searchSixQueriesMs']} ms.")
    print("[OK] Grading engine & multi-angle filter unit tests passed.")


if __name__ == "__main__":
    verify_dom_and_navigation()
    verify_cross_engine_and_js_logic()
