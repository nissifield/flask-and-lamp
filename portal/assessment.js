'use strict';

const pack = document.getElementById('pack');
// Enhance the existing pack without changing its question or marking edition.
pack.add(new Option('Questions only · use an exercise book', 'questions'), pack.options[3]);
const large = document.createElement('input');
large.type = 'checkbox';
const label = document.createElement('label');
label.append(large, ' Larger type (16 pt on paper)');
const hint = document.createElement('p');
hint.textContent = 'Choose A4 or US Letter in print preview. Use portrait, turn off browser headers and footers, and check the page breaks. Black and white is fine.';
pack.after(label, hint);
large.onchange = () => document.body.classList.toggle('large', large.checked);
const directions = document.querySelector('#questions p');
const originalDirections = directions.textContent;
function preview() {
  directions.textContent = pack.value === 'questions' ?
    'Read both stories first. Allow 15 minutes. In your exercise book, write the edition code, then number your answers 1 to 6. Write one letter per question. Show your maths with drawings or counters. Each question earns one mark.' :
    originalDirections;
  const choices = {mixed:['register','reading','questions','answers','alternatives'], all: ['reading', 'questions', 'answers'], review: ['questions', 'answers']};
  const selected = choices[pack.value] || [pack.value];
  document.querySelectorAll('section').forEach(sheet => { sheet.hidden = !selected.includes(sheet.id); });
}
pack.onchange = preview;
preview();

// Keep the resource register separate from the six-question marking edition.
// These node IDs come from classroom/channel.py and install.py, not a live classroom.
const owned = [
  ['The Good Samaritan', '76f76b80b6375a3686cf5da94390193b', 'Read together · first story'],
  ['The empty seat', '81d6b632b8f05be5a230a875c42f51a4', 'Read together · second story'],
  ['Pack a lunch', 'ab6c4e0a65fb554fad03ba18d8d7d752', 'Questions 5 and 6 · grouping practice'],
  ['Who is my neighbor? Review', 'd784c0fde1a9533c96033164884b2cd7', 'Questions 1–6 and blank answer sheet']
];
const books = [
  ['c0f6535c46a752a58ac7224d4d6a6fd5', 'Wendy Shelembe, Sibusiso Khumalo, Sarah Heron, Samantha Garvie'],
  ['d1e3f4a5b8375358bf45b945de9e6030', 'Laura de Lange, Hanrie Coetzee, Catherine Parkinson, Arthur Attwell'],
  ['910d41b30d9b5891bcdf483c30c84272', 'Nicola Rijsdijk, Maya Marshak, Tarryn-Anne Anderson']
];
function node(tag, text) {
  const el = document.createElement(tag);
  if (text) el.textContent = text;
  return el;
}
const alternatives = document.getElementById('alternatives');
alternatives.querySelector('.online').textContent = 'No companion book is reproduced. Try a permitted printed copy first, or teach a related skill with one of these original alternatives. Use Mixed pack for credits, references and extra resources. Leave out private notes. Changes last only in this tab.';
const register = node('section');
register.id = 'register';
register.hidden = true;
alternatives.before(register);
const edition = document.querySelector('.edition').textContent;
register.append(node('strong', 'Paper register 1 · ' + edition), node('h2', 'Check the pack together'),
  node('p', 'Match each title, edition and task to the assignment. Add any permitted sheets yourself. This pack never retrieves files. If a match or permission is uncertain, use an original alternative or defer.'),
  node('h3', 'Printable · Flask and Lamp originals'),
  node('p', 'Starter channel 017d5ac6ddb758548e2ee08e36173b0e · v1. Paper practice only. Using the digital controls and submitting online are deferred.'));
for (const [title, id, target] of owned) {
  const row = node('div');
  row.append(node('b', title), ' · ' + target, node('small', 'Node ' + id));
  register.append(row);
}
register.append(node('h3', 'Companion books · separate rights'),
  node('p', 'Book channel 2d7b056d668a58ee9244ccf76108cbdb · version unverified. Project notes list Book Dash and CC BY. Verify each installed edition, creator credit and licence version before copying. Keep credits and changes with any attachment. Book text and pictures are excluded.'));
const bookRows = node('div');
register.append(bookRows);
const extras = node('div');
extras.id = 'extra-resources';
const add = node('button', 'Add a resource');
add.type = 'button';
add.className = 'online';
const tally = node('p');
tally.setAttribute('role','status');
const manual = node('p', 'Check first for a permitted printable copy. Enter only non-private labels, credit and original tasks. Add a PDF, video, activity or reading here. Review the final list below. Changes last only in this tab.');
manual.className = 'online';
register.append(manual, add, extras, tally);
const items = new Set();
function totals() {
  const counts = {Printable:owned.length, Alternative:0, Deferred:0};
  for (const item of items) counts[item.state]++;
  tally.textContent = 'Printable ' + counts.Printable + ' · Alternative ' + counts.Alternative +
    ' · Deferred ' + counts.Deferred + '. Check all attachments before leaving.';
}
function resource(index) {
  const book = index !== undefined;
  const activity = book ? alternatives.querySelectorAll('article')[index] : node('div');
  const task = book ? activity.querySelector('.task') : node('p');
  const original = task.textContent;
  const subject = book ? activity.querySelector('h3').textContent : 'Resource ' + (++serial);
  const bookName = book ? activity.querySelector('i').textContent : '';
  const summary = node('div');
  summary.className = 'resource-summary';
  const state = node('b');
  const detail = node('span');
  const controls = node('div');
  controls.className = 'online resource-controls';
  if (book) {
    bookRows.append(summary);
    summary.append(state, detail, node('small', 'Node ' + books[index][0] + ' · ' + books[index][1]));
  } else {
    extras.append(activity);
    activity.className = 'manual-resource';
    summary.append(state, detail, task);
    controls.append(node('h3', subject));
  }
  function field(caption, type = 'text', length = 100) {
    const label = node('label', caption);
    const input = node(type === 'area' ? 'textarea' : 'input');
    if (type !== 'area') input.type = type;
    else input.rows = 4;
    input.autocomplete = 'off';
    input.maxLength = length;
    label.append(input);
    controls.append(label);
    return input;
  }
  const name = book ? null : field('Resource title and type · e.g. video');
  const ref = field('Resource ID or title and edition to match');
  const rights = field('Creator and permission or restriction', 'text', 140);
  const choice = node('select');
  const label = node('label', 'Action for ' + subject);
  label.append(choice);
  controls.append(label);
  if (book) choice.add(new Option('Use alternative', 'keep'));
  choice.add(new Option('Defer', 'defer'));
  choice.add(new Option('Attach a permitted print copy', 'attach'));
  choice.add(new Option('Write an alternative', 'custom'));
  const copy = field('Printable file, page or paper label');
  const verified = field('I matched this edition and checked permission, credit and availability.', 'checkbox');
  const replacement = field('Replacement for ' + subject, 'area', 400);
  const skill = book ? null : field('Digital skill or missing experience to defer');
  const item = {state:'Deferred'};
  items.add(item);
  function refresh(event) {
    if (event && event.target !== verified) verified.checked = false;
    const custom = choice.value === 'custom', attach = choice.value === 'attach';
    replacement.parentNode.hidden = !custom;
    copy.parentNode.hidden = verified.parentNode.hidden = !attach;
    const required = [name, ...(custom ? [replacement] : []), ...(attach ? [ref, rights, copy, verified] : [])].filter(Boolean);
    item.missing = required.find(el => el === verified ? !el.checked : !el.value.trim());
    item.missing?.setCustomValidity('Complete this item or choose Defer. Give each extra resource a title.');
    for (const el of [name, replacement, ref, rights, copy, verified]) {
      if (el && el !== item.missing) el.setCustomValidity('');
    }
    const pending = !!item.missing || choice.value === 'defer';
    item.state = pending ? 'Deferred' : attach ? 'Printable' : 'Alternative';
    const title = book ? bookName : name.value.trim() || subject;
    const match = [ref.value.trim(), rights.value.trim()].filter(Boolean).join(' · ');
    const action = pending ? 'Deferred. Revisit with an adult when the resource is available.' :
      attach ? 'Attach separately · ' + copy.value.trim() : custom ? replacement.value.trim() : original;
    task.textContent = action;
    if (skill?.value.trim()) task.append(' Deferred skill · ' + skill.value.trim());
    state.textContent = item.state + ' · ' + title;
    detail.textContent = (match ? ' · ' + match : '') + (book ? ' → ' + subject : '');
    if (book) {
      activity.querySelector('.source').textContent = item.state + ' · Book Dash · ' + title +
        (match ? ' · ' + match : '');
    }
    totals();
  }
  controls.oninput = controls.onchange = refresh;
  if (!book) {
    const remove = node('button', 'Remove ' + subject);
    remove.type = 'button';
    remove.onclick = () => {
      if (!confirm('Remove this resource from the pack?')) return;
      items.delete(item);
      activity.remove();
      totals();
      add.focus();
    };
    controls.append(remove);
  }
  activity.append(controls);
  if (!book) activity.append(summary);
  refresh();
  name?.focus();
}
let serial = 0;
books.forEach((_, i) => resource(i));
add.onclick = () => resource();
pack.add(new Option('Mixed pack · all sheets and resource list', 'mixed'));
document.getElementById('print').onclick = () => {
  if (pack.value === 'alternatives' || pack.value === 'mixed') {
    for (const {missing} of items) {
      if (missing && !missing.closest('section').hidden) {
        missing.focus();
        missing.reportValidity();
        return;
      }
    }
  }
  window.print();
};
document.getElementById('controls').hidden = false;
