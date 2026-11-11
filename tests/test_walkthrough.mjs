import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { runInNewContext } from 'node:vm';

// Supply only the DOM boundary; execute the shipped script and its real rendering.
function walkthrough() {
  const outputs = [];
  const details = [];
  const buttons = ['box', 'label', 'fake'].map(mode => ({
    pressed: false,
    getAttribute: () => mode,
    setAttribute(name, value) { if (name === 'aria-pressed') this.pressed = value === 'true'; },
    addEventListener(name, callback) { if (name === 'click') this.click = callback; },
  }));
  const count = { textContent: '' };
  let markup = '';
  const root = {
    get innerHTML() { return markup; },
    set innerHTML(html) {
      markup = html;
      outputs.splice(0, outputs.length, ...[...html.matchAll(/data-output="(\d+)"/g)].map(match => ({
        innerHTML: '', getAttribute: () => match[1],
      })));
      details.splice(0, details.length, ...[...html.matchAll(/data-detail="([a-zA-Z]+)"/g)].map(match => ({
        pressed: true,
        getAttribute: () => match[1],
        setAttribute(name, value) { if (name === 'aria-pressed') this.pressed = value === 'true'; },
        addEventListener(name, callback) { if (name === 'click') this.click = callback; },
      })));
    },
    querySelectorAll: selector => selector === '[data-output]' ? outputs : selector === '[data-detail]' ? details : buttons,
    querySelector: () => count,
  };
  runInNewContext(readFileSync(new URL('../site/walkthrough.js', import.meta.url), 'utf8'), {
    document: { querySelector: () => root },
  });
  return { outputs, buttons, details, count, root };
}

test('every style removes the annotated original values from the result', () => {
  const { outputs, buttons, root } = walkthrough();
  for (const button of buttons) {
    button.click();
    const full = outputs.map(output => output.innerHTML).join('');
    for (const original of ['Marcus Webb', 'Beatrice Mwangi', 'Acme Holdings LLC',
      'Greenfield Capital Partners LLC', 'marcus.webb@acme.example', '(415) 555-0182',
      '$2,450,000.00', 'March 14, 2025', 'April 2, 2025', '94-3817260', 'DEAL-2025-0312',
      '100 Market Street, San Francisco, CA 94105', '4839207615']) {
      assert.ok(root.innerHTML.includes(original), `sample omitted ${original}`);
      assert.ok(!full.includes(original), `${button.getAttribute()} retained ${original}`);
    }
    assert.match(full, /The confidentiality obligations continue after the engagement ends/);
    assert.equal(buttons.filter(b => b.pressed).length, 1);
    assert.equal(button.pressed, true);
  }
});

test('the status counts all redactions in the displayed agreement', () => {
  const { outputs, count } = walkthrough();
  const redactions = outputs.reduce((total, output) =>
    total + [...output.innerHTML.matchAll(/class="redact"/g)].length, 0);
  assert.ok(redactions > 0);
  assert.equal(Number(count.textContent.match(/^\d+/)[0]), redactions);
});

test('pseudonyms keep parties distinct, repeated people stable, and phones complete', () => {
  const { outputs, buttons } = walkthrough();
  buttons[2].click();
  const full = outputs.map(output => output.innerHTML).join('');
  const companies = [...full.matchAll(/title="Pseudonym for Organization">([^<]+)</g)].map(m => m[1]);
  assert.equal(companies.length, 4);
  assert.equal(new Set(companies).size, 2);
  const people = [...full.matchAll(/title="Pseudonym for Person">([^<]+)</g)].map(m => m[1]);
  assert.equal(people.length, 3);
  assert.equal(people[0], people[2]);
  assert.notEqual(people[0], people[1]);
  assert.match(full, /title="Pseudonym for Phone">\(\d{3}\) \d{3}-\d{4}</);
  assert.match(outputs[0].innerHTML, /Jordan Calder/);
});

test('a detail can be revealed and redacted again across every occurrence and style', () => {
  const { outputs, buttons, details, count } = walkthrough();
  const repeated = details.filter(detail => detail.getAttribute() === 'marcus');
  assert.equal(repeated.length, 2);
  repeated[0].click();
  for (const button of buttons) {
    button.click();
    const full = outputs.map(output => output.innerHTML).join('');
    assert.equal([...full.matchAll(/Marcus Webb/g)].length, 2);
    assert.ok(!full.includes('Beatrice Mwangi'));
    assert.ok(repeated.every(detail => !detail.pressed));
    assert.match(count.textContent, /^14 of 16/);
  }
  repeated[1].click();
  assert.ok(outputs.every(output => !output.innerHTML.includes('Marcus Webb')));
  assert.ok(repeated.every(detail => detail.pressed));
  assert.match(count.textContent, /^16 of 16/);
});

test('revealing every unique detail leaves the chosen content visible in every style', () => {
  const { outputs, buttons, details, count } = walkthrough();
  const unique = new Map(details.map(detail => [detail.getAttribute(), detail]));
  assert.equal(unique.size, 13);
  for (const detail of unique.values()) detail.click();
  for (const button of buttons) {
    button.click();
    const full = outputs.map(output => output.innerHTML).join('');
    assert.ok(full.includes('Marcus Webb'));
    assert.ok(full.includes('4839207615'));
    assert.ok(full.includes('94-3817260'));
    assert.ok(!/class="(?:redact|lbl|fake)"/.test(full));
    assert.match(count.textContent, /^0 of 16/);
  }
});
