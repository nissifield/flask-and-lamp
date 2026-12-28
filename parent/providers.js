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
  function show(pack, saved) {
    const block = node('details', '');
    block.open = !saved;
    block.append(node('summary', pack.title + ' · v' + pack.version + ' · ' + pack.publisher),
      node('p', pack.id + ' · ' + pack.rights));
    for (const lesson of pack.lessons) {
      const detail = node('details', '');
      const text = sheet(pack, lesson);
      detail.append(node('summary', lesson.title), node('pre', text));
      if (saved) {
        const ref = pack.id + ' v' + pack.version + ' / ' + lesson.id;
        detail.append(button('Plan this lesson', () => learningWeek.offer(lesson.title, ref)),
          button('Save learner sheet', () => download('family-lesson.txt', text)));
        if (!window.LampNative) detail.append(button('Print learner sheet', () => printSheet(text)));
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
      const old = packs().find(p => p.id === pack.id);
      get('candidate').append(show(pack, false));
      get('review').hidden = false;
      status(old ? 'Replaces v' + old.version + ' with v' + pack.version + '. Existing weekly references stay unchanged.'
        : 'New pack. Review each lesson and permission before saving.');
    } catch (error) {
      if (key && id === ticket) status(error.message);
    }
  };
  get('agree').onchange = () => { get('accept').disabled = !candidate || !get('agree').checked; };
  get('accept').onclick = () => {
    if (candidate && get('agree').checked)
      change([...packs().filter(p => p.id !== candidate.id), candidate], 'Pack saved in the private planner.');
  };
  get('clear').onclick = () => reset(true);
  get('undo').onclick = () => { if (undo) change(undo, 'Previous library restored.', true); };
  return {render, clear};
})();
