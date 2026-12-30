'use strict';
const providerLibrary = (() => {
  const get = name => document.getElementById('provider-' + name);
  const packs = () => plan.providers || [];
  let candidate, undo, ticket = 0;

  function reset(clearInput = false) {
    ticket++;
    candidate = null;
    get('agree').checked = false;
    get('accept').disabled = get('review').hidden = true;
    get('candidate').replaceChildren();
    get('selection').textContent = '';
    get('status').textContent = '';
    if (clearInput) get('form').reset();
    return ticket;
  }
  function status(text) {
    get('status').textContent = text;
    get('status').focus();
  }
  function change(next, message, reverting = false) {
    const previous = packs();
    update(draft => {
      if (next.length) draft.providers = next;
      else delete draft.providers;
    }, selected, () => {
      reset(true);
      undo = reverting ? null : previous;
      get('undo').hidden = !undo;
      status(message);
    });
  }
  function sheet(pack, lesson) {
    const lines = [lesson.title, pack.title + ' · ' + pack.publisher,
      pack.id + ' v' + pack.version + ' / ' + lesson.id, pack.rights, '', lesson.objective, ''];
    if (lesson.materials.length) lines.push('Materials', ...lesson.materials.map(m => '• ' + m), '');
    lines.push(lesson.instructions, '');
    lesson.assessment.forEach((question, index) => {
      lines.push((index + 1) + '. ' + question, '', '_________________________________', '');
    });
    return lines.join('\n');
  }
  function printSheet(text) {
    const output = node('pre', text);
    output.id = 'lesson-print';
    document.body.append(output);
    document.body.classList.add('print-lesson');
    try { window.print(); }
    finally {
      document.body.classList.remove('print-lesson');
      output.remove();
    }
  }
  function tutorQuestion(reference) {
    const area = node('details', '');
    const label = node('label', 'One question about this lesson');
    const question = node('input');
    question.maxLength = 240;
    question.autocomplete = 'off';
    question.spellcheck = false;
    label.append(question);
    area.append(node('summary', 'Ask a tutor about this lesson'),
      node('p', 'Choose the learner profile first. Use a verified adult channel and agree on supervision. Leave names, contacts and personal details out. Nothing is sent.'),
      label, button('Choose evidence for this question', () => {
        const text = question.value.trim();
        if (!text) return question.focus();
        if (!workRows(learningPeriod()?.goals || []).length)
          return status('Choose a learner and teaching period with saved work before preparing a tutor copy.');
        if ((el('work-list').querySelector('input:checked') ||
             [...el('handover').querySelectorAll('input')].some(field => field.value)) &&
            !confirm('Clear the current copy details and selection to prepare a new tutor question?')) return;
        // Reuse the learner's isolated copy preview. Start with all evidence
        // unselected and no scores, task references or existing copy details.
        el('learning').open = el('portfolio').open = true;
        el('work-recipient').value = 'Educator handover';
        resetRecipient();
        el('work-all').click();
        el('handover-role').value = 'Tutor';
        el('handover-goals').value = reference;
        el('handover-questions').value = text;
        question.value = '';
        previewWork();
        el('work-message').textContent = 'Tutor question for ' + plan.people[selected].name +
          '. Select only work this tutor should see. Check the preview. Record a paper reply as a Reviewer comment.';
        el('work-message').focus();
      }));
    return area;
  }

  function publication(pack, block) {
    const info = pack.publication;
    if (!info) return;
    block.append(node('p', info.collection + ' · ' + (info.print ? 'Check print conditions above' : 'Screen review only') +
      ' · Prerequisites · ' + (info.prerequisites.join(', ') || 'None')));
    const log = node('details', '');
    log.append(node('summary', 'Edition history'));
    for (const entry of info.changes) log.append(node('p', 'v' + entry.version + ' · ' + entry.note));
    block.append(log);
  }

  function show(pack, saved) {
    const block = node('details', '');
    block.open = !saved;
    block.append(node('summary', pack.title + ' · v' + pack.version + ' · ' + pack.publisher),
      node('p', pack.id + ' · ' + pack.rights));
    publication(pack, block);
    for (const lesson of pack.lessons) {
      const detail = node('details', '');
      const text = sheet(pack, lesson);
      detail.append(node('summary', lesson.title), node('pre', text));
      if (saved && pack.publication?.print !== false) {
        const ref = pack.id + ' v' + pack.version + ' / ' + lesson.id;
        detail.append(button('Plan this lesson', () => learningWeek.offer(lesson.title, ref)),
          button('Save learner sheet', () => download('family-lesson.txt', text)));
        if (!window.LampNative) detail.append(button('Print learner sheet', () => printSheet(text)));
        if (pack.tutoring.length) detail.append(tutorQuestion(ref));
      }
      block.append(detail);
    }
    if (pack.tutoring.length) {
      const offers = node('details', '');
      offers.append(node('summary', 'Optional tutoring for adults to review'),
        node('p', 'No booking or contact is made. Verify the provider independently before making an enquiry.'));
      for (const offer of pack.tutoring) offers.append(node('p', offer));
      if (saved) offers.append(button('Prepare a tutor enquiry', () => {
        offers.append(node('p', 'In the learning portal, open Plan my week → Ask an educator about tutoring for a printable enquiry. Choose one offer and ask about fees, availability and supervision. Leave learner records out.'));
        offers.querySelector('button').remove();
      }));
      block.children[1].after(offers);
    }
    if (saved) block.append(button('Remove pack', () => {
      if (confirm('Remove ' + pack.title + ' from the library? Scheduled activities will remain.'))
        change(packs().filter(p => p.id !== pack.id), 'Pack removed. Scheduled activities are unchanged.');
    }));
    return block;
  }
  function describeChange(pack, old) {
    if (!old) return 'New unit · v' + pack.version;
    const changes = [];
    const earlier = new Map(old.lessons.map(lesson => [lesson.id, lesson]));
    for (const lesson of pack.lessons) {
      const prior = earlier.get(lesson.id);
      earlier.delete(lesson.id);
      if (!prior) changes.push('New lesson · ' + lesson.title);
      else {
        const fields = ['title', 'objective', 'instructions', 'materials', 'assessment']
          .filter(field => JSON.stringify(lesson[field]) !== JSON.stringify(prior[field]));
        if (fields.length) changes.push(lesson.title + ' · changed ' + fields.join(', '));
        if (fields.includes('assessment')) {
          const count = Math.max(prior.assessment.length, lesson.assessment.length);
          for (let i = 0; i < count; i++) {
            if (prior.assessment[i] === lesson.assessment[i]) continue;
            changes.push('Question ' + (i + 1) + ' before · ' + (prior.assessment[i] || 'None'),
              'After · ' + (lesson.assessment[i] || 'Removed'));
          }
        }
      }
    }
    for (const lesson of earlier.values()) changes.push('Removed lesson · ' + lesson.title);
    if (pack.rights !== old.rights || pack.publication?.print !== old.publication?.print)
      changes.push('Printing or rights changed');
    return 'Replaces v' + old.version + ' with v' + pack.version + '. All worksheets in this unit get the new edition.' +
      '\n' + (changes.join('\n') || 'Lesson content unchanged.');
  }

  function chosen() {
    if (!candidate) return [];
    if (!candidate.units) return [candidate];
    const ids = new Set([...get('candidate').querySelectorAll('input:checked')].map(input => input.value));
    return candidate.units.filter(unit => ids.has(unit.id));
  }
  function selection() {
    const units = chosen();
    get('accept').disabled = !units.length || !get('agree').checked;
    get('selection').textContent = units.length ?
      'Selected · ' + units.map(unit => unit.id + ' v' + unit.version).join(', ') : 'Select at least one new or updated unit.';
  }
  function display(candidate) {
    const panel = get('candidate');
    const old = unit => packs().find(p => p.id === unit.id);
    if (candidate.units) {
      panel.append(node('h3', candidate.title + ' · ' + candidate.publisher));
      for (const unit of candidate.units) {
        const field = node('input');
        field.type = 'checkbox';
        field.value = unit.id;
        field.disabled = candidate.unchanged.includes(unit.id);
        field.onchange = () => { get('agree').checked = false; selection(); };
        const label = node('label', '');
        label.className = 'check';
        label.append(field, node('span', unit.title + ' · v' + unit.version));
        panel.append(label, node('pre', field.disabled ? 'Already saved · unchanged' : describeChange(unit, old(unit))),
          node('p', 'Edition code · ' + candidate.checks[unit.id]), show(unit, false));
      }
      status('Review the contents and choose units. Identical editions stay in place.');
    } else {
      panel.append(show(candidate, false));
      status(old(candidate) ? describeChange(candidate, old(candidate)) : 'New pack. Review each lesson and permission before saving.');
    }
    get('review').hidden = false;
    selection();
  }
  function render() {
    get('saved').replaceChildren(...packs().map(p => show(p, true)));
    if (!packs().length) get('saved').textContent = 'No packs saved yet.';
  }
  function clear() {
    reset(true);
    get('saved').replaceChildren();
    undo = null;
  }

  get('text').oninput = () => {
    reset();
    get('file').value = '';
  };
  get('file').onchange = async () => {
    const id = reset();
    get('text').value = '';
    const file = get('file').files[0];
    if (!file) return;
    if (file.size > 131072) return status('Choose a pack of up to 128 KiB.');
    try {
      const raw = new TextDecoder('utf-8', {fatal:true}).decode(await file.arrayBuffer());
      if (key && id === ticket) get('text').value = raw;
    } catch {
      if (key && id === ticket) status('Choose a readable UTF-8 JSON file.');
    }
  };
  get('form').onsubmit = async event => {
    event.preventDefault();
    const id = reset();
    const text = get('text').value;
    if (new Blob([text]).size > 131072) return status('Choose a pack of up to 128 KiB.');
    try {
      const pack = await api('bundle', {text});
      if (!key || id !== ticket) return;
      candidate = pack;
      display(pack);
    } catch (error) {
      if (key && id === ticket) status(error.message);
    }
  };
  get('agree').onchange = selection;
  get('accept').onclick = () => {
    const units = chosen();
    if (!units.length || !get('agree').checked) return;
    const library = new Map(packs().map(unit => [unit.id, unit]));
    for (const unit of units) library.set(unit.id, unit);
    change([...library.values()], 'Selection saved in the private planner.');
  };
  get('clear').onclick = () => reset(true);
  get('undo').onclick = () => { if (undo) change(undo, 'Previous library restored.', true); };
  return {render, clear};
})();
