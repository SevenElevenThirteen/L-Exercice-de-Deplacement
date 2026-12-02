"""Automated verification suite for L'Exercice de Déplacement.

Verifies:
1. Python <-> JS Conjugator 100% parity across all 385 verbs x 25 tenses.
2. French morphological & orthographic edge cases (être agreement, COI invariable pronominals,
   aspirate-h non-elision, dual-variant verbs, defective/impersonal verbs, imperative hyphens).
3. Grading engine (exact, optional subject stripping, pronominal pronoun enforcement, accent leniency).
4. Store multi-angle filtering (CEFR A1-C1, difficulty, group, pattern, family, mode A/B/C).
5. HTML <-> JS DOM ID integrity check (every $("id") in app.js exists in index.html).
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import build_data as bd  # noqa: E402


def verify_dom_ids():
    html = (ROOT / "app" / "index.html").read_text(encoding="utf-8")
    js = (ROOT / "app" / "js" / "app.js").read_text(encoding="utf-8")

    html_ids = set(re.findall(r'\bid="([^"]+)"', html))
    # Dynamic IDs created inside innerHTML during runtime:
    dynamic_ids = {
        "close-ref-drawer",
        "dict-drill-matrix-btn",
        "dict-drill-single-btn",
        "dict-drill-family-btn",
    }
    referenced_ids = set(re.findall(r'\$\("([^"]+)"\)', js))
    missing = referenced_ids - html_ids - dynamic_ids
    assert not missing, f"Missing DOM IDs in index.html: {missing}"
    print(f"[OK] DOM ID check passed ({len(referenced_ids)} referenced IDs verified).")


def verify_cross_engine_and_js_logic():
    node_script = r"""
const fs = require("fs");
const path = require("path");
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

// 1. Export all JS-conjugated forms for Python parity comparison
const allJsForms = {};
for (const v of lexDb.verbs) {
  allJsForms[v.verb] = C.conjugateVerb(v, conjDb);
}

// 2. Spot-check critical French grammar rules
assert.deepStrictEqual(allJsForms["venir"].passe_compose[0], ["suis venu", "suis venue"]);
assert.deepStrictEqual(allJsForms["dire"].present[4], ["dites"]);
assert.deepStrictEqual(allJsForms["interdire"].present[4], ["interdisez"]);
assert.deepStrictEqual(allJsForms["maudire"].present[3], ["maudissons"]);
assert.deepStrictEqual(allJsForms["voir"].futur[0], ["verrai"]);
assert.deepStrictEqual(allJsForms["prévoir"].futur[0], ["prévoirai"]);
assert.deepStrictEqual(allJsForms["envoyer"].futur[0], ["enverrai"]);
assert.deepStrictEqual(allJsForms["conclure"].participe_passe[0][0], "conclu");
assert.deepStrictEqual(allJsForms["inclure"].participe_passe[0][0], "inclus");
assert.deepStrictEqual(allJsForms["se plaire"].passe_compose[5], ["se sont plu"]);
assert.deepStrictEqual(allJsForms["se lever"].imperatif[1], ["lève-toi"]);
assert.deepStrictEqual(allJsForms["se lever"].imperatif_passe[1], []);
assert.strictEqual(C.subjectLabelFor(verbByName["haïr"], tenseById["present"], 0, "hais"), "je");
assert.strictEqual(C.subjectLabelFor(verbByName["haïr"], tenseById["passe_compose"], 0, "ai haï"), "j'");
assert.strictEqual(C.subjectLabelFor(verbByName["habiter"], tenseById["present"], 0, "habite"), "j'");
assert.strictEqual(C.subjectLabelFor(verbByName["s'habiller"], tenseById["present"], 0, "m'habille"), "je");

// 3. Test judgeAnswer behavior
assert.strictEqual(C.judgeAnswer("viens", ["viens"], verbByName["venir"], tenseById["present"]), "ok");
assert.strictEqual(C.judgeAnswer("je viens", ["viens"], verbByName["venir"], tenseById["present"]), "ok");
assert.strictEqual(C.judgeAnswer("qu'il vienne", ["vienne"], verbByName["venir"], tenseById["subjonctif"]), "ok");
assert.strictEqual(C.judgeAnswer("nous levons", ["nous levons"], verbByName["se lever"], tenseById["present"]), "ok");
assert.strictEqual(C.judgeAnswer("nous nous levons", ["nous levons"], verbByName["se lever"], tenseById["present"]), "ok");
assert.strictEqual(C.judgeAnswer("levons", ["nous levons"], verbByName["se lever"], tenseById["present"]), "bad");
assert.strictEqual(C.judgeAnswer("leve toi", ["lève-toi"], verbByName["se lever"], tenseById["imperatif"]), "accent");
assert.strictEqual(C.judgeAnswer("   ", ["viens"], verbByName["venir"], tenseById["present"]), "empty");

// 4. Test multi-angle store filtering
assert.strictEqual(store.getFilteredVerbs(true).length, lexDb.verbs.length);
store.settings.levels = ["C1"];
const c1Verbs = store.getFilteredVerbs(true);
assert(c1Verbs.length >= 40, "Expected >= 40 C1 verbs");
assert(c1Verbs.every((v) => v.level === "C1"));

store.resetSettings();
store.settings.mode = "A";
const coreVerbs = store.getFilteredVerbs(true);
assert.strictEqual(coreVerbs.length, lexDb.families.length);

store.settings.mode = "B";
const derivedVerbs = store.getFilteredVerbs(true);
assert.strictEqual(coreVerbs.length + derivedVerbs.length, lexDb.verbs.length);

store.resetSettings();
const venirFam = lexDb.families.find((f) => f.core === "venir");
store.settings.families = [venirFam.id];
assert.strictEqual(store.getFilteredVerbs(true).length, venirFam.members.length);

process.stdout.write(JSON.stringify(allJsForms));
"""
    proc = subprocess.run(
        ["node", "-e", node_script],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
    )
    js_forms = json.loads(proc.stdout)

    templates = bd.load_xml_templates()
    lex_raw = (ROOT / "app" / "data" / "lexicon_db.js").read_text(encoding="utf-8")
    lex_json = json.loads(lex_raw.split("window.LEXICON_DB = ", 1)[1].rstrip(";\n"))

    total_cells = 0
    for v in lex_json["verbs"]:
        py_conj = bd.conjugate_verb_reference(v, templates)
        js_conj = js_forms[v["verb"]]
        assert set(py_conj.keys()) == set(js_conj.keys()), v["verb"]
        for tid, py_rows in py_conj.items():
            assert py_rows == js_conj[tid], f"Mismatch on {v['verb']} / {tid}: py={py_rows} vs js={js_conj[tid]}"
            total_cells += sum(1 for r in py_rows if r)

    print(
        f"[OK] Python <-> JS parity verified across {len(lex_json['verbs'])} verbs x "
        f"{len(bd.TENSES)} tenses ({total_cells} active conjugated cells, 0 mismatches)."
    )
    print("[OK] Grading engine & multi-angle filter unit tests passed.")


if __name__ == "__main__":
    verify_dom_ids()
    verify_cross_engine_and_js_logic()
