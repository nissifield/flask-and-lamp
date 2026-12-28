'use strict';
// Blank, editable planning prompts. No profile lookup or storage on public pages.
const sheets = {
  family: ['Start with a shared goal. Keep individual feedback in a separate folder.',
    'What would we like to find out?', 'Available days and time to keep free', 'Together · activity and materials',
    'Independent practice and adult support', 'What will we collect or hear?', 'Review day and next step'],
  sg: ['Adapt this primary learning outline to the family’s arrangements. Only add assessment dates that have been confirmed for the individual learner.',
    'Subject or language and learning objective', 'Materials, curriculum and teaching arrangements',
    'Weekly rhythm and community activities', 'Selected work sample · private folder reference',
    'Family practice, gaps and next step', 'Individual arrangements to check · no medical details'],
  ph: ['Choose a week, month or quarter to match the school’s plan. Agree with the adviser which tasks are for practice and which assessments the school will arrange.',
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
  sg: ['Confirm the scope of your primary exemption, any earlier assessment and individual instructions. One project cannot establish curriculum coverage.',
    ['MOE · Exemptions', 'https://www.moe.gov.sg/primary/compulsory-education/exemptions'],
    ['Singapore Statutes Online · Exemption Order, paragraph 3', 'https://sso.agc.gov.sg/SL/CEA2000-OR1']],
  ph: ['Confirm current instructions, competencies, review cadence and school-arranged assessments with the participating school.',
    ['DepEd Order 001, s. 2022 · Homeschooling Program (PDF)', 'https://www.deped.gov.ph/wp-content/uploads/2022/01/DO_s2022_001.pdf#page=11']],
  vic: ['Check which learning areas and samples suit this Victorian plan and review.',
    ['VRQA · Learning plans', 'https://www2.vrqa.vic.gov.au/develop-home-education-learning-plan'],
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
const shared = ['goal', 'materials', 'calendar', 'language'];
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
  let status = 'Source reviewed for this example';
  if (['sg', 'ph'].includes(model.value)) status = 'Source text could not be verified';
  if (model.value === 'ny') status = 'Only indexed text from NYSED was available';
  const stale = Date.now() >= Date.UTC(2027, 5, 28);
  get('source-date').textContent = status
    + ' · 28 December 2026. Local review pending.' + (stale ? ' Recheck this dated example before use.' : '');
  get('uncertainty').textContent = question;
}
function promptRow(prompt, index, enabled) {
  const row = document.createElement('div');
  row.className = 'prompt';
  const toggle = document.createElement('input');
  toggle.type = 'checkbox';
  toggle.checked = enabled;
  toggle.setAttribute('aria-label', 'Include prompt ' + (index + 1));
  const input = document.createElement('input');
  input.type = 'text';
  input.maxLength = 100;
  input.value = prompt;
  input.setAttribute('aria-label', 'Prompt ' + (index + 1));
  row.append(toggle, input);
  return row;
}
function promptValues() {
  return Array.from(get('prompts').children, row => ({
    label: row.lastChild.value, enabled: row.firstChild.checked
  }));
}
function renderPrompts() {
  const index = current === 'ph' && get('ph-copy').value === 'index';
  const prompts = index ? portfolio : sheets[current].slice(1);
  const key = index ? 'portfolio' : current;
  const draft = drafts.get(key);
  get('prompts').replaceChildren(...prompts.map((text, i) =>
    promptRow(draft?.prompts[i].label ?? text, i, draft?.prompts[i].enabled ?? (current !== 'ab' || i !== 5))));
}
function switchModel() {
  current = model.value;
  get('context').textContent = sheets[current][0];
  get('notice').textContent = '';
  get('common').hidden = get('settings').hidden = current === 'tutor';
  get('sg-options').hidden = current !== 'sg';
  get('ph-options').hidden = current !== 'ph';
  for (const id of settings) {
    get(id).value = drafts.get(current)?.[id] ?? (id === 'date-format' ? 'dmy' : '');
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
  const index = ph && get('ph-copy').value === 'index';
  const prompts = promptValues();
  const draft = Object.fromEntries(settings.map(id => [id, get(id).value]));
  if (index) drafts.set('portfolio', {prompts});
  draft.prompts = index ? drafts.get('ph')?.prompts : prompts;
  drafts.set(current, draft);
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
    ['Goal', 'Task', 'Calendar', 'Teaching'].forEach((label, i) => add(label, get(shared[i]).value.trim()));
  }
  if (ph) {
    add('Copy', get('ph-copy').selectedOptions[0].textContent);
    add('Competency', get('competency').value.trim());
    add('School arrangement', get('school').value.trim());
  }
  get('overview').replaceChildren(...overview);
  get('blanks').replaceChildren(...prompts.map(({label, enabled}) => {
    const line = element('p', label.trim());
    line.hidden = !enabled;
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
  get('paper').classList.toggle('filled', overview.length > 0 || dates.length > 0);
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
  date.setAttribute('aria-label', name + ' confirmed date');
  const prep = document.createElement('input');
  prep.id = 'prep-' + i;
  prep.type = 'text';
  prep.maxLength = 65;
  prep.placeholder = 'Optional family preparation reminder';
  prep.setAttribute('aria-label', name + ' preparation reminder');
  get('checkpoints').append(label, date, prep);
});
function resetExample() {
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
  drafts.clear();
  get('editor').reset();
  for (const details of get('editor').querySelectorAll('details')) details.open = false;
  switchModel();
  get('notice').textContent = 'All drafts cleared.';
}
get('editor').addEventListener('submit', event => event.preventDefault());
function update(event) {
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
get('clear-all').onclick = clearAll;
get('planning-print').onclick = () => window.print();
if (location.hash === '#tutor') model.value = 'tutor';
get('editor').hidden = false;
window.addEventListener('pagehide', clearAll);
switchModel();
