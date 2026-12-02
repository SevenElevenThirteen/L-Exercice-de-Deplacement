/**
 * Main UI Controller (app/js/app.js)
 *
 * Implements:
 * 1. Four drill formats:
 *    - single (随机时态 · 随机人称)
 *    - tense_all_persons (随机时态 · 全部人称)
 *    - person_all_tenses (随机人称 · 全部时态)
 *    - full_matrix (全部时态 · 全部人称)
 * 2. Partial checking (仅检查填写部分的对错) + Full submission
 * 3. Multi-granularity answer reveal:
 *    - 展示全部答案
 *    - 展示一个时态所有人称的答案 (inline + reference drawer)
 *    - 展示一个人称所有变位的答案 (inline + reference drawer)
 * 4. Multi-angle lexicon filtering (CEFR A1-C1, Difficulty, Group, Trait, Pattern, Family, Keyword)
 * 5. Full 25-tense Verb & Pattern Dictionary + Diagnostic Learning Statistics
 */
(function () {
  "use strict";

  const conjDb = window.CONJUGATION_DB;
  const lexDb = window.LEXICON_DB;
  const C = window.Conjugator;
  const store = window.AppStore.createStore(conjDb, lexDb);

  const ACCENT_CHARS = [
    "é", "è", "ê", "ë", "à", "â", "ç", "î", "ï", "ô", "û", "ù", "ü", "œ", "'", "-",
  ];

  const $ = (id) => document.getElementById(id);

  let session = { n: 0, c: 0 };
  let current = null; // Current question object
  let lastVerbName = "";
  let activeInputEl = null;
  let settingsDirty = false;
  let selectedDictVerb = lexDb.verbs[0] ? lexDb.verbs[0].verb : "";

  function escapeHtml(s) {
    return String(s == null ? "" : s).replace(/[&<>"]/g, (ch) => ({
      "&": "&amp;",
      "<": "&lt;",
      ">": "&gt;",
      '"': "&quot;",
    }[ch]));
  }

  function toggleInArray(arr, val, shouldHave) {
    const idx = arr.indexOf(val);
    if (shouldHave && idx === -1) arr.push(val);
    if (!shouldHave && idx !== -1) arr.splice(idx, 1);
  }

  function weightedPick(items, weightFn) {
    const weights = items.map(weightFn);
    const sum = weights.reduce((a, b) => a + b, 0);
    let r = Math.random() * sum;
    for (let i = 0; i < items.length; i++) {
      r -= weights[i];
      if (r <= 0) return items[i];
    }
    return items[items.length - 1];
  }

  const randomPick = (arr) => arr[Math.floor(Math.random() * arr.length)];

  // =========================================================================
  // 1. QUESTION GENERATION & RENDERING (4 DRILL MODES)
  // =========================================================================

  function pickNextVerb(pool) {
    if (store.settings.lockedVerb && store.verbByName[store.settings.lockedVerb]) {
      return store.verbByName[store.settings.lockedVerb];
    }
    const candidates = pool.length > 1 ? pool.filter((v) => v.verb !== lastVerbName) : pool;
    return weightedPick(candidates, (v) => {
      const sv = store.stats.verbs[v.verb];
      if (!sv) return 2; // Slight boost for unseen verbs
      const misses = Math.max(0, sv.n - sv.c);
      return 1 + Math.min(5, misses * 1.5);
    });
  }

  function buildQuestion() {
    const pool = store.getFilteredVerbs(false);
    const activeTenses = store.getActiveTenseIds();
    const format = store.settings.quizFormat;

    updateSessionToolbar(pool, activeTenses);

    if (!pool.length || !activeTenses.length) {
      showEmptyState(true);
      current = null;
      return;
    }
    if ((format === "single" || format === "person_all_tenses") && !store.settings.persons.length) {
      showEmptyState(true);
      current = null;
      return;
    }

    // Try up to 25 times to pick a verb from pool that has valid slots under selected tenses/persons
    let chosen = null;
    for (let attempt = 0; attempt < 25; attempt++) {
      const v = attempt === 0 ? pickNextVerb(pool) : randomPick(pool);
      const forms = C.conjugateVerb(v, conjDb);
      const q = buildQuestionForVerb(v, forms, format, activeTenses);
      if (q && q.slotsDescriptor.length > 0) {
        chosen = q;
        break;
      }
    }

    if (!chosen) {
      showEmptyState(true);
      current = null;
      return;
    }

    showEmptyState(false);
    lastVerbName = chosen.verb.verb;
    current = chosen;
    renderCurrentQuestion();
  }

  function buildQuestionForVerb(verb, forms, format, activeTenses) {
    const slotsDescriptor = [];
    let focusTense = null;
    let focusPerson = null;

    if (format === "single") {
      const candidates = [];
      for (const tid of activeTenses) {
        const tMeta = store.tenseById[tid];
        if (!tMeta) continue;
        if (!tMeta.personal) {
          if (forms[tid] && forms[tid][0] && forms[tid][0].length) {
            candidates.push({ tid, p: 0 });
          }
        } else {
          for (const p of store.settings.persons) {
            if (forms[tid] && forms[tid][p] && forms[tid][p].length) {
              candidates.push({ tid, p });
            }
          }
        }
      }
      if (!candidates.length) return null;
      const picked = randomPick(candidates);
      focusTense = picked.tid;
      focusPerson = picked.p;
      slotsDescriptor.push({
        tenseId: focusTense,
        personIdx: focusPerson,
        accepted: forms[focusTense][focusPerson],
      });
    } else if (format === "tense_all_persons") {
      const validTenses = activeTenses.filter((tid) => {
        const rows = forms[tid];
        return rows && rows.some((r) => r && r.length > 0);
      });
      if (!validTenses.length) return null;
      focusTense = randomPick(validTenses);
      const tMeta = store.tenseById[focusTense];
      if (!tMeta.personal) {
        slotsDescriptor.push({
          tenseId: focusTense,
          personIdx: 0,
          accepted: forms[focusTense][0],
        });
      } else {
        for (let p = 0; p < 6; p++) {
          if (forms[focusTense][p] && forms[focusTense][p].length) {
            slotsDescriptor.push({
              tenseId: focusTense,
              personIdx: p,
              accepted: forms[focusTense][p],
            });
          }
        }
      }
    } else if (format === "person_all_tenses") {
      const personalTenses = activeTenses.filter((tid) => store.tenseById[tid] && store.tenseById[tid].personal);
      const validPersons = store.settings.persons.filter((p) =>
        personalTenses.some((tid) => forms[tid] && forms[tid][p] && forms[tid][p].length)
      );
      if (!validPersons.length) return null;
      focusPerson = randomPick(validPersons);
      for (const tid of personalTenses) {
        if (forms[tid] && forms[tid][focusPerson] && forms[tid][focusPerson].length) {
          slotsDescriptor.push({
            tenseId: tid,
            personIdx: focusPerson,
            accepted: forms[tid][focusPerson],
          });
        }
      }
    } else {
      // full_matrix: all active tenses x all applicable persons
      for (const tid of activeTenses) {
        const tMeta = store.tenseById[tid];
        if (!tMeta) continue;
        if (!tMeta.personal) {
          if (forms[tid] && forms[tid][0] && forms[tid][0].length) {
            slotsDescriptor.push({
              tenseId: tid,
              personIdx: 0,
              accepted: forms[tid][0],
            });
          }
        } else {
          for (let p = 0; p < 6; p++) {
            if (forms[tid] && forms[tid][p] && forms[tid][p].length) {
              slotsDescriptor.push({
                tenseId: tid,
                personIdx: p,
                accepted: forms[tid][p],
              });
            }
          }
        }
      }
    }

    return {
      verb,
      forms,
      format,
      activeTenses,
      focusTense,
      focusPerson,
      slotsDescriptor,
      slots: [],
      slotByKey: Object.create(null),
      singleDone: false,
    };
  }

  function showEmptyState(isEmpty) {
    $("empty-hint").classList.toggle("hidden", !isEmpty);
    $("quiz-card").classList.toggle("hidden", isEmpty);
  }

  function updateSessionToolbar(pool, activeTenses) {
    const modeMeta = store.SELECTION_MODES.find((m) => m.id === store.settings.mode);
    $("active-mode-pill").textContent = modeMeta ? modeMeta.name : "";
    const unlockedPool = store.getFilteredVerbs(true);
    $("active-pool-info").textContent = `筛选词池 ${unlockedPool.length} 词 · 已选 ${store.settings.tenses.length} 时态`;
    $("nav-scope-badge").textContent = `${unlockedPool.length}`;
    $("session-score").textContent = `本轮 ${session.c} / ${session.n}`;

    // Update format cards active state
    document.querySelectorAll(".format-card").forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.format === store.settings.quizFormat);
    });

    // Show matrix scope selector only in full_matrix mode
    $("matrix-scope-wrap").classList.toggle("hidden", store.settings.quizFormat !== "full_matrix");
    $("matrix-scope-select").value = store.settings.fullMatrixScope;

    // Populate lock-verb dropdown with current unlocked pool (plus locked verb if outside pool)
    const lockSel = $("lock-verb-select");
    const locked = store.settings.lockedVerb;
    const opts = ['<option value="">🎲 范围内智能随机抽词</option>'];
    const listVerbs = unlockedPool.slice().sort((a, b) => a.verb.localeCompare(b.verb, "fr"));
    if (locked && store.verbByName[locked] && !listVerbs.some((v) => v.verb === locked)) {
      const lv = store.verbByName[locked];
      opts.push(`<option value="${escapeHtml(lv.verb)}">📌 ${escapeHtml(lv.verb)}（${escapeHtml(lv.zh)}）</option>`);
    }
    for (const v of listVerbs) {
      opts.push(`<option value="${escapeHtml(v.verb)}">${escapeHtml(v.verb)} · ${escapeHtml(v.zh)} [${v.level}]</option>`);
    }
    lockSel.innerHTML = opts.join("");
    lockSel.value = locked || "";
    $("unlock-verb-btn").classList.toggle("hidden", !locked);
  }

  function renderCurrentQuestion() {
    const { verb, format, focusTense, focusPerson } = current;
    const pat = store.patternById[verb.pattern];
    const fam = store.familyById[verb.family];
    const diffNames = { 1: "规则动词", 2: "特殊变化", 3: "高度不规则" };

    // Header badges
    const badges = [
      `<span class="pill pill-blue" title="变位模型">${escapeHtml(pat.name)}</span>`,
      `<span class="pill pill-purple" title="动词家族">${escapeHtml(fam.name)}</span>`,
      `<span class="pill pill-green">${escapeHtml(verb.level)}</span>`,
      `<span class="pill pill-amber">${escapeHtml(diffNames[verb.difficulty])}</span>`,
    ];
    if (verb.pronominal) {
      badges.push(`<span class="pill pill-blue">代词式 · 助动词 être${verb.ppAgree ? "" : "（分词不配合）"}</span>`);
    } else if (verb.aux === "être") {
      badges.push(`<span class="pill pill-blue">助动词 être</span>`);
    }
    if (verb.impersonal) {
      badges.push(`<span class="pill pill-amber">无人称动词</span>`);
    }
    $("quiz-badges").innerHTML = badges.join("");

    $("q-verb").textContent = verb.verb;
    $("q-zh").textContent = verb.zh + (verb.en ? ` (${verb.en})` : "");

    // Rule callout content (hidden until toggled)
    $("q-rule-box").innerHTML =
      `<b>模型规律：</b>${escapeHtml(pat.rule)}<br>` +
      `<b>词干速览：</b>${escapeHtml(C.buildStemSummary(verb, conjDb))}`;
    $("q-rule-box").classList.add("hidden");

    // Target prompt subtitle
    let targetText = "";
    if (format === "single") {
      const tm = store.tenseById[focusTense];
      targetText = `${tm.name}（${tm.zh}）`;
    } else if (format === "tense_all_persons") {
      const tm = store.tenseById[focusTense];
      targetText = `${tm.name}（${tm.zh}） · 填写全部人称`;
    } else if (format === "person_all_tenses") {
      targetText = `人称：${C.PERSONS_LABEL[focusPerson]} · 填写各时态变位`;
    } else {
      targetText = `全时态 × 全人称总表（共 ${current.slotsDescriptor.length} 空）`;
    }
    $("q-prompt-target").textContent = targetText;

    // Reset feedback & reference drawer
    $("quiz-feedback").className = "feedback-banner hidden";
    $("reference-drawer").className = "reference-drawer hidden";
    $("submit-all-btn").textContent = format === "single" ? "提交（Enter）" : "提交全题";

    // Build workspace DOM & bind slot objects
    current.slots = [];
    current.slotByKey = Object.create(null);
    current.singleDone = false;

    const ws = $("quiz-workspace");
    ws.innerHTML = "";

    if (format === "single") {
      renderSingleWorkspace(ws);
    } else if (format === "tense_all_persons") {
      renderTenseAllPersonsWorkspace(ws);
    } else if (format === "person_all_tenses") {
      renderPersonAllTensesWorkspace(ws);
    } else {
      renderFullMatrixWorkspace(ws);
    }

    populateRevealSelectors();

    if (current.slots.length > 0) {
      activeInputEl = current.slots[0].inputEl;
      activeInputEl.focus();
    }
  }

  function registerSlot({ tenseId, personIdx, accepted, inputEl, noteEl }) {
    const tenseMeta = store.tenseById[tenseId];
    const subject = C.subjectLabelFor(current.verb, tenseMeta, personIdx, accepted[0]);
    const key = tenseId + "|" + personIdx;
    const slot = {
      key,
      tenseId,
      tenseMeta,
      personIdx,
      accepted,
      subject,
      inputEl,
      noteEl,
      recorded: false,
      revealed: false,
    };

    inputEl.addEventListener("focus", () => {
      activeInputEl = inputEl;
    });

    inputEl.addEventListener("input", () => {
      // Clear previous check styling when user edits again so they can freely retry
      if (!slot.revealed) {
        inputEl.classList.remove("state-ok", "state-warn", "state-bad");
        if (noteEl) {
          noteEl.textContent = "";
          noteEl.className = "cell-note";
        }
      }
    });

    inputEl.addEventListener("keydown", (e) => {
      if ((e.ctrlKey || e.metaKey) && e.key === "Enter") {
        e.preventDefault();
        checkFilledOnly();
        return;
      }
      if (e.key === "Enter" && current.format !== "single") {
        e.preventDefault();
        const idx = current.slots.indexOf(slot);
        if (idx >= 0 && idx < current.slots.length - 1) {
          current.slots[idx + 1].inputEl.focus();
        } else {
          checkFilledOnly();
        }
      }
    });

    current.slots.push(slot);
    current.slotByKey[key] = slot;
    return slot;
  }

  function renderSingleWorkspace(ws) {
    const desc = current.slotsDescriptor[0];
    const tMeta = store.tenseById[desc.tenseId];
    const subj = C.subjectLabelFor(current.verb, tMeta, desc.personIdx, desc.accepted[0]);

    const box = document.createElement("div");
    box.className = "single-slot-box";

    const line = document.createElement("div");
    line.className = "single-line";

    const subjSpan = document.createElement("span");
    subjSpan.className = "single-subject";
    subjSpan.textContent = tMeta.personal ? subj : `（${tMeta.zh}）`;

    const input = document.createElement("input");
    input.type = "text";
    input.className = "conj-input";
    input.spellcheck = false;
    input.autocapitalize = "off";
    input.placeholder = tMeta.mood === "imperatif" ? "输入肯定命令式变位…" : "输入动词变位形式…";

    const note = document.createElement("div");
    note.className = "cell-note";
    note.style.marginTop = "6px";

    line.append(subjSpan, input);
    box.append(line, note);
    ws.append(box);

    registerSlot({
      tenseId: desc.tenseId,
      personIdx: desc.personIdx,
      accepted: desc.accepted,
      inputEl: input,
      noteEl: note,
    });
  }

  function renderTenseAllPersonsWorkspace(ws) {
    const tMeta = store.tenseById[current.focusTense];
    const grid = document.createElement("div");
    grid.className = "slots-grid";

    for (const desc of current.slotsDescriptor) {
      const subj = C.subjectLabelFor(current.verb, tMeta, desc.personIdx, desc.accepted[0]);
      const item = document.createElement("div");
      item.className = "slot-item";

      const row = document.createElement("div");
      row.className = "slot-row";

      const lbl = document.createElement("span");
      lbl.className = "slot-label";
      lbl.innerHTML = tMeta.personal
        ? `${escapeHtml(subj)} <span class="slot-sub-label">${escapeHtml(C.PERSONS_LABEL[desc.personIdx])}</span>`
        : `${escapeHtml(tMeta.name)} <span class="slot-sub-label">${escapeHtml(tMeta.zh)}</span>`;

      const input = document.createElement("input");
      input.type = "text";
      input.className = "conj-input";
      input.spellcheck = false;
      input.autocapitalize = "off";
      input.placeholder = "填写变位…";

      const peek = document.createElement("button");
      peek.type = "button";
      peek.className = "peek-btn";
      peek.title = "查看此格答案";
      peek.textContent = "👁";

      const note = document.createElement("div");
      note.className = "cell-note";

      row.append(lbl, input, peek);
      item.append(row, note);
      grid.append(item);

      const slot = registerSlot({
        tenseId: desc.tenseId,
        personIdx: desc.personIdx,
        accepted: desc.accepted,
        inputEl: input,
        noteEl: note,
      });
      peek.addEventListener("click", () => revealSingleSlot(slot, true));
    }
    ws.append(grid);
  }

  function renderPersonAllTensesWorkspace(ws) {
    const grid = document.createElement("div");
    grid.className = "slots-grid person-mode-grid";

    for (const desc of current.slotsDescriptor) {
      const tMeta = store.tenseById[desc.tenseId];
      const subj = C.subjectLabelFor(current.verb, tMeta, desc.personIdx, desc.accepted[0]);

      const item = document.createElement("div");
      item.className = "slot-item";

      const row = document.createElement("div");
      row.className = "slot-row";

      const lbl = document.createElement("span");
      lbl.className = "slot-label";
      lbl.innerHTML =
        `${escapeHtml(tMeta.name)}` +
        `<span class="slot-sub-label">${escapeHtml(tMeta.zh)} · ${escapeHtml(subj)}</span>`;

      const input = document.createElement("input");
      input.type = "text";
      input.className = "conj-input";
      input.spellcheck = false;
      input.autocapitalize = "off";
      input.placeholder = `${subj} …`;

      const peek = document.createElement("button");
      peek.type = "button";
      peek.className = "peek-btn";
      peek.title = "查看此格答案";
      peek.textContent = "👁";

      const note = document.createElement("div");
      note.className = "cell-note";

      row.append(lbl, input, peek);
      item.append(row, note);
      grid.append(item);

      const slot = registerSlot({
        tenseId: desc.tenseId,
        personIdx: desc.personIdx,
        accepted: desc.accepted,
        inputEl: input,
        noteEl: note,
      });
      peek.addEventListener("click", () => revealSingleSlot(slot, true));
    }
    ws.append(grid);
  }

  function renderFullMatrixWorkspace(ws) {
    const personalTenses = current.activeTenses.filter(
      (tid) => store.tenseById[tid] && store.tenseById[tid].personal
    );
    const impersonalTenses = current.activeTenses.filter(
      (tid) => store.tenseById[tid] && !store.tenseById[tid].personal
    );

    if (personalTenses.length > 0) {
      const scroll = document.createElement("div");
      scroll.className = "matrix-scroll";

      const table = document.createElement("table");
      table.className = "matrix-table";

      // Table Header: 6 persons with per-person reveal button!
      const thead = document.createElement("thead");
      const headTr = document.createElement("tr");
      const cornerTh = document.createElement("th");
      cornerTh.textContent = "语式 / 时态";
      headTr.append(cornerTh);

      for (let p = 0; p < 6; p++) {
        const th = document.createElement("th");
        const wrap = document.createElement("div");
        wrap.className = "col-person-head";
        const span = document.createElement("span");
        span.textContent = C.PERSONS_SHORT[p];
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "mini-reveal-btn";
        btn.textContent = "看答案";
        btn.title = `展示 ${C.PERSONS_LABEL[p]} 的所有变位答案`;
        btn.addEventListener("click", () => revealPersonAnswers(p));
        wrap.append(span, btn);
        th.append(wrap);
        headTr.append(th);
      }
      thead.append(headTr);
      table.append(thead);

      const tbody = document.createElement("tbody");
      let currentMood = "";

      for (const tid of personalTenses) {
        const tMeta = store.tenseById[tid];
        const rowForms = current.forms[tid];
        if (!rowForms || !rowForms.some((f) => f && f.length)) continue;

        if (tMeta.mood !== currentMood) {
          currentMood = tMeta.mood;
          const mMeta = store.moodById[currentMood];
          const mTr = document.createElement("tr");
          mTr.className = "mood-group-row";
          const mTd = document.createElement("td");
          mTd.colSpan = 7;
          mTd.textContent = `${mMeta.name} · ${mMeta.zh}`;
          mTr.append(mTd);
          tbody.append(mTr);
        }

        const tr = document.createElement("tr");
        const headTd = document.createElement("td");
        headTd.className = "tense-row-head";
        headTd.innerHTML =
          `<span class="t-fr">${escapeHtml(tMeta.name)}</span>` +
          `<span class="t-zh">${escapeHtml(tMeta.zh)}</span>`;
        const rowBtn = document.createElement("button");
        rowBtn.type = "button";
        rowBtn.className = "mini-reveal-btn";
        rowBtn.textContent = "显示本时态";
        rowBtn.addEventListener("click", () => revealTenseAnswers(tid));
        headTd.append(rowBtn);
        tr.append(headTd);

        for (let p = 0; p < 6; p++) {
          const td = document.createElement("td");
          const cellForms = rowForms[p];
          if (!cellForms || !cellForms.length) {
            td.className = "na-cell";
            td.textContent = "—";
          } else {
            const cellWrap = document.createElement("div");
            cellWrap.className = "matrix-cell-wrap";
            const subj = C.subjectLabelFor(current.verb, tMeta, p, cellForms[0]);
            const subjHint = document.createElement("span");
            subjHint.className = "matrix-subj-hint";
            subjHint.textContent = subj;

            const input = document.createElement("input");
            input.type = "text";
            input.className = "conj-input";
            input.spellcheck = false;
            input.autocapitalize = "off";

            const note = document.createElement("div");
            note.className = "cell-note";

            cellWrap.append(subjHint, input, note);
            td.append(cellWrap);

            registerSlot({
              tenseId: tid,
              personIdx: p,
              accepted: cellForms,
              inputEl: input,
              noteEl: note,
            });
          }
          tr.append(td);
        }
        tbody.append(tr);
      }

      table.append(tbody);
      scroll.append(table);
      ws.append(scroll);
    }

    // Optional Non-Personal Forms section below matrix
    const validImpersonal = impersonalTenses.filter(
      (tid) => current.forms[tid] && current.forms[tid][0] && current.forms[tid][0].length
    );
    if (validImpersonal.length > 0) {
      const box = document.createElement("div");
      box.className = "impersonal-matrix-box";
      box.innerHTML = `<h4>非人称语式（Infinitif · Participe · Gérondif）</h4>`;
      const grid = document.createElement("div");
      grid.className = "slots-grid";

      for (const tid of validImpersonal) {
        const tMeta = store.tenseById[tid];
        const accepted = current.forms[tid][0];
        const item = document.createElement("div");
        item.className = "slot-item";
        const row = document.createElement("div");
        row.className = "slot-row";
        const lbl = document.createElement("span");
        lbl.className = "slot-label";
        lbl.innerHTML = `${escapeHtml(tMeta.name)}<span class="slot-sub-label">${escapeHtml(tMeta.zh)}</span>`;

        const input = document.createElement("input");
        input.type = "text";
        input.className = "conj-input";
        input.spellcheck = false;
        input.autocapitalize = "off";

        const peek = document.createElement("button");
        peek.type = "button";
        peek.className = "peek-btn";
        peek.textContent = "👁";

        const note = document.createElement("div");
        note.className = "cell-note";

        row.append(lbl, input, peek);
        item.append(row, note);
        grid.append(item);

        const slot = registerSlot({
          tenseId: tid,
          personIdx: 0,
          accepted,
          inputEl: input,
          noteEl: note,
        });
        peek.addEventListener("click", () => revealSingleSlot(slot, true));
      }
      box.append(grid);
      ws.append(box);
    }
  }

  function populateRevealSelectors() {
    if (!current) return;
    const tSel = $("reveal-tense-select");
    const pSel = $("reveal-person-select");

    // List all tenses that have forms for current.verb (prioritizing active/focus tense)
    const availableTenses = conjDb.tenses.filter(
      (t) => current.forms[t.id] && current.forms[t.id].some((r) => r && r.length)
    );
    tSel.innerHTML = availableTenses
      .map((t) => `<option value="${t.id}">${escapeHtml(t.name)}（${escapeHtml(t.zh)}）</option>`)
      .join("");
    if (current.focusTense && availableTenses.some((t) => t.id === current.focusTense)) {
      tSel.value = current.focusTense;
    } else if (current.activeTenses[0]) {
      tSel.value = current.activeTenses[0];
    }

    pSel.innerHTML = C.PERSONS_LABEL.map(
      (lbl, idx) => `<option value="${idx}">${escapeHtml(lbl)}</option>`
    ).join("");
    if (current.focusPerson != null) {
      pSel.value = String(current.focusPerson);
    } else if (current.verb.impersonal) {
      pSel.value = "2";
    }
  }

  // =========================================================================
  // 2. PARTIAL CHECKING, FULL GRADING & MULTI-GRANULARITY ANSWER REVEAL
  // =========================================================================

  function evaluateSlot(slot, revealOnWrong) {
    const raw = slot.inputEl.value;
    const res = C.judgeAnswer(raw, slot.accepted, current.verb, slot.tenseMeta);
    if (res === "empty") return "empty";

    const isCorrect = res === "ok" || (res === "accent" && store.settings.accentLenient);

    if (!slot.recorded && !slot.revealed) {
      slot.recorded = true;
      store.recordAttempt(current.verb, slot.tenseId, slot.personIdx, isCorrect, raw.trim());
      session.n += 1;
      if (isCorrect) session.c += 1;
      $("session-score").textContent = `本轮 ${session.c} / ${session.n}`;
    }

    slot.inputEl.classList.remove("state-ok", "state-warn", "state-bad", "state-revealed");

    if (res === "ok") {
      slot.inputEl.classList.add("state-ok");
      if (slot.noteEl) {
        const alts = slot.accepted.slice(1);
        slot.noteEl.className = "cell-note ok";
        slot.noteEl.textContent = "✓ 正确" + (alts.length ? `（亦可：${alts.slice(0, 2).join(" / ")}）` : "");
      }
      return "ok";
    }

    if (res === "accent") {
      slot.inputEl.classList.add(isCorrect ? "state-ok" : "state-warn");
      if (slot.noteEl) {
        slot.noteEl.className = "cell-note warn";
        slot.noteEl.textContent = isCorrect
          ? `✓ 算对（标准拼写：${slot.accepted[0]}）`
          : revealOnWrong
            ? `△ 重音/连字符有误 → ${slot.accepted[0]}`
            : "△ 字母基本正确，请检查重音符号或连字符";
      }
      return isCorrect ? "ok_warn" : "warn";
    }

    slot.inputEl.classList.add("state-bad");
    if (slot.noteEl) {
      slot.noteEl.className = "cell-note bad";
      slot.noteEl.textContent = revealOnWrong
        ? `✗ 正解：${slot.accepted[0]}`
        : "✗ 有误（可继续修改，或点答案按钮查看）";
    }
    return "bad";
  }

  /**
   * 仅检查用户已填写部分的对错（空白格不判错、不剧透、保持可编辑）
   */
  function checkFilledOnly() {
    if (!current) return;
    const filled = current.slots.filter((s) => !s.revealed && s.inputEl.value.trim() !== "");
    const fb = $("quiz-feedback");

    if (filled.length === 0) {
      fb.className = "feedback-banner info";
      fb.innerHTML =
        "提示：当前还没有填写任何未揭晓的空格。请先在任意输入框填写变位后再点击<b>「仅检查已填部分」</b>，或使用下方按钮展示指定时态/人称答案。";
      return;
    }

    let okCount = 0;
    let warnCount = 0;
    let badCount = 0;

    for (const slot of filled) {
      const outcome = evaluateSlot(slot, false);
      if (outcome === "ok") okCount++;
      else if (outcome === "ok_warn" || outcome === "warn") warnCount++;
      else if (outcome === "bad") badCount++;
    }

    const totalSlots = current.slots.length;
    const untouched = current.slots.filter((s) => !s.revealed && s.inputEl.value.trim() === "").length;

    const tone = badCount > 0 ? "bad" : warnCount > 0 ? "warn" : "ok";
    fb.className = "feedback-banner " + tone;
    fb.innerHTML =
      `<b>局部检查结果：</b>已检查 <b>${filled.length}</b> / ${totalSlots} 空 —— ` +
      `✓ 正确 <b>${okCount}</b>` +
      (warnCount ? ` · △ 重音提醒 <b>${warnCount}</b>` : "") +
      (badCount ? ` · ✗ 有误 <b>${badCount}</b>` : "") +
      (untouched ? ` · 尚有 <b>${untouched}</b> 空未填（可继续作答）` : " · 已全部填完！");

    if (current.format === "single" && badCount === 0 && warnCount === 0 && okCount === 1) {
      current.singleDone = true;
      $("submit-all-btn").textContent = "下一题（Enter）";
    }
  }

  /**
   * 提交全题（所有空格统一判分并展示错漏项答案）
   */
  function submitFullQuestion() {
    if (!current) return;
    if (current.format === "single" && current.singleDone) {
      buildQuestion();
      return;
    }

    // In single mode, if empty, focus input instead of accidentally submitting empty
    if (current.format === "single" && current.slots[0].inputEl.value.trim() === "") {
      current.slots[0].inputEl.focus();
      return;
    }

    let okCount = 0;
    let badCount = 0;

    for (const slot of current.slots) {
      if (slot.revealed) continue;
      const raw = slot.inputEl.value.trim();
      if (!raw) {
        if (!slot.recorded) {
          slot.recorded = true;
          store.recordAttempt(current.verb, slot.tenseId, slot.personIdx, false, "（未填）");
          session.n += 1;
          $("session-score").textContent = `本轮 ${session.c} / ${session.n}`;
        }
        revealSingleSlot(slot, false);
        badCount++;
      } else {
        const outcome = evaluateSlot(slot, true);
        if (outcome === "ok" || outcome === "ok_warn") okCount++;
        else badCount++;
      }
    }

    const fb = $("quiz-feedback");
    const pat = store.patternById[current.verb.pattern];
    fb.className = "feedback-banner " + (badCount === 0 ? "ok" : "bad");
    fb.innerHTML =
      `<div><b>整题批改完成：</b>共 ${current.slots.length} 空，答对 <b>${okCount}</b> 空` +
      (badCount ? `，错/漏 <b>${badCount}</b> 空（已在对应格标出正解）` : "，全部正确！") +
      `</div>` +
      (badCount > 0
        ? `<div style="margin-top:6px;font-size:13px;color:#475467;"><b>词干规律提示：</b>${escapeHtml(pat.rule)} · ${escapeHtml(C.buildStemSummary(current.verb, conjDb))}</div>`
        : "");

    if (current.format === "single") {
      current.singleDone = true;
      $("submit-all-btn").textContent = "下一题（Enter）";
      $("submit-all-btn").focus();
    }
  }

  function revealSingleSlot(slot, showBanner) {
    slot.revealed = true;
    const raw = slot.inputEl.value.trim();
    const std = slot.accepted[0];
    const alts = slot.accepted.slice(1);

    if (!raw) {
      slot.inputEl.value = std;
      slot.inputEl.classList.remove("state-ok", "state-warn", "state-bad");
      slot.inputEl.classList.add("state-revealed");
      if (slot.noteEl) {
        slot.noteEl.className = "cell-note rev";
        slot.noteEl.textContent = alts.length ? `已展示（亦可：${alts.slice(0, 2).join(" / ")}）` : "已展示标准答案";
      }
    } else {
      // Preserve user's typed text for comparison and show answer clearly in noteEl
      const res = C.judgeAnswer(raw, slot.accepted, current.verb, slot.tenseMeta);
      slot.inputEl.classList.remove("state-ok", "state-warn", "state-bad", "state-revealed");
      slot.inputEl.classList.add(res === "ok" ? "state-ok" : "state-bad");
      if (slot.noteEl) {
        slot.noteEl.className = "cell-note " + (res === "ok" ? "ok" : "rev");
        slot.noteEl.textContent =
          `答案：${std}` + (alts.length ? `（或 ${alts.slice(0, 2).join(" / ")}）` : "");
      }
    }

    if (showBanner && current.format === "single") {
      current.singleDone = true;
      $("submit-all-btn").textContent = "下一题（Enter）";
    }
  }

  /**
   * 展示全部答案
   */
  function revealAllAnswers() {
    if (!current) return;
    for (const slot of current.slots) {
      revealSingleSlot(slot, false);
    }
    if (current.format === "single") {
      current.singleDone = true;
      $("submit-all-btn").textContent = "下一题（Enter）";
    }
    const pat = store.patternById[current.verb.pattern];
    const fb = $("quiz-feedback");
    fb.className = "feedback-banner info";
    fb.innerHTML =
      `<b>已展示本题全部标准答案</b>（共 ${current.slots.length} 空）。` +
      `<div style="margin-top:4px;font-size:13px;">${escapeHtml(pat.rule)}</div>`;

    // In single mode, also show full active-tenses summary in drawer so "全部答案" gives full context
    if (current.format === "single") {
      renderTenseDrawer(current.focusTense);
    }
  }

  /**
   * 展示一个时态所有人称的答案（同步揭晓题面对应格 + 展开该时态全人称对照表）
   */
  function revealTenseAnswers(tenseId) {
    if (!current) return;
    let revealedInQuiz = 0;
    for (const slot of current.slots) {
      if (slot.tenseId === tenseId) {
        revealSingleSlot(slot, false);
        revealedInQuiz++;
      }
    }
    if (current.format === "single" && revealedInQuiz > 0) {
      current.singleDone = true;
      $("submit-all-btn").textContent = "下一题（Enter）";
    }
    renderTenseDrawer(tenseId);
  }

  function renderTenseDrawer(tenseId) {
    const tMeta = store.tenseById[tenseId];
    const rows = current.forms[tenseId] || [];
    const drawer = $("reference-drawer");

    const itemsHtml = [];
    if (!tMeta.personal) {
      const f = rows[0] || [];
      itemsHtml.push(
        `<div class="ref-item highlight">${escapeHtml(f.length ? f.join(" / ") : "—")}</div>`
      );
    } else {
      for (let p = 0; p < 6; p++) {
        const f = rows[p] || [];
        const isFocus = current.focusPerson === p && current.focusTense === tenseId;
        const fullText = f.length
          ? C.formatFullForm(current.verb, tMeta, p, f[0]) +
            (f.length > 1 ? ` （或 ${f.slice(1, 3).join(" / ")}）` : "")
          : `${C.PERSONS_SHORT[p]} : —`;
        itemsHtml.push(
          `<div class="ref-item ${isFocus ? "highlight" : ""}">${escapeHtml(fullText)}</div>`
        );
      }
    }

    drawer.className = "reference-drawer";
    drawer.innerHTML =
      `<h4><span>📖 时态全人称答案：${escapeHtml(current.verb.verb)} · ${escapeHtml(tMeta.name)}（${escapeHtml(tMeta.zh)}）</span>` +
      `<button type="button" class="btn-xs" id="close-ref-drawer">收起 ✕</button></h4>` +
      `<div class="card-note">构成规则：${escapeHtml(tMeta.formula)}</div>` +
      `<div class="ref-grid">${itemsHtml.join("")}</div>`;

    $("close-ref-drawer").addEventListener("click", () => {
      drawer.classList.add("hidden");
    });
  }

  /**
   * 展示一个人称所有变位的答案（同步揭晓题面对应列/格 + 展开该人称跨全部时态变位表）
   */
  function revealPersonAnswers(personIdx) {
    if (!current) return;
    let revealedInQuiz = 0;
    for (const slot of current.slots) {
      if (slot.tenseMeta.personal && slot.personIdx === personIdx) {
        revealSingleSlot(slot, false);
        revealedInQuiz++;
      }
    }
    if (current.format === "single" && revealedInQuiz > 0) {
      current.singleDone = true;
      $("submit-all-btn").textContent = "下一题（Enter）";
    }
    renderPersonDrawer(personIdx);
  }

  function renderPersonDrawer(personIdx) {
    const drawer = $("reference-drawer");
    const activeSet = new Set(current.activeTenses);
    const itemsHtml = [];

    for (const tMeta of conjDb.tenses) {
      if (!tMeta.personal) continue;
      const cell = current.forms[tMeta.id] ? current.forms[tMeta.id][personIdx] : [];
      const text = cell && cell.length
        ? C.formatFullForm(current.verb, tMeta, personIdx, cell[0])
        : "—（无此人称形式）";
      const hl = activeSet.has(tMeta.id) ? "highlight" : "";
      itemsHtml.push(
        `<div class="ref-item ${hl}">` +
          `<div style="font-size:11px;color:#667085;">${escapeHtml(tMeta.name)} · ${escapeHtml(tMeta.zh)}</div>` +
          `<div>${escapeHtml(text)}</div>` +
        `</div>`
      );
    }

    drawer.className = "reference-drawer";
    drawer.innerHTML =
      `<h4><span>👤 单人称全时态答案：${escapeHtml(current.verb.verb)} — ${escapeHtml(C.PERSONS_LABEL[personIdx])}</span>` +
      `<button type="button" class="btn-xs" id="close-ref-drawer">收起 ✕</button></h4>` +
      `<div class="card-note">蓝色高亮项为当前练习范围内的时态，其余为参考时态。</div>` +
      `<div class="ref-grid">${itemsHtml.join("")}</div>`;

    $("close-ref-drawer").addEventListener("click", () => {
      drawer.classList.add("hidden");
    });
  }

  function clearCurrentInputs() {
    if (!current) return;
    for (const slot of current.slots) {
      slot.inputEl.value = "";
      slot.inputEl.classList.remove("state-ok", "state-warn", "state-bad", "state-revealed");
      slot.revealed = false;
      if (slot.noteEl) {
        slot.noteEl.textContent = "";
        slot.noteEl.className = "cell-note";
      }
    }
    current.singleDone = false;
    $("submit-all-btn").textContent = current.format === "single" ? "提交（Enter）" : "提交全题";
    $("quiz-feedback").className = "feedback-banner hidden";
    if (current.slots[0]) current.slots[0].inputEl.focus();
  }

  // =========================================================================
  // 3. SETTINGS & MULTI-ANGLE FILTER VIEW
  // =========================================================================

  function markSettingsChanged() {
    settingsDirty = true;
    store.saveSettings();
    updateSettingsScopeSummary();
  }

  function updateSettingsScopeSummary() {
    const pool = store.getFilteredVerbs(true);
    const famSet = new Set(pool.map((v) => v.family));
    const patSet = new Set(pool.map((v) => v.pattern));
    $("scope-summary-text").innerHTML =
      `当前筛选命中：<b>${pool.length}</b> / ${lexDb.verbs.length} 个动词 ` +
      `（涵盖 <b>${famSet.size}</b> 个动词家族 · <b>${patSet.size}</b> 个变位模型） × ` +
      `<b>${store.settings.tenses.length}</b> 个时态 × <b>${store.settings.persons.length}</b> 个人称`;
    $("nav-scope-badge").textContent = `${pool.length}`;
  }

  function renderSettingsView() {
    // 1. Mode radios
    const modeBox = $("opt-mode");
    modeBox.innerHTML = "";
    for (const m of store.SELECTION_MODES) {
      const lbl = document.createElement("label");
      lbl.className = "opt-check";
      const inp = document.createElement("input");
      inp.type = "radio";
      inp.name = "sel-mode";
      inp.checked = store.settings.mode === m.id;
      inp.addEventListener("change", () => {
        if (inp.checked) {
          store.settings.mode = m.id;
          markSettingsChanged();
        }
      });
      const span = document.createElement("span");
      span.innerHTML = `<b>${escapeHtml(m.name)}</b> <small>— ${escapeHtml(m.desc)}</small>`;
      lbl.append(inp, span);
      modeBox.append(lbl);
    }
    $("opt-accent-lenient").checked = !!store.settings.accentLenient;

    // 2. Persons
    const personBox = $("opt-person");
    personBox.innerHTML = "";
    C.PERSONS_LABEL.forEach((pName, idx) => {
      const lbl = document.createElement("label");
      lbl.className = "opt-check";
      const inp = document.createElement("input");
      inp.type = "checkbox";
      inp.checked = store.settings.persons.includes(idx);
      inp.addEventListener("change", () => {
        toggleInArray(store.settings.persons, idx, inp.checked);
        store.settings.persons.sort((a, b) => a - b);
        markSettingsChanged();
      });
      lbl.append(inp, document.createTextNode(" " + pName));
      personBox.append(lbl);
    });

    // 3. Tense presets & mood-grouped tenses
    const presetBar = $("tense-presets-bar");
    presetBar.innerHTML = "";
    for (const pr of conjDb.tensePresets) {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "preset-chip";
      btn.title = pr.desc;
      btn.textContent = pr.name;
      btn.addEventListener("click", () => {
        store.settings.tenses = pr.tenses.slice();
        markSettingsChanged();
        renderSettingsView();
      });
      presetBar.append(btn);
    }

    const moodContainer = $("opt-tenses-by-mood");
    moodContainer.innerHTML = "";
    for (const mood of conjDb.moods) {
      const mTenses = conjDb.tenses.filter((t) => t.mood === mood.id);
      const box = document.createElement("div");
      box.className = "mood-box";

      const head = document.createElement("div");
      head.className = "mood-box-head";
      head.innerHTML = `<span>${escapeHtml(mood.name)} · ${escapeHtml(mood.zh)}</span>`;

      const links = document.createElement("span");
      const allBtn = document.createElement("button");
      allBtn.type = "button";
      allBtn.className = "link-btn";
      allBtn.textContent = "全选";
      allBtn.addEventListener("click", () => {
        for (const t of mTenses) toggleInArray(store.settings.tenses, t.id, true);
        markSettingsChanged();
        renderSettingsView();
      });
      const noneBtn = document.createElement("button");
      noneBtn.type = "button";
      noneBtn.className = "link-btn";
      noneBtn.textContent = "清空";
      noneBtn.addEventListener("click", () => {
        for (const t of mTenses) toggleInArray(store.settings.tenses, t.id, false);
        markSettingsChanged();
        renderSettingsView();
      });
      links.append(allBtn, noneBtn);
      head.append(links);
      box.append(head);

      const list = document.createElement("div");
      list.className = "mood-tenses-list";
      for (const t of mTenses) {
        const lbl = document.createElement("label");
        lbl.className = "opt-check";
        const inp = document.createElement("input");
        inp.type = "checkbox";
        inp.checked = store.settings.tenses.includes(t.id);
        inp.addEventListener("change", () => {
          toggleInArray(store.settings.tenses, t.id, inp.checked);
          markSettingsChanged();
        });
        const span = document.createElement("span");
        span.innerHTML = `${escapeHtml(t.name)} <small>（${escapeHtml(t.zh)}）</small>`;
        lbl.append(inp, span);
        list.append(lbl);
      }
      box.append(list);
      moodContainer.append(box);
    }

    // 4. Levels, Difficulties, Groups, Traits, Search
    const levelBox = $("opt-level");
    levelBox.innerHTML = "";
    for (const lvl of lexDb.levels) {
      const count = lexDb.verbs.filter((v) => v.level === lvl).length;
      const lbl = document.createElement("label");
      lbl.className = "opt-check";
      const inp = document.createElement("input");
      inp.type = "checkbox";
      inp.checked = store.settings.levels.includes(lvl);
      inp.addEventListener("change", () => {
        toggleInArray(store.settings.levels, lvl, inp.checked);
        markSettingsChanged();
      });
      const span = document.createElement("span");
      span.innerHTML = `<b>${lvl}</b> <small>(${count} 词)</small>`;
      lbl.append(inp, span);
      levelBox.append(lbl);
    }

    const diffBox = $("opt-difficulty");
    diffBox.innerHTML = "";
    for (const d of lexDb.difficulties) {
      const count = lexDb.verbs.filter((v) => v.difficulty === d.id).length;
      const lbl = document.createElement("label");
      lbl.className = "opt-check";
      const inp = document.createElement("input");
      inp.type = "checkbox";
      inp.checked = store.settings.difficulties.includes(d.id);
      inp.addEventListener("change", () => {
        toggleInArray(store.settings.difficulties, d.id, inp.checked);
        markSettingsChanged();
      });
      const span = document.createElement("span");
      span.innerHTML = `<b>${escapeHtml(d.name)}</b> <small>— ${escapeHtml(d.desc)} (${count} 词)</small>`;
      lbl.append(inp, span);
      diffBox.append(lbl);
    }

    const grpBox = $("opt-group");
    grpBox.innerHTML = "";
    for (const g of lexDb.groups) {
      const count = lexDb.verbs.filter((v) => v.group === g.id).length;
      const lbl = document.createElement("label");
      lbl.className = "opt-check";
      const inp = document.createElement("input");
      inp.type = "checkbox";
      inp.checked = store.settings.groups.includes(g.id);
      inp.addEventListener("change", () => {
        toggleInArray(store.settings.groups, g.id, inp.checked);
        markSettingsChanged();
      });
      const span = document.createElement("span");
      span.innerHTML = `${escapeHtml(g.name)} <small>(${count} 词)</small>`;
      lbl.append(inp, span);
      grpBox.append(lbl);
    }

    const traitBox = $("opt-trait");
    traitBox.innerHTML = "";
    for (const tr of store.TRAIT_FILTERS) {
      const lbl = document.createElement("label");
      lbl.className = "opt-check";
      const inp = document.createElement("input");
      inp.type = "checkbox";
      inp.checked = store.settings.traits.includes(tr.id);
      inp.addEventListener("change", () => {
        toggleInArray(store.settings.traits, tr.id, inp.checked);
        markSettingsChanged();
      });
      lbl.append(inp, document.createTextNode(" " + tr.name));
      traitBox.append(lbl);
    }

    $("opt-search-query").value = store.settings.searchQuery || "";

    renderPatternCheckCards();
    renderFamilyCheckCards();
    updateSettingsScopeSummary();
  }

  function renderPatternCheckCards() {
    const container = $("opt-pattern");
    const q = ($("pattern-filter-input").value || "").trim().toLowerCase();
    container.innerHTML = "";

    for (const p of conjDb.patterns) {
      const memberCount = p.families.reduce(
        (acc, fid) => acc + (store.familyById[fid] ? store.familyById[fid].members.length : 0),
        0
      );
      if (q && (p.name + " " + p.id + " " + p.core).toLowerCase().indexOf(q) === -1) {
        continue;
      }
      const card = document.createElement("label");
      card.className = "check-card";
      const inp = document.createElement("input");
      inp.type = "checkbox";
      inp.checked = store.settings.patterns.includes(p.id);
      inp.addEventListener("change", () => {
        toggleInArray(store.settings.patterns, p.id, inp.checked);
        // Also auto-sync families belonging to this pattern when re-enabling if none selected
        if (inp.checked) {
          const anyFamSelected = p.families.some((fid) => store.settings.families.includes(fid));
          if (!anyFamSelected) {
            for (const fid of p.families) toggleInArray(store.settings.families, fid, true);
          }
        }
        markSettingsChanged();
        renderFamilyCheckCards();
      });

      const body = document.createElement("div");
      body.className = "c-body";
      body.innerHTML =
        `<span class="c-title">${escapeHtml(p.name)}</span>` +
        `<span class="c-meta">代表词：${escapeHtml(p.core)} · ${p.families.length} 家族 / ${memberCount} 词</span>`;
      card.append(inp, body);
      container.append(card);
    }
  }

  function getVisibleFamiliesForFilter() {
    const patSet = new Set(store.settings.patterns);
    const q = ($("family-filter-input").value || "").trim().toLowerCase();
    return lexDb.families.filter((f) => {
      if (!patSet.has(f.pattern)) return false;
      if (q) {
        const hay = (f.name + " " + f.note + " " + f.members.join(" ")).toLowerCase();
        if (hay.indexOf(q) === -1) return false;
      }
      return true;
    });
  }

  function renderFamilyCheckCards() {
    const container = $("opt-family");
    container.innerHTML = "";
    const visible = getVisibleFamiliesForFilter();

    if (!visible.length) {
      container.innerHTML = `<p class="muted-text">当前已选模型或搜索词下没有匹配的动词家族。</p>`;
      return;
    }

    for (const f of visible) {
      const card = document.createElement("label");
      card.className = "check-card";
      const inp = document.createElement("input");
      inp.type = "checkbox";
      inp.checked = store.settings.families.includes(f.id);
      inp.addEventListener("change", () => {
        toggleInArray(store.settings.families, f.id, inp.checked);
        markSettingsChanged();
      });

      const body = document.createElement("div");
      body.className = "c-body";
      body.innerHTML =
        `<span class="c-title">${escapeHtml(f.name)}</span>` +
        `<span class="c-meta">包含 (${f.members.length})：${escapeHtml(f.members.join(", "))}</span>`;
      card.append(inp, body);
      container.append(card);
    }
  }

  // =========================================================================
  // 4. LEXICON & FULL 25-TENSE DICTIONARY VIEW
  // =========================================================================

  function renderLexiconView() {
    const patSel = $("dict-pattern-filter");
    if (patSel.options.length <= 1) {
      patSel.innerHTML =
        '<option value="">全部变位模型 (48)</option>' +
        conjDb.patterns
          .map((p) => `<option value="${p.id}">${escapeHtml(p.name)}</option>`)
          .join("");
    }

    const q = ($("dict-search").value || "").trim().toLowerCase();
    const lvl = $("dict-level-filter").value;
    const pid = patSel.value;

    const filtered = lexDb.verbs.filter((v) => {
      if (lvl && v.level !== lvl) return false;
      if (pid && v.pattern !== pid) return false;
      if (q) {
        const fam = store.familyById[v.family];
        const hay = `${v.verb} ${v.zh} ${v.en || ""} ${fam ? fam.name : ""}`.toLowerCase();
        if (hay.indexOf(q) === -1) return false;
      }
      return true;
    });

    $("dict-count").textContent = `共匹配 ${filtered.length} / ${lexDb.verbs.length} 个动词（点击左侧词条可查阅完整 25 时态变位表并一键锁练）`;

    const listEl = $("dict-verb-list");
    listEl.innerHTML = "";
    if (!filtered.length) {
      listEl.innerHTML = `<p class="muted-text">未找到匹配的动词。</p>`;
      return;
    }

    if (!selectedDictVerb || !filtered.some((v) => v.verb === selectedDictVerb)) {
      selectedDictVerb = filtered[0].verb;
    }

    for (const v of filtered) {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "dict-verb-item" + (v.verb === selectedDictVerb ? " active" : "");
      btn.innerHTML =
        `<div><div class="dv-name">${escapeHtml(v.verb)}</div><div class="dv-zh">${escapeHtml(v.zh)}</div></div>` +
        `<span class="pill pill-green">${v.level}</span>`;
      btn.addEventListener("click", () => {
        selectedDictVerb = v.verb;
        renderLexiconView();
      });
      listEl.append(btn);
    }

    renderDictVerbDetail(store.verbByName[selectedDictVerb]);
  }

  function renderDictVerbDetail(verb) {
    const pane = $("dict-verb-detail");
    if (!verb) return;
    const pat = store.patternById[verb.pattern];
    const fam = store.familyById[verb.family];
    const forms = C.conjugateVerb(verb, conjDb);

    const siblingsHtml = fam.members
      .map((m) =>
        m === verb.verb
          ? `<span class="pill pill-blue"><b>${escapeHtml(m)}</b></span>`
          : `<button type="button" class="btn-xs dict-jump-verb" data-verb="${escapeHtml(m)}">${escapeHtml(m)}</button>`
      )
      .join(" ");

    let moodsHtml = "";
    for (const mood of conjDb.moods) {
      const mTenses = conjDb.tenses.filter((t) => t.mood === mood.id);
      const cards = [];
      for (const t of mTenses) {
        const rows = forms[t.id] || [];
        let listItems = "";
        if (!t.personal) {
          const f = rows[0] || [];
          listItems = `<li>${escapeHtml(f.length ? f.join(" / ") : "—")}</li>`;
        } else {
          listItems = rows
            .map((cell, p) => {
              if (!cell || !cell.length) return "";
              const txt = C.formatFullForm(verb, t, p, cell[0]);
              return `<li>${escapeHtml(txt)}</li>`;
            })
            .filter(Boolean)
            .join("");
          if (!listItems) listItems = `<li class="muted-text">—（缺省此形式）</li>`;
        }
        cards.push(
          `<div class="dict-tense-card">` +
            `<h4>${escapeHtml(t.name)} <small class="muted-text">· ${escapeHtml(t.zh)}</small></h4>` +
            `<ul>${listItems}</ul>` +
          `</div>`
        );
      }
      moodsHtml +=
        `<div class="dict-mood-section">` +
          `<h3>${escapeHtml(mood.name)} · ${escapeHtml(mood.zh)}</h3>` +
          `<div class="dict-tenses-grid">${cards.join("")}</div>` +
        `</div>`;
    }

    pane.innerHTML =
      `<div class="section-head">` +
        `<div>` +
          `<span class="q-verb">${escapeHtml(verb.verb)}</span> ` +
          `<span class="q-zh">${escapeHtml(verb.zh)}${verb.en ? ` (${escapeHtml(verb.en)})` : ""}</span>` +
        `</div>` +
        `<div class="btn-row">` +
          `<button type="button" class="btn primary btn-sm" id="dict-drill-matrix-btn">⚡ 练习此动词全时态总表</button>` +
          `<button type="button" class="btn btn-sm" id="dict-drill-single-btn">单空锁练此词</button>` +
          `<button type="button" class="btn btn-sm" id="dict-drill-family-btn">练习所属家族 (${fam.members.length}词)</button>` +
        `</div>` +
      `</div>` +
      `<div class="quiz-badges" style="margin:8px 0;">` +
        `<span class="pill pill-blue">${escapeHtml(pat.name)}</span>` +
        `<span class="pill pill-purple">${escapeHtml(fam.name)}</span>` +
        `<span class="pill pill-green">CEFR ${verb.level}</span>` +
        `<span class="pill pill-amber">模板 ${escapeHtml(verb.template)} · 助动词 ${escapeHtml(verb.aux)}</span>` +
      `</div>` +
      `<div class="rule-callout">` +
        `<div><b>模型规律：</b>${escapeHtml(pat.rule)}</div>` +
        `<div style="margin-top:4px;"><b>词干诊断：</b>${escapeHtml(C.buildStemSummary(verb, conjDb))}</div>` +
        `<div style="margin-top:6px;"><b>同家族成员：</b>${siblingsHtml}</div>` +
      `</div>` +
      moodsHtml;

    pane.querySelectorAll(".dict-jump-verb").forEach((b) => {
      b.addEventListener("click", () => {
        selectedDictVerb = b.dataset.verb;
        renderLexiconView();
      });
    });

    $("dict-drill-matrix-btn").addEventListener("click", () => {
      store.settings.lockedVerb = verb.verb;
      store.settings.quizFormat = "full_matrix";
      store.saveSettings();
      settingsDirty = true;
      switchView("train");
    });

    $("dict-drill-single-btn").addEventListener("click", () => {
      store.settings.lockedVerb = verb.verb;
      store.settings.quizFormat = "single";
      store.saveSettings();
      settingsDirty = true;
      switchView("train");
    });

    $("dict-drill-family-btn").addEventListener("click", () => {
      store.resetSettings();
      store.settings.lockedVerb = "";
      store.settings.mode = "C";
      store.settings.patterns = [verb.pattern];
      store.settings.families = [verb.family];
      store.saveSettings();
      settingsDirty = true;
      switchView("train");
    });
  }

  // =========================================================================
  // 5. LEARNING STATISTICS VIEW
  // =========================================================================

  function renderStatsView() {
    const st = store.stats;
    const acc = st.total ? Math.round((st.correct / st.total) * 100) : 0;
    const practicedVerbs = Object.values(st.verbs).filter((v) => v.n > 0).length;
    const masteredPatterns = conjDb.patterns.filter((p) => {
      const s = st.patterns[p.id];
      return s && s.n >= 8 && s.c / s.n >= 0.9;
    }).length;
    const coveredFamilies = lexDb.families.filter((f) =>
      f.members.some((m) => st.verbs[m] && st.verbs[m].c > 0)
    ).length;

    $("stats-overview").innerHTML = [
      { val: st.total, lbl: "累计作答空数" },
      { val: acc + "%", lbl: "总体首次正确率" },
      { val: `${masteredPatterns} / ${conjDb.patterns.length}`, lbl: "已掌握变位模型 (≥8次且≥90%)" },
      { val: `${coveredFamilies} / ${lexDb.families.length}`, lbl: "已覆盖动词家族" },
      { val: `${practicedVerbs} / ${lexDb.verbs.length}`, lbl: "已练习具体动词" },
    ]
      .map(
        (k) =>
          `<div class="kpi-box"><div class="kpi-val">${escapeHtml(k.val)}</div><div class="kpi-lbl">${escapeHtml(k.lbl)}</div></div>`
      )
      .join("");

    // Tenses accuracy breakdown
    const tenseRows = conjDb.tenses
      .map((t) => ({ t, s: st.tenses[t.id] || { n: 0, c: 0 } }))
      .filter((r) => r.s.n > 0)
      .sort((a, b) => b.s.n - a.s.n);

    $("stats-tenses").innerHTML = tenseRows.length
      ? `<table class="data-table"><tr><th>时态</th><th>作答</th><th>正确率</th></tr>` +
        tenseRows
          .map((r) => {
            const pct = Math.round((r.s.c / r.s.n) * 100);
            return (
              `<tr><td>${escapeHtml(r.t.name)} <small class="muted-text">${escapeHtml(r.t.zh)}</small></td>` +
              `<td>${r.s.n}</td>` +
              `<td><span class="progress-bar"><i style="width:${pct}%"></i></span>${pct}%</td></tr>`
            );
          })
          .join("") +
        `</table>`
      : `<p class="muted-text">暂无时态练习数据，开始答题后将自动统计各时态掌握率。</p>`;

    // Top error items with stem diagnostics & 1-click drill
    const errEntries = Object.entries(st.errors)
      .sort((a, b) => b[1].n - a[1].n)
      .slice(0, 12);

    $("stats-errors").innerHTML = errEntries.length
      ? errEntries
          .map(([key, e]) => {
            const [vName, tid, pIdxStr] = key.split("|");
            const verb = store.verbByName[vName];
            const tMeta = store.tenseById[tid];
            if (!verb || !tMeta) return "";
            const forms = C.conjugateVerb(verb, conjDb);
            const cell = forms[tid] ? forms[tid][+pIdxStr] : [];
            const fullAns = cell && cell.length ? C.formatFullForm(verb, tMeta, +pIdxStr, cell[0]) : "—";
            return (
              `<div class="err-item">` +
                `<div style="display:flex;justify-content:space-between;align-items:center;gap:6px;">` +
                  `<span><b>${escapeHtml(vName)}</b> · ${escapeHtml(tMeta.name)} → 正解：<b>${escapeHtml(fullAns)}</b></span>` +
                  `<button type="button" class="btn-xs err-drill-btn" data-verb="${escapeHtml(vName)}">重练此词</button>` +
                `</div>` +
                `<div class="muted-text" style="font-size:12px;">累计错 ${e.n} 次 · 最近输入：${escapeHtml(e.last)}</div>` +
              `</div>`
            );
          })
          .join("")
      : `<p class="muted-text">暂无错题记录。</p>`;

    $("stats-errors").querySelectorAll(".err-drill-btn").forEach((b) => {
      b.addEventListener("click", () => {
        store.settings.lockedVerb = b.dataset.verb;
        store.saveSettings();
        settingsDirty = true;
        switchView("train");
      });
    });

    // Pattern mastery & family coverage table
    const patRows = conjDb.patterns.map((p) => {
      const s = st.patterns[p.id] || { n: 0, c: 0 };
      const rate = s.n ? Math.round((s.c / s.n) * 100) : 0;
      const members = p.families.flatMap((fid) => (store.familyById[fid] ? store.familyById[fid].members : []));
      const covered = members.filter((m) => st.verbs[m] && st.verbs[m].c > 0).length;
      let status = '<span class="status-new">未练习</span>';
      if (s.n >= 8 && rate >= 90) status = '<span class="status-master">✓ 已掌握</span>';
      else if (s.n > 0) status = '<span class="status-learning">练习中</span>';
      return { p, s, rate, covered, total: members.length, status };
    });
    patRows.sort((a, b) => b.s.n - a.s.n);

    $("stats-patterns-table").innerHTML =
      `<tr><th>变位模型</th><th>作答数</th><th>正确率</th><th>家族词汇覆盖</th><th>状态</th><th>操作</th></tr>` +
      patRows
        .map(
          (r) =>
            `<tr>` +
              `<td><b>${escapeHtml(r.p.name)}</b></td>` +
              `<td>${r.s.n}</td>` +
              `<td>${r.s.n ? `<span class="progress-bar"><i style="width:${r.rate}%"></i></span>${r.rate}%` : "—"}</td>` +
              `<td>${r.covered} / ${r.total} 词</td>` +
              `<td>${r.status}</td>` +
              `<td><button type="button" class="btn-xs pat-drill-btn" data-pid="${r.p.id}">专项训练</button></td>` +
            `</tr>`
        )
        .join("");

    $("stats-patterns-table").querySelectorAll(".pat-drill-btn").forEach((b) => {
      b.addEventListener("click", () => {
        const pid = b.dataset.pid;
        const pat = store.patternById[pid];
        store.resetSettings();
        store.settings.lockedVerb = "";
        store.settings.mode = "C";
        store.settings.patterns = [pid];
        store.settings.families = pat.families.slice();
        store.saveSettings();
        settingsDirty = true;
        switchView("train");
      });
    });
  }

  // =========================================================================
  // 6. VIEW NAVIGATION & EVENT WIRING
  // =========================================================================

  function switchView(viewName) {
    document.querySelectorAll(".tab").forEach((t) => {
      t.classList.toggle("active", t.dataset.view === viewName);
    });
    document.querySelectorAll(".view").forEach((v) => {
      v.classList.toggle("active", v.id === "view-" + viewName);
    });

    if (viewName === "settings") {
      renderSettingsView();
    } else if (viewName === "lexicon") {
      renderLexiconView();
    } else if (viewName === "stats") {
      renderStatsView();
    } else if (viewName === "train") {
      if (settingsDirty || !current) {
        settingsDirty = false;
        buildQuestion();
      } else if (activeInputEl) {
        activeInputEl.focus();
      }
    }
  }

  function initFormatSwitcher() {
    const bar = $("format-switcher");
    bar.innerHTML = "";
    for (const f of store.QUIZ_FORMATS) {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "format-card" + (store.settings.quizFormat === f.id ? " active" : "");
      btn.dataset.format = f.id;
      btn.innerHTML =
        `<span class="f-title">${escapeHtml(f.name)}</span>` +
        `<span class="f-desc">${escapeHtml(f.desc)}</span>`;
      btn.addEventListener("click", () => {
        if (store.settings.quizFormat === f.id && current) return;
        store.settings.quizFormat = f.id;
        store.saveSettings();
        buildQuestion();
      });
      bar.append(btn);
    }
  }

  function initAccentsBar() {
    const bar = $("accents-bar");
    for (const ch of ACCENT_CHARS) {
      const b = document.createElement("button");
      b.type = "button";
      b.textContent = ch;
      b.addEventListener("mousedown", (e) => e.preventDefault()); // Keep focus on input
      b.addEventListener("click", () => {
        const target = activeInputEl || (current && current.slots[0] && current.slots[0].inputEl);
        if (!target || target.disabled) return;
        const start = target.selectionStart != null ? target.selectionStart : target.value.length;
        const end = target.selectionEnd != null ? target.selectionEnd : target.value.length;
        target.value = target.value.slice(0, start) + ch + target.value.slice(end);
        target.focus();
        target.setSelectionRange(start + ch.length, start + ch.length);
        target.dispatchEvent(new Event("input", { bubbles: true }));
      });
      bar.append(b);
    }
  }

  function initEvents() {
    // Main tabs
    document.querySelectorAll(".tab").forEach((t) => {
      t.addEventListener("click", () => switchView(t.dataset.view));
    });

    // Session bar controls
    $("lock-verb-select").addEventListener("change", (e) => {
      store.settings.lockedVerb = e.target.value;
      store.saveSettings();
      buildQuestion();
    });

    $("unlock-verb-btn").addEventListener("click", () => {
      store.settings.lockedVerb = "";
      store.saveSettings();
      buildQuestion();
    });

    $("matrix-scope-select").addEventListener("change", (e) => {
      store.settings.fullMatrixScope = e.target.value;
      store.saveSettings();
      buildQuestion();
    });

    // Empty hint recovery
    $("go-settings-btn").addEventListener("click", () => switchView("settings"));
    $("quick-reset-filter-btn").addEventListener("click", () => {
      store.resetSettings();
      buildQuestion();
    });

    // Quiz card header actions
    $("toggle-rule-btn").addEventListener("click", () => {
      $("q-rule-box").classList.toggle("hidden");
    });

    $("open-in-dict-btn").addEventListener("click", () => {
      if (current) selectedDictVerb = current.verb.verb;
      switchView("lexicon");
    });

    $("next-verb-btn").addEventListener("click", () => buildQuestion());

    // Quiz form & grading / reveal buttons
    $("quiz-form").addEventListener("submit", (e) => {
      e.preventDefault();
      submitFullQuestion();
    });

    $("check-filled-btn").addEventListener("click", () => checkFilledOnly());
    $("clear-inputs-btn").addEventListener("click", () => clearCurrentInputs());
    $("next-question-btn").addEventListener("click", () => buildQuestion());

    $("reveal-all-btn").addEventListener("click", () => revealAllAnswers());
    $("reveal-tense-btn").addEventListener("click", () => {
      const tid = $("reveal-tense-select").value;
      if (tid) revealTenseAnswers(tid);
    });
    $("reveal-person-btn").addEventListener("click", () => {
      const pIdx = Number($("reveal-person-select").value);
      if (!Number.isNaN(pIdx)) revealPersonAnswers(pIdx);
    });

    // Settings controls
    $("apply-and-train-btn").addEventListener("click", () => switchView("train"));
    $("reset-settings-btn").addEventListener("click", () => {
      store.resetSettings();
      settingsDirty = true;
      renderSettingsView();
    });

    $("opt-accent-lenient").addEventListener("change", (e) => {
      store.settings.accentLenient = e.target.checked;
      store.saveSettings();
    });

    document.querySelectorAll("[data-person-preset]").forEach((b) => {
      b.addEventListener("click", () => {
        store.settings.persons = b.dataset.personPreset === "daily" ? [0, 2, 3, 5] : [0, 1, 2, 3, 4, 5];
        markSettingsChanged();
        renderSettingsView();
      });
    });

    document.querySelectorAll("[data-quick-level]").forEach((b) => {
      b.addEventListener("click", () => {
        const k = b.dataset.quickLevel;
        if (k === "all") store.settings.levels = ["A1", "A2", "B1", "B2", "C1"];
        else if (k === "beginner") store.settings.levels = ["A1", "A2"];
        else if (k === "intermediate") store.settings.levels = ["B1", "B2"];
        else if (k === "advanced") store.settings.levels = ["B2", "C1"];
        markSettingsChanged();
        renderSettingsView();
      });
    });

    $("opt-search-query").addEventListener("input", (e) => {
      store.settings.searchQuery = e.target.value;
      markSettingsChanged();
    });
    $("clear-search-query-btn").addEventListener("click", () => {
      store.settings.searchQuery = "";
      $("opt-search-query").value = "";
      markSettingsChanged();
    });

    $("pattern-filter-input").addEventListener("input", () => renderPatternCheckCards());
    document.querySelectorAll("[data-pattern-act]").forEach((b) => {
      b.addEventListener("click", () => {
        const act = b.dataset.patternAct;
        if (act === "all") {
          store.settings.patterns = conjDb.patterns.map((p) => p.id);
          store.settings.families = lexDb.families.map((f) => f.id);
        } else if (act === "none") {
          store.settings.patterns = [];
        } else if (act === "invert") {
          const cur = new Set(store.settings.patterns);
          store.settings.patterns = conjDb.patterns.filter((p) => !cur.has(p.id)).map((p) => p.id);
        }
        markSettingsChanged();
        renderPatternCheckCards();
        renderFamilyCheckCards();
      });
    });

    $("family-filter-input").addEventListener("input", () => renderFamilyCheckCards());
    document.querySelectorAll("[data-family-act]").forEach((b) => {
      b.addEventListener("click", () => {
        const act = b.dataset.familyAct;
        if (act === "all") {
          store.settings.families = lexDb.families.map((f) => f.id);
        } else if (act === "none") {
          store.settings.families = [];
        } else if (act === "all_visible") {
          for (const f of getVisibleFamiliesForFilter()) {
            toggleInArray(store.settings.families, f.id, true);
          }
        } else if (act === "multi_only") {
          store.settings.families = lexDb.families
            .filter((f) => f.members.length >= 2)
            .map((f) => f.id);
        }
        markSettingsChanged();
        renderFamilyCheckCards();
      });
    });

    // Lexicon filters
    $("dict-search").addEventListener("input", () => renderLexiconView());
    $("dict-level-filter").addEventListener("change", () => renderLexiconView());
    $("dict-pattern-filter").addEventListener("change", () => renderLexiconView());

    // Stats reset
    $("reset-stats-btn").addEventListener("click", () => {
      if (!confirm("确定清空所有学习统计与错题记录吗？")) return;
      store.resetStats();
      renderStatsView();
    });
  }

  function init() {
    initFormatSwitcher();
    initAccentsBar();
    initEvents();
    buildQuestion();
  }

  init();
})();
