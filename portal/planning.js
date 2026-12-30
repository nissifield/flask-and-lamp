'use strict';
// Blank, editable planning prompts. No profile lookup, network requests or automatic storage.
const sheets = {
  family: ['Start with a shared goal. Keep individual feedback in a separate folder.',
    'What would we like to find out?', 'Available days and time to keep free', 'Together · activity and materials',
    'Independent practice and adult support', 'What will we collect or hear?', 'Review day and next step'],
  sg: ['Adapt this primary learning outline to the family’s arrangements. Only add assessment dates that have been confirmed for the individual learner.',
    'Subject or language and learning objective', 'Materials, curriculum and teaching arrangements',
    'Weekly rhythm and community activities', 'Selected work sample · private folder reference',
    'Family practice, gaps and next step', 'Individual arrangements to check · no medical details'],
  ph: ['Use the period agreed with your school. Agree with the adviser which tasks are for practice and which assessments the school will arrange.',
    'Learning area · Larangan ng pagkatuto', 'Task · Gawain, materials and allowed adult help',
    'Written work to keep', 'Performance task or demonstration', 'Observation during practice', 'Paper portfolio reference and next step'],
  vic: ['Use one project to describe learning across several areas. Include a selected sample from this learner.',
    'Interest and project', 'Learning areas and intended skills', 'When, where and how we will teach',
    'Resources and support', 'Work sample and what it shows', 'Next opportunity to practise'],
  ny: ['Use the family’s own reporting period and verify requirements with the district.',
    'Period and individual plan reference', 'Subjects and resources', 'Learning activities and time recorded',
    'Progress by subject', 'Assessment evidence and gaps', 'Questions for the next review'],
  tx: ['Choose the topics that matter to the family. Skip any prompts you do not need.',
    'Subject and aim', 'Resource or book', 'Shared activity', 'Independent practice', 'Evidence', 'Next week'],
  eng: ['Try a narrative account using the learner’s own interests.',
    'What sparked our interest?', 'How the week fits together', 'Resources and experiences', 'Examples of learning',
    'Support or adjustments', 'What we plan to try next'],
  ab: ['Choose supervision or notification only as appropriate. Add the educator prompt only if you want a handover.',
    'Learning approach', 'Goals', 'Materials and teaching activities', 'Evidence of progress', 'Next steps',
    'Optional supervising educator review'],
  nz: ['Prepare an individual account for each learner even when activities are shared.',
    'Learner’s starting point', 'Programme goals and resources', 'Regular learning rhythm', 'A shared project',
    'Individual work sample and reflection', 'How we will check progress'],
  za: ['Adapt the record to the learner’s phase and the relevant provincial guidance.',
    'Learning phase and period', 'Attendance record reference', 'Educational support provided',
    'Work samples and portfolio references', 'Ongoing assessment and progress', 'Review or phase assessment arrangements'],
  tutor: ['For an adult to complete and share deliberately through a trusted channel. Leave out child names, contact details and private records. Ask about supervision, fees and cancellation before agreeing.',
    'Topic and lesson edition', 'What we tried', 'One point we would like explained',
    'Example or demonstration requested', 'Questions about format, timing, cost and adult involvement',
    'What should we practise afterwards?']
};
const portfolio = [
  'Learning area · Larangan ng pagkatuto', 'Original written work · folder reference',
  'Performance task and observation', 'Learner reflection · optional',
  'Adviser comment and follow-up', 'Revised work · retain the original'
];
const sources = {
  sg: ['Ask MOE how to describe your teaching arrangements and curriculum. Confirm individual conditions and dates before adding an assessment.',
    ['MOE · Exemptions', 'https://www.moe.gov.sg/primary/compulsory-education/exemptions'],
    ['Singapore Statutes Online · Exemption Order, paragraph 3', 'https://sso.agc.gov.sg/SL/CEA2000-OR1']],
  ph: ['The 2022 order describes quarterly portfolios. Ask your school which calendar it uses, when work is due and who arranges assessments.',
    ['DepEd Order 001, s. 2022 · Homeschooling Program (PDF)', 'https://www.deped.gov.ph/wp-content/uploads/2022/01/DO_s2022_001.pdf#page=11'],
    ['DepEd Order 009, s. 2026 · Three-term calendar (PDF)', 'https://ozamiz.deped.gov.ph/wp-content/uploads/2026/04/DM-208-S.-2026.pdf#page=3']],
  vic: ['Check which learning areas and samples suit this Victorian plan and review.',
    ['VRQA · Learning plans', 'https://www2.vrqa.vic.gov.au/develop-home-education-learning-plan'],
    ['VRQA · Registration', 'https://www2.vrqa.vic.gov.au/register-home-educate'],
    ['VRQA · Reviews', 'https://www2.vrqa.vic.gov.au/understand-home-education-reviews']],
  ny: ['Check the individual plan, reporting period and quarterly review details with the district.',
    ['NYSED · Home instruction questions and answers', 'https://www.nysed.gov/nonpublic-schools/home-instruction-questions-and-answers']],
  tx: ['Confirm the family’s local arrangements in Texas. No reporting period is preselected.',
    ['Texas Education Agency · Homeschool information', 'https://tea.texas.gov/about-tea/contact-us/complaints/information-about-homeschool']],
  eng: ['This example covers England only. Check individual arrangements locally.',
    ['GOV.UK · Educating your child at home', 'https://www.gov.uk/home-education']],
  ab: ['Check which Alberta arrangement applies and who should see work.',
    ['Alberta · Home education', 'https://www.alberta.ca/home-education']],
  nz: ['Check the current individual programme and application instructions.',
    ['Ministry of Education · Apply to home educate', 'https://www.education.govt.nz/parents-and-caregivers/schools-year-0-13/home-education/apply-home-educate-your-child']],
  za: ['Check the phase, records and current provincial guidance locally.',
    ['Department of Basic Education · Home education', 'https://www.education.gov.za/Informationfor/Parents/HomeSchooling/tabid/406/Default.aspx']]
};
const get = id => document.getElementById(id);
const model = get('model');
const shared = ['goal', 'materials', 'calendar', 'language', 'evidence'];
const settings = ['sheet-name', 'programme', 'region', 'period', 'reviewer', 'review', 'date-format'];
const checkpoints = ['Earlier assessment', 'PSLE', 'National Education Quiz'];
// Only the current document holds drafts. Never use profile, URL or browser storage.
const drafts = new Map();
let current = '';
function element(tag, text) {
  const node = document.createElement(tag);
  node.textContent = text;
  return node;
}
function displaySources() {
  const info = sources[model.value];
  get('sources').hidden = !info;
  if (!info) return;
  const [question, ...links] = info;
  get('source-links').replaceChildren(...links.map(([name, url]) => {
    const item = document.createElement('li');
    const link = element('a', name);
    link.href = url;
    link.target = '_blank';
    link.rel = 'noopener noreferrer';
    item.append(link);
    return item;
  }));
  const updates = {
    sg: 'Exemption Order excerpt checked. MOE application steps unverified',
    ph: 'DepEd order excerpts checked. Ask your school for its current forms',
    vic: 'VRQA forms checked. The planning templates are optional'
  };
  const day = updates[model.value] ? 30 : 28;
  const status = updates[model.value] || (model.value === 'ny' ?
    'Only indexed text from NYSED was available' : 'Source reviewed for this example');
  const stale = Date.now() >= Date.UTC(2027, 5, day);
  get('source-date').textContent = status + ' · ' + day + ' December 2026. Local review pending.' +
    (stale ? ' Recheck this dated example before use.' : '');
  get('uncertainty').textContent = question;
}
const maxPrompts = 10;
function promptRow({label, enabled, answer}, index) {
  const row = document.createElement('div');
  row.className = 'prompt';
  const toggle = document.createElement('input');
  toggle.type = 'checkbox';
  toggle.checked = enabled;
  toggle.setAttribute('aria-label', 'Include prompt ' + (index + 1));
  const input = document.createElement('input');
  input.type = 'text';
  input.maxLength = 100;
  input.value = label;
  input.setAttribute('aria-label', 'Prompt ' + (index + 1));
  const value = document.createElement('input');
  value.type = 'text';
  value.maxLength = 160;
  value.placeholder = 'Optional short entry';
  value.value = answer;
  value.setAttribute('aria-label', 'Entry ' + (index + 1));
  row.append(toggle, input, value);
  if (index >= 6) {
    const remove = element('button', 'Remove field ' + (index + 1));
    remove.type = 'button';
    remove.onclick = () => {
      if ((input.value || value.value) && !confirm('Remove this heading and its entry?')) return;
      const next = promptValues();
      next.splice(index, 1);
      setPrompts(next);
      preview();
      get('add-field').focus();
    };
    row.append(remove);
  }
  return row;
}
function promptValues() {
  return Array.from(get('prompts').children, row => ({
    label: row.children[1].value, enabled: row.firstChild.checked, answer: row.children[2].value
  }));
}
function setPrompts(rows) {
  get('prompts').replaceChildren(...rows.map(promptRow));
  get('add-field').disabled = rows.length >= maxPrompts;
}
get('add-field').onclick = () => {
  const rows = promptValues();
  rows.push({label:'', answer:'', enabled:true});
  setPrompts(rows);
  preview();
  get('prompts').lastChild.children[1].focus();
};
function promptKey() {
  return current === 'ph' && get('ph-copy').value === 'index' ? 'portfolio' : current;
}
function examplePrompts() {
  return promptKey() === 'portfolio' ? portfolio : sheets[current].slice(1);
}
function comparePrompts(prompts) {
  const example = examplePrompts();
  const differences = [];
  prompts.forEach(({label}, i) => {
    if (example[i] === label) return;
    const item = element('li', 'Prompt ' + (i + 1) + ' · ' + (label.trim() || 'Blank heading'));
    item.append(element('div', example[i] ? 'Current example · ' + example[i] : 'Added by family'));
    differences.push(item);
  });
  const panel = get('compare-prompts');
  panel.hidden = differences.length === 0;
  if (panel.hidden) panel.open = false;
  get('differences').replaceChildren(...differences);
}
function renderPrompts() {
  const key = promptKey();
  const prompts = examplePrompts();
  const draft = drafts.get(key);
  setPrompts(draft?.prompts ?? prompts.map((label,i) => ({
    label, enabled: current !== 'ab' || i !== 5, answer:''
  })));
  get('local-note').value = draft?.note ?? '';
}
function switchModel() {
  current = model.value;
  get('context').textContent = sheets[current][0];
  get('notice').textContent = '';
  get('common').hidden = get('settings').hidden = current === 'tutor';
  get('sg-options').hidden = current !== 'sg';
  get('ph-options').hidden = current !== 'ph';
  for (const id of settings) {
    get(id).value = drafts.get(current)?.settings?.[id] ?? (id === 'date-format' ? 'dmy' : '');
  }
  displaySources();
  renderPrompts();
  preview();
}
function formatDate(value) {
  const [year, month, day] = value.split('-');
  if (get('date-format').value === 'ymd') return value;
  return get('date-format').value === 'mdy' ? [month, day, year].join('/') : [day, month, year].join('/');
}
function preview() {
  const tutor = current === 'tutor';
  const ph = current === 'ph';
  generation++;
  get('file-status').textContent = '';
  const prompts = promptValues();
  comparePrompts(prompts);
  const previous = drafts.get(promptKey());
  const edition = previous ? previous.edition : worksheetEdition;
  drafts.set(promptKey(), {prompts, note: get('local-note').value, edition});
  get('worksheet-origin').textContent = originLabel(current, edition);
  drafts.get(current).settings = values(current === 'tutor' ? ['sheet-name'] : settings);
  get('sheet-kind').textContent = model.selectedOptions[0].textContent;
  get('paper-name').textContent = get('sheet-name').value.trim() || (tutor ? 'Tutoring enquiry' : 'Our plan');
  get('paper').className = get('size').value;
  const overview = [];
  function add(label, value) {
    if (value) overview.push(element('div', label + ' · ' + value));
  }
  if (!tutor) {
    add('Plan', ['programme', 'region', 'period', 'reviewer'].map(id => get(id).value.trim()).filter(Boolean).join(' · '));
    if (get('review').value) add('Review', formatDate(get('review').value));
    ['Goal', 'Task', 'Calendar', 'Teaching', 'Evidence'].forEach((label, i) => add(label, get(shared[i]).value.trim()));
  }
  if (ph) {
    add('Copy', get('ph-copy').selectedOptions[0].textContent);
    add('Competency', get('competency').value.trim());
    add('School arrangement', get('school').value.trim());
  }
  get('overview').replaceChildren(...overview);
  get('blanks').replaceChildren(...prompts.map(({label, enabled, answer}) => {
    const line = element('p', label.trim());
    line.hidden = !enabled;
    if (enabled && answer.trim()) {
      line.className = 'answered';
      line.append(element('span', answer.trim()));
    }
    return line;
  }));
  const dates = [];
  if (current === 'sg') {
    checkpoints.forEach((name, i) => {
      const enabled = get('check-' + i).checked;
      const input = get('when-' + i);
      input.disabled = !enabled;
      const prep = get('prep-' + i);
      prep.hidden = !enabled;
      if (enabled) {
        const date = input.value ? formatDate(input.value) : 'Confirm date __________';
        dates.push(element('div', name + ' · ' + date + (prep.value.trim() ? ' · ' + prep.value.trim() : '')));
      }
    });
  }
  get('dates').replaceChildren(...dates);
  get('sheet-note').textContent = tutor ? 'Adult enquiry · Check what you want to share before sending.'
    : ph ? 'Planning draft · Home practice carries no official grade here. Confirm assessments with the school.'
    : 'Family planning draft · Check local arrangements before use.';
  // Allow more writing room on a blank copy.
  get('paper').classList.toggle('filled', overview.length > 0 || dates.length > 0 || prompts.length > 6);
}
checkpoints.forEach((name, i) => {
  const label = element('label', name);
  const toggle = document.createElement('input');
  toggle.type = 'checkbox';
  toggle.id = 'check-' + i;
  label.prepend(toggle);
  const date = document.createElement('input');
  date.id = 'when-' + i;
  date.type = 'date';
  date.min = '0001-01-01';
  date.max = '9999-12-31';
  date.setAttribute('aria-label', name + ' confirmed date');
  const prep = document.createElement('input');
  prep.id = 'prep-' + i;
  prep.type = 'text';
  prep.maxLength = 65;
  prep.placeholder = 'Optional family preparation reminder';
  prep.setAttribute('aria-label', name + ' preparation reminder');
  get('checkpoints').append(label, date, prep);
});
// Only user-entered data is portable. The current page supplies all guidance, links and controls.
let generation = 0;
const copySchema = 'flask-lamp-planning-2';
const previousSchema = 'flask-lamp-planning-1';
// Edition identifies the project's prompts, never a regulator's form or a source review.
const worksheetEdition = 1;
function originLabel(format, edition) {
  const name = [...model.options].find(option => option.value === format).textContent;
  return name + (edition === null ? ' · earlier worksheet edition unknown' :
    ' · Flask and Lamp worksheet edition ' + edition);
}
const copyLimit = 128 * 1024;
const common = [...shared, 'size', 'ph-copy', 'competency', 'school',
  ...checkpoints.flatMap((_, i) => ['check-' + i, 'when-' + i, 'prep-' + i])];
function values(ids) {
  return Object.fromEntries(ids.map(id => {
    const field = get(id);
    return [id, field.type === 'checkbox' ? field.checked : field.value];
  }));
}
function validateCopy(data) {
  const valid = ok => { if (!ok) throw Error(); };
  const object = value => value && typeof value === 'object' && !Array.isArray(value);
  const exact = (value, keys) => valid(object(value) && Object.keys(value).length === keys.length &&
    keys.every(key => Object.hasOwn(value, key)));
  function text(value, limit, multiline = false) {
    valid(typeof value === 'string' && value.length <= limit &&
      !/[\u0000-\u0009\u000b-\u001f\u007f]/.test(value) && (multiline || !value.includes('\n')));
  }
  function fields(record, ids) {
    exact(record, ids);
    for (const id of ids) {
      const input = get(id), value = record[id];
      if (input.type === 'checkbox') valid(typeof value === 'boolean');
      else if (input.options) valid([...input.options].some(option => option.value === value));
      else if (input.type === 'date') {
        valid(value === '' || (typeof value === 'string' && /^\d{4}-\d\d-\d\d$/.test(value) &&
          !value.startsWith('0000') && new Date(value + 'T00:00:00Z').toISOString().slice(0,10) === value));
      } else text(value, input.maxLength);
    }
  }
  exact(data, ['schema', 'current', 'common', 'formats']);
  const legacy = data.schema === previousSchema;
  valid((legacy || data.schema === copySchema) && typeof data.current === 'string' && Object.hasOwn(sheets, data.current));
  fields(data.common, common);
  valid(object(data.formats) && Object.hasOwn(data.formats, data.current));
  if (data.common['ph-copy'] === 'index') valid(Object.hasOwn(data.formats, 'portfolio'));
  for (const [key, draft] of Object.entries(data.formats)) {
    const fieldsForDraft = legacy ? ['prompts', 'note'] : ['prompts', 'note', 'edition'];
    if (key === 'portfolio') {
      valid(Object.hasOwn(data.formats, 'ph'));
      exact(draft, fieldsForDraft);
    } else {
      valid(Object.hasOwn(sheets, key));
      exact(draft, [...fieldsForDraft, 'settings']);
      fields(draft.settings, key === 'tutor' ? ['sheet-name'] : settings);
    }
    if (legacy) draft.edition = null;
    else valid(draft.edition === null || draft.edition === worksheetEdition);
    text(draft.note, 400, true);
    valid(Array.isArray(draft.prompts) && draft.prompts.length >= 6 && draft.prompts.length <= maxPrompts);
    for (const row of draft.prompts) {
      exact(row, ['label', 'enabled', 'answer']);
      text(row.label, 100);
      text(row.answer, 160);
      valid(typeof row.enabled === 'boolean');
    }
  }
}
function copyStatus(message) {
  get('file-status').textContent = message;
}
get('save-copy').onclick = () => {
  const data = {schema:copySchema, current, common:values(common), formats:Object.fromEntries(drafts)};
  try {
    if (!get('editor').checkValidity()) throw Error();
    validateCopy(data);
  } catch {
    copyStatus('Check dates or pasted text before saving. No file created.');
    return;
  }
  const file = new Blob([JSON.stringify(data)], {type:'application/json'});
  if (file.size > copyLimit) return copyStatus('Reduce the entries to fit 128 KiB. No file created.');
  if (!confirm(get('worksheet-origin').textContent +
      '. Save an unencrypted file of ALL drafts, hidden fields and notes for this learner?')) return;
  const link = document.createElement('a');
  link.href = URL.createObjectURL(file);
  link.download = 'family-planning.json';
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 10000);
  copyStatus('Check your downloads and keep this working file private.');
};
get('load-copy').onchange = async event => {
  const file = event.target.files[0];
  event.target.value = '';
  if (!file) return;
  const token = ++generation;
  let data;
  try {
    if (file.size > copyLimit) throw Error();
    data = JSON.parse(new TextDecoder('utf-8', {fatal:true}).decode(await file.arrayBuffer()));
    validateCopy(data);
  } catch {
    if (generation === token) copyStatus('Invalid planning copy. Check the format and 128 KiB limit. No drafts changed.');
    return;
  }
  if (generation !== token) return;
  const active = data.current === 'ph' && data.common['ph-copy'] === 'index' ? 'portfolio' : data.current;
  const name = originLabel(data.current, data.formats[active].edition);
  if (!confirm('Saved format · ' + name + '. Current format · ' + get('worksheet-origin').textContent +
      '. Open the saved format and replace ALL drafts in this tab? Unsaved changes will be lost.')) {
    copyStatus('Cancelled. No drafts changed.');
    return;
  }
  drafts.clear();
  for (const [key, draft] of Object.entries(data.formats)) drafts.set(key, draft);
  for (const id of common) {
    const field = get(id);
    if (field.type === 'checkbox') field.checked = data.common[id];
    else field.value = data.common[id];
  }
  model.value = data.current;
  switchModel();
  copyStatus('Opened this learner’s drafts. Review saved wording and dates against the current guidance before printing.');
};
function resetExample() {
  if (!confirm('Reset this example and its notes? Both Philippine copies reset together. Shared fields stay.')) return;
  drafts.delete(current);
  if (current === 'ph') {
    drafts.delete('portfolio');
    get('ph-copy').value = 'tasks';
    get('competency').value = get('school').value = '';
  }
  if (current === 'sg') checkpoints.forEach((_, i) => {
    get('check-' + i).checked = false;
    get('when-' + i).value = get('prep-' + i).value = '';
  });
  switchModel();
  get('notice').textContent = 'This example was reset. Shared topic and week were kept.';
}
function clearAll() {
  get('file-status').textContent = '';
  drafts.clear();
  get('editor').reset();
  for (const details of get('editor').querySelectorAll('details')) details.open = false;
  switchModel();
  get('notice').textContent = 'All drafts cleared.';
}
get('editor').addEventListener('submit', event => event.preventDefault());
function update(event) {
  if (event.target === get('load-copy')) return;
  if (event.target === model) switchModel();
  else {
    if (event.target === get('ph-copy')) renderPrompts();
    get('notice').textContent = '';
    preview();
  }
}
get('editor').addEventListener('input', update);
get('editor').addEventListener('change', update);
get('reset-sheet').onclick = resetExample;
get('new-format').onclick = () => {
  const format = current;
  if (!confirm('Start a blank copy for ' + originLabel(format, worksheetEdition) +
      '? Save first if you need any earlier work. All drafts and shared fields in this tab will clear.')) return;
  clearAll();
  drafts.clear();
  model.value = format;
  switchModel();
  get('notice').textContent = 'New copy started. Earlier downloads are unchanged.';
  model.focus();
};
get('clear-all').onclick = () => {
  if (confirm('Clear all drafts and reminders for this learner? Downloaded files will remain.')) clearAll();
};
get('planning-print').onclick = () => window.print();
if (location.hash === '#tutor') model.value = 'tutor';
get('editor').hidden = false;
window.addEventListener('pagehide', clearAll);
switchModel();
