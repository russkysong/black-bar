(function () {
  "use strict";

  var walkthrough = document.querySelector("[data-walkthrough]");
  if (!walkthrough) return;

  // Explicit annotations keep this fixed example consistent across styles.
  var fields = {
    marcus: { text: "Marcus Webb", label: "Person", alias: "Jordan Calder" },
    beatrice: { text: "Beatrice Mwangi", label: "Person", alias: "Avery Marsh" },
    acme: { text: "Acme Holdings LLC", label: "Organization", alias: "Northwind Group" },
    greenfield: { text: "Greenfield Capital Partners LLC", label: "Organization", alias: "Cedarline LLC" },
    email: { text: "marcus.webb@acme.example", label: "Email", alias: "jordan.calder@northwind.example" },
    phone: { text: "(415) 555-0182", label: "Phone", alias: "(202) 555-0146" },
    amount: { text: "$2,450,000.00", label: "Amount", alias: "$536,000.00" },
    signed: { text: "March 14, 2025", label: "Date", alias: "June 10, 2026" },
    due: { text: "April 2, 2025", label: "Date", alias: "June 30, 2026" },
    address: { text: "100 Market Street, San Francisco, CA 94105", label: "Address", alias: "240 Harbor Avenue, Seattle, WA 98101" },
    account: { text: "4839207615", label: "Account", alias: "7205186349" },
    taxId: { text: "94-3817260", label: "Tax ID", alias: "87-2046193" },
    id: { text: "DEAL-2025-0312", label: "ID", alias: "DEAL-2026-0624" },
    // Korean–English NDA sample (fixed copy; nothing is uploaded).
    minji: { text: "Kim Min-ji", label: "Person", alias: "Park Seo-yeon" },
    hanul: { text: "Hanul Bio Co., Ltd.", label: "Organization", alias: "Sora Labs Inc." },
    orion: { text: "Orion Review LLP", label: "Organization", alias: "Maple Counsel LLP" },
    krEmail: { text: "minji.kim@hanul.example", label: "Email", alias: "seoyeon.park@sora.example" },
    krPhone: { text: "02-555-0199", label: "Phone", alias: "02-555-0140" },
    krAmount: { text: "₩185,000,000", label: "Amount", alias: "₩42,000,000" },
    krDate: { text: "2025년 11월 3일", label: "Date", alias: "2026년 6월 18일" },
    krAddress: { text: "서울특별시 강남구 테헤란로 152", label: "Address", alias: "서울특별시 중구 세종대로 110" },
    bizNo: { text: "220-88-12345", label: "Tax ID", alias: "110-81-98765" },
    matter: { text: "NDA-KR-2025-1103", label: "ID", alias: "NDA-KR-2026-0618" },
    // Scanned-page mock: OCR-style lines still stay in the browser.
    scanName: { text: "Elena Vargas", label: "Person", alias: "Nora Ellison" },
    scanOrg: { text: "Harbor Freight Advisors", label: "Organization", alias: "Bayline Advisors" },
    scanEmail: { text: "e.vargas@harbor.example", label: "Email", alias: "n.ellison@bayline.example" },
    scanId: { text: "SCAN-4419-B", label: "ID", alias: "SCAN-8820-C" }
  };
  var samples = [
    { title: "1. Parties and scope", parts: ["On ", fields.signed, ", ", fields.acme,
      ' ("Client"), represented by ', fields.marcus, ", engages ", fields.greenfield,
      ' ("Consultant"), represented by ', fields.beatrice,
      ", to review procurement contracts and prepare a written risk report. The report will identify unusual payment terms, renewal obligations, and restrictions on sharing confidential information. Consultant will deliver the report and a consolidated list of proposed changes."] },
    { title: "2. Fees and payment", parts: ["The total fee is ", fields.amount, ", payable on or before ", fields.due,
      ". Invoices must quote matter reference ", fields.id, ". Client will pay by bank transfer to account ", fields.account,
      ". The fee includes one round of written comments on the report. Additional work requires a written agreement describing the added scope and fee."] },
    { title: "3. Contacts and notices", parts: ["Client's point of contact is ", fields.marcus,
      ". Send project updates and notices to ", fields.email, " or call ", fields.phone,
      ". Written notices must also be sent to ", fields.address,
      ". Each party will notify the other promptly if its contact details change. Changes to the delivery schedule must be confirmed in writing."] },
    { title: "4. Confidentiality and records", parts: [fields.acme, " and ", fields.greenfield,
      " will limit access to contract files to staff working on this engagement. Confidential records include client names, negotiated prices, bank details, and the taxpayer number ", fields.taxId,
      ". On termination, Consultant will return the working files and delete remaining copies, except records it must retain by law. The confidentiality obligations continue after the engagement ends."] },
    { title: "5. Korean–English NDA excerpt", parts: ["Mutual NDA dated ", fields.krDate, " between ", fields.hanul,
      " (공시의무자) and ", fields.orion, ". Disclosing party contact: ", fields.minji, " · ", fields.krEmail, " · ", fields.krPhone,
      ". Notices: ", fields.krAddress, ". Business registration ", fields.bizNo, ". Matter ", fields.matter,
      ". Consideration for the diligence package is capped at ", fields.krAmount,
      ". 비밀정보는 상대방의 사전 서면 동의 없이 제3자에게 제공되지 아니한다."] },
    { title: "6. Scanned page mock (OCR lines)", parts: ["[Page image · OCR] Received from ", fields.scanOrg,
      " / Contact ", fields.scanName, " / ", fields.scanEmail, " / File ", fields.scanId,
      " / Handwritten note: call before sharing the unredacted PDF with any cloud tool."] }
  ];
  Object.keys(fields).forEach(function (key) { fields[key].key = key; });
  var selected = new Set(Object.keys(fields));
  var occurrences = samples.flatMap(function (sample) { return sample.parts; }).filter(function (part) { return typeof part !== "string"; });
  var mode = "box";
  var modeNames = { box: "Black out", label: "Label", fake: "Replace" };

  function esc(text) {
    return text.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
  }

  function renderParts(parts, style) {
    return parts.map(function (part) {
      if (typeof part === "string") return esc(part);
      if (style === "original") return '<button type="button" class="detail-toggle" data-detail="' + part.key + '" aria-label="Redact ' + esc(part.text) + '">' + esc(part.text) + '</button>';
      if (!selected.has(part.key)) return esc(part.text);
      if (style === "box") return '<span class="redact" role="img" aria-label="Redacted ' + part.label + '" style="width:' + (part.text.length * 0.45) + 'em"></span>';
      if (style === "label") return '<span class="lbl">[' + part.label + ']</span>';
      return '<span class="fake" title="Stand-in for ' + part.label + '">' + esc(part.alias) + '</span>';
    }).join("");
  }

  function pair(sample, index) {
    return '<details class="contract-clause" open><summary>' + esc(sample.title) + '</summary>' +
      '<div class="comparison"><div class="pane"><div class="pane-head">Original · choose details</div>' +
      '<div class="surface">' + renderParts(sample.parts, "original") + '</div></div>' +
      '<div class="pane"><div class="pane-head">Redacted</div>' +
      '<div class="surface" data-output="' + index + '"></div></div></div></details>';
  }

  var pathname = typeof location !== "undefined" ? location.pathname : "";
  var onWalkthroughPage = /\/walkthrough\/?$/.test(pathname);
  var installHref = onWalkthroughPage ? "../#start" : "#start";
  var handlingHref = onWalkthroughPage ? "../how-documents-are-handled/" : "how-documents-are-handled/";

  walkthrough.innerHTML = '<div class="controls"><span class="seg-label">Style</span>' +
    '<div class="seg" role="group" aria-label="Redaction style">' +
    Object.keys(modeNames).map(function (style) {
      return '<button type="button" data-mode="' + style + '" aria-pressed="' + (style === mode) + '">' + modeNames[style] + '</button>';
    }).join("") + '</div><p class="count" role="status"></p></div>' +
    '<p class="choice-hint">Click highlighted details to hide or reveal them. Repeated details change together. This page never uploads a file.</p>' +
    '<div class="comparisons">' + samples.map(pair).join("") + '</div>' +
    '<div class="try-install">' +
    '<p><strong>Ready for your own documents?</strong> This walkthrough is a fixed sample in your browser. Install Black-Bar on your computer to redact real files — nothing leaves the machine except the redacted export you choose.</p>' +
    '<div class="actions">' +
    '<a class="button" href="' + installHref + '">Install Black-Bar</a>' +
    '<a class="text-action" href="' + handlingHref + '">How documents are handled</a>' +
    '</div></div>';

  function render() {
    walkthrough.querySelectorAll("[data-output]").forEach(function (output) {
      output.innerHTML = renderParts(samples[Number(output.getAttribute("data-output"))].parts, mode);
    });
    walkthrough.querySelectorAll("[data-mode]").forEach(function (button) {
      button.setAttribute("aria-pressed", String(button.getAttribute("data-mode") === mode));
    });
    walkthrough.querySelectorAll("[data-detail]").forEach(function (button) {
      var redacted = selected.has(button.getAttribute("data-detail"));
      button.setAttribute("aria-pressed", String(redacted));
      button.setAttribute("title", redacted ? "Keep this detail visible" : "Redact this detail");
    });
    var total = occurrences.filter(function (part) { return selected.has(part.key); }).length;
    walkthrough.querySelector(".count").textContent = total + " of " + occurrences.length + " details redacted · " + modeNames[mode];
  }

  walkthrough.querySelectorAll("[data-mode]").forEach(function (button) {
    button.addEventListener("click", function () {
      mode = button.getAttribute("data-mode");
      render();
    });
  });
  walkthrough.querySelectorAll("[data-detail]").forEach(function (button) {
    button.addEventListener("click", function () {
      var key = button.getAttribute("data-detail");
      if (selected.has(key)) selected.delete(key);
      else selected.add(key);
      render();
    });
  });
  render();
})();
