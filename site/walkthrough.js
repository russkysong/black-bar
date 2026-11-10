(function () {
    "use strict";

    var walkthrough = document.querySelector("[data-walkthrough]");
    if (!walkthrough) return;
    walkthrough.innerHTML = `
    <div class="controls">
      <span class="seg-label">Style</span>
      <div class="seg" role="group" aria-label="Redaction style">
        <button data-mode="box" aria-pressed="true">Black bars</button>
        <button data-mode="label" aria-pressed="false">Labels</button>
        <button data-mode="fake" aria-pressed="false">Fake names</button>
      </div>
    </div>

    <div class="panes">
      <div class="pane">
        <div class="pane-head">Original · sample</div>
        <div class="surface" id="in" aria-label="Sample contract"></div>
      </div>
      <div class="pane">
        <div class="pane-head">Redacted · <span id="modename">black bars</span></div>
        <div class="surface" id="out" aria-live="polite"></div>
      </div>
    </div>

    <div class="meta-row" id="counts"></div>`;

    var SAMPLE =
"PROFESSIONAL SERVICES AGREEMENT\n\n" +
"This Agreement is entered into on March 14, 2025 between Marcus Webb of " +
"Acme Holdings LLC and Beatrice Mwangi of Greenfield Capital Partners LLC " +
"(each a \"Party\").\n\n" +
"Primary contact: Marcus Webb, marcus.webb@acme.example, (415) 555-0182.\n" +
"In the event of breach, the breaching Party shall pay liquidated damages of " +
"$2,450,000.00 on or before April 2, 2025.\n\n" +
"Taxpayer ID on file: 987-65-4320. This matter is tracked internally as DEAL-2025-0312.";

    // Known given names anchor person detection (keeps prose from over-matching).
    var GIVEN = ("marcus theodore beatrice helena margaret sarah james robert michael david " +
      "john mary jennifer linda patricia elizabeth susan jessica daniel matthew anthony mark " +
      "paul steven andrew joshua kevin brian george edward timothy jason jeffrey ryan jacob " +
      "nicholas eric jonathan stephen scott benjamin samuel gregory alexander patrick frank " +
      "raymond jack dennis nathan henry aaron jose adam nathaniel zachary kyle walter harold " +
      "carl arthur gerald keith roger lawrence sean christian albert wayne ralph roy eugene " +
      "louis philip bobby johnny amanda melissa deborah stephanie rebecca laura helen sharon " +
      "cynthia kathleen amy angela anna ruth brenda pamela nicole katherine virginia catherine " +
      "diane rachel carolyn janet maria heather olivia emma sophia isabella mia charlotte " +
      "amelia harper evelyn abigail").split(" ");
    var GIVEN_SET = {};
    GIVEN.forEach(function (g) { GIVEN_SET[g] = true; });
    var givenAlt = GIVEN.map(function (g) { return g.charAt(0).toUpperCase() + g.slice(1); }).join("|");

    var CAPWORD = "[A-Z][A-Za-z'’.&-]+";
    // Detectors in priority order (earlier wins on overlap).
    var RULES = [
      { cat: "email",  re: /\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b/g },
      { cat: "ssn",    re: /\b\d{3}-\d{2}-\d{4}\b/g },
      { cat: "card",   re: /\b(?:\d[ -]?){13,16}\b/g },
      { cat: "id",     re: /\b[A-Z]{2,}-\d{3,4}-\d{2,5}\b/g },
      { cat: "phone",  re: /(?:\(\d{3}\)\s?|\b\d{3}[.\-\s])\d{3}[.\-\s]\d{4}\b|\+\d{1,3}[\s.\-]?\d[\d\s.\-]{6,}\d/g },
      { cat: "amount", re: /(?:US)?\$\s?\d{1,3}(?:,\d{3})*(?:\.\d{2})?\b|\b\d{1,3}(?:,\d{3})+(?:\.\d{2})?\s?(?:USD|EUR|dollars)\b/g },
      { cat: "date",   re: /\b(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2},?\s+\d{4}\b|\b\d{1,2}\/\d{1,2}\/\d{2,4}\b|\b\d{4}-\d{2}-\d{2}\b/g },
      { cat: "org",    re: new RegExp("\\b(?:" + CAPWORD + "\\s+){0,4}" + CAPWORD + "\\s+(?:LLC|L\\.L\\.C\\.|Inc\\.?|Incorporated|Corp\\.?|Corporation|Ltd\\.?|Limited|LLP|PLC|GmbH|Co\\.|Company|Holdings|Partners|Group|Capital|Industries|Associates|Ventures|Technologies|Solutions|Systems)\\b", "g") },
      { cat: "person", re: new RegExp("\\b(?:" + givenAlt + ")\\s+" + CAPWORD + "(?:\\s+" + CAPWORD + ")?", "g") },
    ];

    var LABELS = { email:"Email", ssn:"SSN", card:"Card", id:"ID", phone:"Phone", amount:"Amount", date:"Date", org:"Organization", person:"Person" };
    var FAKE_FIRST = ["Jordan","Avery","Riley","Morgan","Quinn","Reese","Hayden","Rowan","Sawyer","Emerson","Marlowe","Sutton"];
    var FAKE_LAST = ["Calder","Voss","Marsh","Linden","Hale","Brnáy","Quill","Frost","Mercer","Sloane","Thorne","Wexford"];
    var FAKE_ORG = ["Northwind Group","Vantor Industries","Cedarline LLC","Brightmoor Partners","Halcyon Systems","Westgate Holdings","Aurora Labs Inc.","Pinemark Ltd."];

    function hash(s) { var h = 2166136261; for (var i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = (h * 16777619) >>> 0; } return h; }
    var fakeCache = {};
    function fakeFor(cat, text) {
      var key = cat + "|" + text.toLowerCase();
      if (fakeCache[key]) return fakeCache[key];
      var h = hash(key), out;
      if (cat === "person") out = FAKE_FIRST[h % FAKE_FIRST.length] + " " + FAKE_LAST[(h >>> 5) % FAKE_LAST.length];
      else if (cat === "org") out = FAKE_ORG[h % FAKE_ORG.length];
      else if (cat === "email") out = (FAKE_FIRST[h % FAKE_FIRST.length] + "." + FAKE_LAST[(h >>> 5) % FAKE_LAST.length]).toLowerCase() + "@example.com";
      else if (cat === "phone") out = "(555) 01" + String(h % 100).padStart(2, "0").slice(0, 2);
      else if (cat === "ssn") out = "987-65-43" + String(h % 100).padStart(2, "0");
      else if (cat === "card") out = "4111 1111 1111 " + String(1000 + (h % 9000));
      else if (cat === "amount") out = "$" + (((h % 9000) + 1000) * 100).toLocaleString() + ".00";
      else if (cat === "date") { var m = ["January","February","March","April","May","June","July","August","September","October","November","December"]; out = m[h % 12] + " " + (1 + (h % 27)) + ", 202" + (h % 6); }
      else out = LABELS[cat] ? "[" + LABELS[cat] + "]" : "[redacted]";
      fakeCache[key] = out; return out;
    }

    function detect(text) {
      var hits = [];
      RULES.forEach(function (rule, prio) {
        rule.re.lastIndex = 0; var m;
        while ((m = rule.re.exec(text)) !== null) {
          if (!m[0]) { rule.re.lastIndex++; continue; }
          hits.push({ start: m.index, end: m.index + m[0].length, cat: rule.cat, text: m[0], prio: prio });
        }
      });
      // resolve overlaps: earliest start, then higher priority (lower prio idx), then longer
      hits.sort(function (a, b) { return a.start - b.start || a.prio - b.prio || (b.end - b.start) - (a.end - a.start); });
      var kept = [], lastEnd = -1;
      hits.forEach(function (h) { if (h.start >= lastEnd) { kept.push(h); lastEnd = h.end; } });
      return kept;
    }

    function esc(s) { return s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;"); }

    var mode = "box";
    var inEl = walkthrough.querySelector("#in");
    var outEl = walkthrough.querySelector("#out");
    var countsEl = walkthrough.querySelector("#counts");
    var modeName = walkthrough.querySelector("#modename");

    function render() {
      var text = inEl.textContent;
      var spans = detect(text);
      var html = "", cursor = 0, tally = {};
      spans.forEach(function (s) {
        html += esc(text.slice(cursor, s.start));
        tally[s.cat] = (tally[s.cat] || 0) + 1;
        if (mode === "box") html += '<span class="redact" title="' + LABELS[s.cat] + '" aria-label="redacted ' + LABELS[s.cat] + '">' + "█".repeat(Math.max(2, s.text.length)) + '</span>';
        else if (mode === "label") html += '<span class="lbl">[' + LABELS[s.cat] + ']</span>';
        else html += '<span class="fake" title="stable fake for ' + LABELS[s.cat] + '">' + esc(fakeFor(s.cat, s.text)) + '</span>';
        cursor = s.end;
      });
      html += esc(text.slice(cursor));
      outEl.innerHTML = html;

      var total = spans.length;
      var parts = Object.keys(tally).sort().map(function (c) { return tally[c] + " " + LABELS[c].toLowerCase() + (tally[c] > 1 ? "s" : ""); });
      countsEl.innerHTML =
        '<span class="count"><b>' + total + '</b> redaction' + (total === 1 ? "" : "s") + '</span>' +
        (parts.length ? '<span class="pill"><span class="swatch"></span>' + parts.join(" · ") + '</span>' : '');
      modeName.textContent = mode === "box" ? "black bars" : (mode === "label" ? "labels" : "fake names");
    }

    walkthrough.querySelectorAll(".seg button").forEach(function (b) {
      b.addEventListener("click", function () {
        mode = b.getAttribute("data-mode");
        walkthrough.querySelectorAll(".seg button").forEach(function (x) { x.setAttribute("aria-pressed", x === b ? "true" : "false"); });
        render();
      });
    });
    inEl.textContent = SAMPLE;
    render();
})();
