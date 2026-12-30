'use strict';
const el = id => document.getElementById(id);
const countLabel = (n, noun) => n + ' ' + noun + (n === 1 ? '' : 's');
const node = (tag, text) => {
  const item = document.createElement(tag);
  item.textContent = text;
  return item;
};
function button(text, action) {
  const item = node('button', text);
  item.type = 'button';
  item.onclick = action;
  return item;
}

// Start a new editing history when the planner replaces a private entry.
// The containing form handles input, so a new field keeps its label and validation.
function freshField(field, value = '') {
  const next = field.cloneNode(false);
  next.value = value;
  field.replaceWith(next);
  return next;
}

let key = location.hash.slice(1);
history.replaceState(null, '', '/');
let newDevices = new Set();
let timeBusy = false, expiryTimer, requestKey = '';
let sites, siteProposal, siteToken, siteTimer, siteBusy = false;
let weekly, proposed, approval, weekBusy = false;
let pairings = {weekly: [], sites: []}, activeMac, weekMac, siteMac, pollVersion = 0;
const paired = (kind, mac) => pairings[kind].find(item => item.device.mac === mac);
const enrolled = d => paired('weekly', d.mac) || paired('sites', d.mac);

function selectControls() {
  const options = el('control-device');
  const devices = plan.people.flatMap(p => p.devices.filter(enrolled).map(d => ({
    mac: d.mac, text: [p.name, d.name, enrolled(d).device.ip].join(' · ')
  })));
  if (!devices.some(d => d.mac === activeMac)) {
    activeMac = plan.people[selected]?.devices.find(enrolled)?.mac;
  }
  options.replaceChildren(...devices.map(d => new Option(d.text, d.mac)));
  if (!activeMac && devices.length) {
    const placeholder = new Option('Choose another profile’s device', '');
    placeholder.disabled = true;
    options.add(placeholder, 0);
  }
  options.value = activeMac || '';
  el('control-picker').hidden = devices.length < 1 || (devices.length === 1 && !!activeMac);
  weekly = paired('weekly', activeMac);
  sites = paired('sites', activeMac);
}

function remember(kind, mac, record) {
  pollVersion++;
  pairings[kind] = pairings[kind].filter(r => r.device.mac !== mac);
  if (record?.device) pairings[kind].push(record);
  activeMac = mac;
}

function keyName(kind, result) {
  return 'flask-lamp-' + (result.paired ? 'device' : kind) + '-' + (result.tag || result.disconnected);
}

function scopeNote(record) {
  return !record.paired ? '' : record.line ?
    'This one key permits both pauses and filtering on this device. Only the control reviewed here will be enabled.' :
    'Reusing this device’s existing key. Other controls will stay unchanged.';
}

el('control-device').onchange = () => {
  if (weekBusy || siteBusy || busy || !canLeaveLearning({switching: 'select this device'})) {
    el('control-device').value = activeMac || '';
    return;
  }
  activeMac = el('control-device').value;
  el('pair-both').checked = false;
  earlierPeriod = '';
  selected = plan.people.findIndex(p => p.devices.some(d => d.mac === activeMac));
  el('add-goal').reset();
  el('learning').open = el('portfolio').open = false;
  resetTerm();
  resetCoverage();
  el('add-device').reset();
  el('assign').open = false;
  el('add-pause').reset();
  render();
  if (el('control-picker').hidden) el(weekly ? 'live-title' : 'active-sites').focus();
};

let plan, leases, selected = 0, editing, busy = false, revision = 0;

function lock() {
  if (!el('workspace')) return;
  officeFiles.reset();
  clearComparison();
  resetMarking();
  fillDeclaration();
  referenceRows.length = 0;
  providerLibrary.clear();
  learningWeek.clear();
  paperwork.clear();
  key = '';
  earlierPeriod = '';
  plan = leases = null;
  newDevices.clear();
  clearTimeout(poll);
  clearTimeout(siteTimer);
  clearTimeout(expiryTimer);
  requestKey = '';
  familyPrevious = appSignature = familyTag = null;
  sites = siteProposal = siteToken = null;
  el('sites').close();
  el('sites').remove();
  pairings = null; activeMac = weekMac = siteMac = null;
  weekly = proposed = approval = null;
  el('weekly').close();
  el('weekly').remove();
  dnsReview = null;
  el('dns').close();
  el('dns').remove();
  el('trial').close();
  el('trial').remove();
  el('editor').close();
  el('editor').remove();
  el('workspace').remove();
  el('logout').remove();
  el('locked').hidden = false;
  el('locked').querySelector('h1').focus();
  window.LampNative?.close();
}

async function api(path, data = {}) {
  const response = await fetch('/' + path, {
    method: 'POST', cache: 'no-store', credentials: 'omit',
    headers: {'Content-Type': 'application/json', Authorization: 'Bearer ' + key},
    body: JSON.stringify(data)
  });
  if (response.status === 401) {
    lock();
    throw Error('Session ended.');
  }
  if (response.status === 413) throw Error('The plan is too large. Keep it below 1 MB.');
  if (!response.ok) throw Error((await response.json()).error || 'Could not save changes.');
  const body = await response.json();
  // A delayed save or preview must never restore private data after sign-out.
  if (!key) throw Error('Session ended.');
  return body;
}

function warn(error) {
  if (!key) return;
  const target = el('editor').open ? el('problem') : el('message');
  target.textContent = error.message;
  if (target.id === 'message') target.focus();
}

async function savePlan(change, apply) {
  if (busy) return;
  busy = true;
  const draft = structuredClone(plan);
  el('workspace').setAttribute('aria-busy', 'true');
  el('dns-review').disabled = true;
  // A save replaces the sheet. Avoid checking stale equipment times meanwhile.
  el('teach-capacity').disabled = true;
  try {
    change(draft, draft.people[selected]);
    if (new TextEncoder().encode(JSON.stringify(draft)).length > 1024 * 1024) {
      throw Error('The household plan exceeds 1 MiB. Nothing was saved. Keep your earlier work and shorten this change.');
    }
    const saved = await api('save', draft);
    el('message').textContent = '';
    el('saved').textContent = 'Saved at ' + new Date().toLocaleTimeString();
    apply(saved);
  } catch (error) {
    warn(error);
  } finally {
    busy = false;
    el('workspace')?.removeAttribute('aria-busy');
    if (key) {
      el('dns-review').disabled = false;
      el('teach-capacity').disabled = false;
    }
  }
}

function update(change, next = selected, done = () => {}, edit) {
  // A full redraw replaces the learning editors. Check before any write,
  // excluding only the editor whose contents this change will save.
  if (busy || !canLeaveLearning(edit)) return;
  return savePlan((draft, person) => {
    change(draft, person);
    if (draft.week && plan.people[selected]) {
      const old = plan.people[selected].name;
      if (draft.people.length < plan.people.length) {
        draft.week.tasks = draft.week.tasks.filter(t => t.name !== old);
        if (!draft.people.length) delete draft.week;
      } else if (draft.people[selected].name !== old) {
        for (const t of draft.week.tasks) if (t.name === old) t.name = draft.people[selected].name;
      }
    }
  }, saved => {
    plan = saved;
    if (next !== selected || plan.people.length !== el('people').childElementCount) {
      earlierPeriod = '';
      activeMac = null;
      el('pair-both').checked = false;
      el('add-device').reset();
      el('assign').open = false;
      el('add-pause').reset();
      el('add-goal').reset();
      el('learning').open = el('portfolio').open = false;
      resetTerm();
      resetCoverage();
    }
    selected = Math.max(0, Math.min(next, plan.people.length - 1));
    render();
    if (pairings.sites.length) queueMicrotask(refreshControls);
    done();
  });
}

function submit(id, handler) {
  el(id).onsubmit = event => {
    event.preventDefault();
    handler();
  };
}
// Keep planning preferences inside the authenticated workspace. No location lookups,
// browser storage, public links or changes to a learner's existing work.
const paperwork = (() => {
  let home = el('paperwork-home'), individual = el('paperwork-person'), save = el('paperwork-save');
  function clear() {
    home = individual = save = null;
  }
  let worksheets = [], earlier = [];
  function openWorksheet(name, title, preset) {
    const frame = document.createElement('iframe');
    frame.title = title;
    frame.referrerPolicy = 'no-referrer';
    frame.setAttribute('sandbox', 'allow-scripts allow-modals allow-downloads allow-popups allow-popups-to-escape-sandbox');
    // Only a format code stays in the frame fragment. No child, saved plan,
    // session link or access token enters the worksheet.
    frame.src = '/worksheets/' + name + (preset ? '#' + preset : '');
    el('worksheet-title').textContent = title;
    const option = select => select.selectedOptions[0].text;
    const chosen = individual.value ? option(individual) : home.value ? option(home) : 'General planning';
    const saved = el('paperwork-saved').textContent || 'General planning';
    el('worksheet-context').textContent = 'Saved choice · ' + saved +
      (save.disabled ? '' : '. Unsaved preview · ' + chosen) +
      '. Check the location and edition inside any file you open.';
    el('worksheet-page').replaceChildren(frame);
    el('worksheet').showModal();
  }
  function closeWorksheet(event) {
    event.preventDefault();
    if (!confirm('Close this worksheet? Any answers you have not saved or printed will be lost.')) return;
    el('worksheet-page').replaceChildren();
    el('worksheet').close();
    el('worksheet-context').textContent = el('worksheet-title').textContent = '';
  }
  el('worksheet-close').onclick = el('worksheet').oncancel = closeWorksheet;
  function showWorksheets(choice) {
    const actions = el('worksheet-actions');
    actions.replaceChildren();
    el('worksheet-options').hidden = !worksheets.length;
    if (!worksheets.length) return;
    let missing = false;
    function offer(name, title, preset = '') {
      if (!worksheets.includes(name)) {
        missing = true;
        return;
      }
      const launch = button(title, () => openWorksheet(name, title, preset));
      launch.setAttribute('aria-haspopup', 'dialog');
      actions.append(launch);
    }
    if (choice === 'au-vic') {
      offer('subject', 'Victorian subject plan');
      offer('review', 'Evidence and review');
    } else if (choice.startsWith('au-')) {
      offer('areas', 'State or territory worksheet', choice.slice(3));
    } else if (choice === 'sg-primary') {
      offer('week', 'Singapore primary example', 'sg');
    } else if (choice === 'ph-school') {
      offer('week', 'Philippine school portfolio', 'ph');
    }
    if (worksheets.includes('family-pack') && (choice.startsWith('au-') || choice === 'ph-school')) {
      offer('family-pack', 'Learning plan and portfolio', choice === 'ph-school' ? 'ph' : choice.slice(3));
    }
    if (worksheets.includes('week')) offer('week', 'Family week · all examples');
    el('worksheet-help').textContent = missing ?
      'A matching worksheet is unavailable here. Use the manual instructions above or ask the host to check the installation.' : '';
  }
  function earlierTools(choices) {
    const picker = el('earlier-tool');
    picker.add(new Option('Choose an earlier tool', ''));
    picker.onchange = () => { el('earlier-open').disabled = !picker.value; };
    function add(name, title, preset = '') {
      if (!worksheets.includes(name)) return;
      earlier.push({name, title, preset});
      picker.add(new Option(title, String(earlier.length - 1)));
    }
    add('family-pack', 'Learning plan and portfolio (.lamp-family)', 'vault');
    add('subject', 'Victorian subject plan');
    add('review', 'Evidence and review');
    for (const [code, label] of Object.entries(choices)) {
      if (code.startsWith('au-') && code !== 'au-vic') add('areas', label, code.slice(3));
    }
    add('week', 'Family week · all examples');
    el('earlier-worksheets').hidden = !earlier.length;
    el('earlier-open').onclick = () => {
      const tool = earlier[picker.selectedIndex - 1];
      if (tool) openWorksheet(tool.name, tool.title, tool.preset);
    };
  }
  function setup(choices, available) {
    worksheets = !window.LampNative && Array.isArray(available) ? available : [];
    // Older planners can still show a week and handle time requests.
    if (!choices || !Object.keys(choices).length) {
      el('paperwork').hidden = true;
      return;
    }
    earlierTools(choices);
    for (const [code, label] of Object.entries(choices)) {
      home.add(new Option(label, code));
      individual.add(new Option(label, code));
    }
  }
  // Only these fixed official links may leave the planner.
  // Keep the kit and classroom source notes in sync with tests/paperwork.py.
  const sources = {
    'au-act': ['ACT · Home education', 'https://www.act.gov.au/education-and-training/find-a-school-and-enrol/home-education-home-schooling'],
    'au-nsw': ['NSW · Home schooling requirements', 'https://www.nsw.gov.au/education-and-training/home-schooling/requirements-home-schooling'],
    'au-nt': ['NT · Home education', 'https://nt.gov.au/learning/primary-and-secondary-students/home-education'],
    'au-qld': ['Queensland · Reporting', 'https://education.qld.gov.au/schools-and-educators/other-education/Pages/reporting.aspx'],
    'au-sa': ['South Australia · Home education', 'https://www.sa.gov.au/topics/education-and-learning/schools/alternative-schooling/home-education'],
    'au-tas': ['Tasmania · Registration', 'https://oer.tas.gov.au/home-education-registration/register-for-home-education/'],
    'au-vic': ['Victoria · Learning plan and templates', 'https://www2.vrqa.vic.gov.au/develop-home-education-learning-plan'],
    'au-wa': ['Western Australia · Registration', 'https://www.education.wa.edu.au/register-for-home-education'],
    'sg-primary': ['Singapore · MOE exemptions', 'https://www.moe.gov.sg/primary/compulsory-education/exemptions'],
    'ph-school': ['Philippines · DepEd planning and assessment, 2022 (PDF)', 'https://www.deped.gov.ph/wp-content/uploads/2022/01/DO_s2022_001.pdf#page=11']
  };
  function showSources(choice) {
    const note = el('paperwork-source-note'), panel = el('paperwork-sources'), links = el('paperwork-links');
    panel.open = false;
    panel.ontoggle = null;
    links.replaceChildren();
    note.textContent = '';
    const entry = Object.hasOwn(sources, choice) && sources[choice];
    note.hidden = !entry;
    panel.hidden = !entry || !!window.LampNative;
    if (!entry) return;
    const australian = choice.startsWith('au-');
    const updates = {
      'au-vic': 'Offline kit · VRQA forms checked. The planning templates are optional. Check registration and review instructions separately.',
      'sg-primary': 'Exemption Order excerpt checked. MOE application steps unverified. Ask MOE which conditions and dates apply.',
      'ph-school': 'DepEd order excerpts checked. Ask your school for its forms, assessment arrangements and portfolio dates.'
    };
    const day = updates[choice] ? 30 : 28;
    note.textContent = day + ' December 2026 · ' + (updates[choice] || 'Offline kit source check. Confirm current forms with your authority.') +
      ' Local review pending.' + (australian ? ' Optional NAPLAN planning is separate in the kit.' : '') +
      (Date.now() >= Date.UTC(2027, 5, day) ? ' Recheck this dated example before use.' : '');
    if (panel.hidden) return;
    // No destination in the page until an adult asks for online sources.
    panel.ontoggle = () => {
      links.replaceChildren();
      if (!panel.open) return;
      function add(text, href) {
        const link = node('a', text);
        link.href = href;
        link.target = '_blank';
        link.rel = 'noopener noreferrer';
        links.append(link);
      }
      add(...entry);
      if (choice === 'au-vic') {
        add('VRQA · Registration', 'https://www2.vrqa.vic.gov.au/register-home-educate');
        add('VRQA · Reviews', 'https://www2.vrqa.vic.gov.au/understand-home-education-reviews');
      } else if (choice === 'sg-primary') {
        add('Singapore Statutes Online · Exemption Order, paragraph 3', 'https://sso.agc.gov.sg/SL/CEA2000-OR1');
      } else if (choice === 'ph-school') {
        add('DepEd · Three-term calendar, 2026 (PDF)', 'https://ozamiz.deped.gov.ph/wp-content/uploads/2026/04/DM-208-S.-2026.pdf#page=3');
      }
      if (australian) add('Optional · NAPLAN information', 'https://www.nap.edu.au/naplan');
    };
  }
  function preview() {
    const person = plan.people[selected];
    const target = individual.value ? individual : home;
    const unavailable = target.selectedOptions[0]?.hasAttribute('data-unavailable');
    const choice = unavailable ? 'general' : target.value;
    const label = choice ? target.selectedOptions[0].text : 'General planning';
    const changed = home.value !== (plan.paperwork || '') || individual.value !== (person?.paperwork || '');
    const text = (person?.name || 'Household') + ' · ' + label +
      (individual.value ? ' · Profile choice' : ' · Household choice');
    save.disabled = !changed;
    el('paperwork-reset').disabled = !changed;
    el('paperwork-preview').textContent = (changed ? 'Preview only · ' : 'Current · ') + text;
    el('paperwork-status').textContent = '';
    el('paperwork-suggest').hidden = (!!choice && choice !== 'general') || !!window.LampNative;
    let guide = 'Use Family week here or on the classroom planning page. You can leave the region blank.';
    if (choice.startsWith('au-')) {
      guide = 'In the Australian offline kit, open docs/australia.html and select ' +
        label.split(' · ')[1] + '. ' + (choice === 'au-vic' ?
        'Use the Victorian plan for a new draft and the evidence organiser for review.' :
        'Keep the application worksheet separate from your review notes.') +
        ' The worksheets work offline. Official links need internet.';
    } else if (choice === 'sg-primary' || choice === 'ph-school') {
      guide = 'On the classroom planning page, choose ' + (choice === 'sg-primary' ?
        'Singapore for the primary planning example.' :
        'Philippines for a school portfolio example. Check the format with your school.') +
        ' A separate classroom page needs the classroom running. Check current instructions separately.';
    }
    showWorksheets(choice);
    showSources(choice);
    el('paperwork-guide').textContent = guide;
    return choice ? text : '';
  }
  function render() {
    if (el('paperwork').hidden) return;
    const person = plan.people[selected];
    el('earlier-worksheets').open = false;
    el('earlier-tool').selectedIndex = 0;
    el('earlier-open').disabled = true;
    // A missing option in a partial catalogue must not turn into a request to
    // delete the saved preference when the other selector is changed.
    function restoreChoice(picker, code = '') {
      picker.querySelector('option[data-unavailable]')?.remove();
      picker.value = code;
      if (code && picker.value !== code) {
        const previous = new Option('Saved choice unavailable · keep it', code);
        previous.dataset.unavailable = '';
        picker.add(previous);
        picker.value = code;
      }
    }
    restoreChoice(home, plan.paperwork);
    restoreChoice(individual, person?.paperwork);
    el('paperwork-override').hidden = !person;
    el('paperwork-profile').textContent = person ? 'For ' + person.name + ' only' : '';
    const current = preview();
    el('paperwork-saved').textContent = current;
    for (const note of document.querySelectorAll('.paperwork-current')) {
      note.textContent = current ? 'Current planning preference · ' + current + '. Excluded from copies.' : '';
      note.hidden = !current;
    }
  }
  function setChoice(record, value) {
    if (value) record.paperwork = value;
    else delete record.paperwork;
  }
  home.onchange = individual.onchange = preview;
  el('paperwork-skip').onclick = () => {
    if (busy) return;
    render();
    el('paperwork').open = false;
    el('paperwork').querySelector('summary').focus();
  };
  el('paperwork-reset').onclick = () => { render(); home.focus(); };
  submit('paperwork-form', async () => {
    if (busy || save.disabled) return;
    home.disabled = individual.disabled = save.disabled = el('paperwork-reset').disabled = true;
    try {
      await savePlan((draft, person) => {
        setChoice(draft, home.value);
        if (person) setChoice(person, individual.value);
      }, saved => {
        // Preserve in-progress editors and their existing object references.
        setChoice(plan, saved.paperwork);
        if (plan.people[selected]) setChoice(plan.people[selected], saved.people[selected].paperwork);
        render();
        el('paperwork-status').textContent = 'Preferences saved. Existing work is unchanged.';
      });
    } finally {
      if (key) {
        home.disabled = individual.disabled = false;
        if (home.value !== (plan.paperwork || '') || individual.value !== (plan.people[selected]?.paperwork || ''))
          preview();
      }
    }
  });
  return {setup, render, clear};
})();

submit('add-person', () => update(d => {
  d.people.push({name: el('person').value, devices: [], pauses: [], lists: []});
}, plan.people.length, () => {
  el('add-person').reset();
  el(plan.people.length === 1 ? 'jump-to' : 'heading').focus();
}, {switching: 'add a profile'}));
el('rename').onclick = () => {
  const name = prompt('Profile name', plan.people[selected].name);
  if (name !== null) update((_, p) => { p.name = name; });
};
el('remove').onclick = () => {
  if (confirm('Remove this profile, its learning plan, personal weekly tasks, schedules and device assignments? Removing the last profile clears the working week. Shared lists will stay.')) {
    update(d => d.people.splice(selected, 1), selected, undefined, {switching: 'remove this profile'});
  }
};
function deviceStatus(text, failed = false) {
  for (const id of ['refresh-status', 'empty-status']) {
    el(id).textContent = text;
    el(id).toggleAttribute('data-failed', failed);
  }
}

function readingDevices(working) {
  for (const id of ['refresh', 'refresh-empty']) {
    el(id).disabled = working;
    el(id).textContent = working ? 'Refreshing…' : 'Refresh devices';
  }
  el('forget').disabled = working;
}

async function refreshDevices() {
  readingDevices(true);
  deviceStatus('Reading leases from OpenWrt…');
  try {
    const latest = await api('refresh');
    if (!key) return;
    const old = leases?.devices || {};
    const assigned = new Set(plan.people.flatMap(p => p.devices.map(d => d.mac)));
    newDevices = new Set(Object.keys(latest.devices).filter(mac => !old[mac] && !assigned.has(mac)));
    const previous = el('lease').value;
    const disappeared = previous && !latest.devices[previous];
    if (disappeared) el('add-device').reset();
    leases = latest;
    renderDevices(plan.people[selected]);
    if (plan.people.length) el('assign').open = true;
    const change = newDevices.size ? countLabel(newDevices.size, 'new suggestion') + ' at the top of the list.'
      : 'No new suggestions. Check the full list for a returning device.';
    deviceStatus('Updated at ' + new Date(leases.taken * 1000).toLocaleTimeString() + '. ' + change +
      (disappeared ? ' The previous selection is no longer listed.' : ''));
  } catch (error) {
    if (key) deviceStatus(error.message + (leases ? ' Showing the previous list.' : ''), true);
  } finally {
    if (key) readingDevices(false);
  }
}
el('refresh').onclick = el('refresh-empty').onclick = refreshDevices;
el('forget').onclick = async () => {
  if (!confirm('Delete the suggestion file from this server? Devices already assigned will stay.')) return;
  readingDevices(true);
  try {
    await api('forget');
    if (!key) return;
    leases = null;
    newDevices.clear();
    deviceStatus('');
    el('add-device').reset();
    render({controlsOnly: true});
  } catch (error) {
    warn(error);
  } finally {
    if (key) readingDevices(false);
  }
};
el('lease').onchange = () => {
  const mac = el('lease').value;
  el('mac').value = mac;
  el('device').value = leases?.devices[mac]?.name || '';
};
el('mac').oninput = () => { el('lease').value = ''; };
submit('add-device', () => update((_, p) => {
  p.devices.push({name: el('device').value, mac: el('mac').value});
}, selected, () => {
  el('add-device').reset();
  el('assign').open = false;
  el('assign').querySelector('summary').focus();
  deviceStatus('');
}));
submit('add-pause', () => update((_, p) => p.pauses.push({
  days: el('days').value, start: el('start').value, end: el('end').value
})));

function edit(index) {
  editing = index;
  const item = plan.lists[index];
  el('edit-title').textContent = item ? 'Edit shared list' : 'Create a list';
  el('delete').hidden = !item;
  el('problem').textContent = '';
  el('edit-list').reset();
  el('title').value = item?.name || '';
  el('kind').value = item?.kind || 'block';
  el('domains').value = item?.sites.join('\n') || '';
  el('editor').showModal();
  el('title').focus();
}
el('new-list').onclick = () => edit(-1);
el('cancel').onclick = () => el('editor').close();
el('file').onchange = async () => {
  const file = el('file').files[0];
  if (!file) return;
  try {
    if (file.size > 512000) throw Error('Choose a domain file of up to 500 KB.');
    const text = await file.text();
    if (el('file').files[0] === file) el('domains').value += '\n' + text;
  } catch (error) {
    warn(error);
  }
};
function replaceList(item) {
  update(d => {
    if (editing < 0) {
      d.lists.push(item);
      return;
    }
    const old = d.lists[editing].name;
    if (item?.kind === 'block' && d.lists[editing].all) item.all = true;
    d.lists.splice(editing, 1, ...(item ? [item] : []));
    for (const p of d.people) {
      p.lists = item ? p.lists.map(n => n === old ? item.name : n) : p.lists.filter(n => n !== old);
    }
  }, selected, () => {
    el('editor').close();
    const buttons = el('library').querySelectorAll('button');
    const next = editing < 0 ? buttons.length - 1 : Math.min(editing, buttons.length - 1);
    (buttons[next] || el('new-list')).focus();
  });
}
submit('edit-list', () => replaceList({
  name: el('title').value.trim(), kind: el('kind').value,
  sites: el('domains').value.split(/\r?\n/).map(s => s.trim()).filter(s => s && !s.startsWith('#'))
}));
el('delete').onclick = () => {
  if (confirm('Remove this list from every profile and delete it?')) replaceList(null);
};

function addRow(container, text, note, action) {
  const row = node('div', '');
  row.className = 'row';
  const label = node('span', text);
  label.append(node('small', note));
  const remove = button('Remove', action);
  remove.setAttribute('aria-label', 'Remove ' + text);
  remove.className = 'quiet';
  row.append(label, remove);
  el(container).append(row);
  return row;
}

function renderDevices(person) {
  const available = Object.entries(leases?.devices || {}).filter(([, d]) =>
    !d.expires || d.expires * 1000 > Date.now());
  available.sort(([a], [b]) => Number(newDevices.has(b)) - Number(newDevices.has(a)));
  const info = leases ? countLabel(available.length, 'recent lease') + ' from ' +
    new Date(leases.taken * 1000).toLocaleString() + '. These are suggestions, not a live connection check.'
    : 'No recent lease snapshot. Enter a device address manually.';
  el('forget').hidden = !leases;
  el('source').textContent = el('count').textContent = info;
  if (!person) return;
  el('heading').textContent = person.name;
  el('devices').replaceChildren();
  const assigned = plan.people.flatMap(p => p.devices.map(d => d.mac));
  const oldSuggestion = el('lease').value;
  el('lease').replaceChildren(new Option('Enter manually or choose a device', ''));
  for (const [mac, d] of available) {
    if (assigned.includes(mac)) continue;
    const text = [d.name, d.ip, mac].filter(Boolean).join(' · ');
    el('lease').add(new Option((newDevices.has(mac) ? 'New · ' : '') + text, mac));
  }
  if (oldSuggestion) el('lease').value = oldSuggestion;
  person.devices.forEach((d, i) => {
    const known = available.find(([mac]) => mac === d.mac);
    const row = addRow('devices', d.name, d.mac + ' · ' + (known ? known[1].ip : 'No current lease in snapshot'),
      () => update((_, p) => p.devices.splice(i, 1)));
    const test = button('Test pause', () => prepareTest(d));
    test.setAttribute('aria-label', 'Test pause for ' + d.name);
    test.disabled = Boolean(paired('weekly', d.mac)?.enabled);
    if (enrolled(d)) {
      const manage = button('Manage', () => {
        if (weekBusy || siteBusy || busy) return;
        activeMac = d.mac;
        render({controlsOnly: true});
        el(weekly ? 'live-title' : 'active-sites').focus();
        el(weekly ? 'live-week' : 'live-sites').scrollIntoView({block: 'center'});
      });
      manage.setAttribute('aria-label', 'Manage ' + d.name);
      row.insertBefore(manage, row.lastChild);
    }
    row.insertBefore(test, row.lastChild);
  });
  if (!person.devices.length) el('devices').textContent = 'No devices assigned. You can still preview this profile.';
}

el('add-goal').onreset = () => freshField(el('task'));
submit('add-goal', () => !earlierPeriod && update((_, p) => {
  (p.goals ||= []).push({task: el('task').value, target: el('target').value, stage: 'Planned'});
}, selected, () => {
  el('add-goal').reset();
  el('task').focus();
}));

function checkCoverage() {
  const path = el('path-type').value, ip = el('ip-type').value;
  const router = el('resolver-type').value === 'router';
  const result = el('coverage-result');
  if (path !== 'home' || !ip || ip === 'v6') {
    result.textContent = 'Coverage unconfirmed. Both controls need the managed home network and IPv4.';
    return;
  }
  result.textContent = 'Pauses can affect new IPv4 internet connections. ' +
    (ip === 'dual' ? 'IPv6 can continue. ' : '') +
    (router ? 'Website filtering can cover ordinary IPv4 router DNS queries. Cached answers can still work.' :
      'Website filtering is unconfirmed. Other DNS services can bypass it.') +
    ' Verify this device’s address and review each control before applying.';
}
el('coverage').onchange = checkCoverage;
function resetCoverage() {
  el('coverage').open = false;
  for (const select of el('coverage').querySelectorAll('select')) select.value = '';
  checkCoverage();
}
resetCoverage();

for (const name of learningWeek.goalsByTerm.keys()) {
  el('review-term').add(new Option(name, name));
}

const milestoneLimit = 46;
// The dashboard always saves the whole profile. Only the learning panel can
// switch to an earlier period. Weekly planning continues to use current goals.
let earlierPeriod = '';
function learningPeriod(person = plan.people[selected]) {
  if (!earlierPeriod) return person;
  return person.history.find(entry => entry.period === earlierPeriod);
}

function repeats() {
  return Array.from(el('period-options').querySelectorAll('input:checked'), field => Number(field.value));
}

function previewPeriod() {
  const first = el('period-first'), next = el('period-next');
  const count = repeats().length;
  const ready = first.value && next.value && first.validity.valid && next.validity.valid && next.value > first.value;
  el('period-commit').disabled = !ready;
  el('period-preview').textContent = ready ?
    plan.people[selected].name + ' · ' + countLabel(count, 'milestone') + ' to review on ' + next.value +
    '. No marks, notes or attempts will carry over. ' + (milestoneLimit - count) + ' spaces will remain.' :
    'Choose both start dates. The new year must begin after the current one.';
}

function showPeriod(person) {
  const picker = el('period-view');
  picker.replaceChildren();
  el('period-choice').hidden = !person?.history;
  if (person?.history) {
    picker.add(new Option('Current · ' + person.period, ''));
    for (const item of [...person.history].reverse()) picker.add(new Option('Earlier · ' + item.period, item.period));
    picker.value = earlierPeriod;
  }
  el('period-current').textContent = earlierPeriod ?
    'Earlier year starting ' + earlierPeriod + '. Corrections and reports here apply only to this year.' :
    person?.period ? 'Current year starting ' + person.period + '.' : '';
  for (const id of ['term-plan', 'add-goal', 'goal-spaces']) el(id).hidden = !!earlierPeriod;
  el('period-start').open = false;
  el('period-start').hidden = !!earlierPeriod || !person?.goals?.length;
  el('period-form').reset();
  el('period-first').value = person?.period || '';
  el('period-first').disabled = !!person?.period;
  const list = el('period-options');
  list.replaceChildren();
  if (el('period-start').hidden) return;
  person.goals.forEach((goal, index) => {
    if (goal.stage === 'Complete') return;
    const label = node('label', '');
    label.className = 'check';
    const input = document.createElement('input');
    input.type = 'checkbox';
    input.value = index;
    label.append(input, node('span', goal.target + ' · ' + goal.task));
    list.append(label);
  });
  el('period-pending').hidden = !list.childElementCount;
  previewPeriod();
}

el('period-form').oninput = el('period-form').onchange = previewPeriod;
el('period-cancel').onclick = () => {
  showPeriod(plan.people[selected]);
  el('period-start').querySelector('summary').focus();
};
function editedMilestones(exclude = -1) {
  return (learningPeriod()?.goals || []).some((goal, i) => i !== exclude && ['task', 'target', 'stage'].some(field =>
    el('goal-' + field + '-' + i).value !== goal[field]));
}
function hasHandoverDraft() {
  return [...el('handover').querySelectorAll('input')].some(field => field.value);
}

function canLeaveLearning({switching, savingWork, savingMilestone} = {}) {
  const schedule = learningWeek.scheduleDraft();
  const draft = schedule || (!savingWork && el('work-entry').dataset.dirty) || hasHandoverDraft() ||
    (switching && (el('task').value || el('target').value || el('first-review').value)) ||
    editedMilestones(savingMilestone);
  const message = schedule ? 'Discard the unsaved ' + schedule + ' and any other unsaved learning entries' :
    'Discard other unsaved learning entries and handover details';
  return !draft || confirm(message + ' to ' + (switching || 'save this change') + '?');
}
el('period-view').onchange = event => {
  if (busy || !canLeaveLearning({switching: 'change teaching years'})) {
    event.target.value = earlierPeriod;
    return;
  }
  earlierPeriod = event.target.value;
  resetTerm();
  el('add-goal').reset();
  el('portfolio').open = false;
  showGoals(plan.people[selected]);
  event.target.focus();
};
submit('period-form', () => {
  previewPeriod();
  if (earlierPeriod || el('period-commit').disabled) return;
  const first = el('period-first').value, next = el('period-next').value;
  const chosen = repeats();
  update((_, person) => {
    const goals = person.goals;
    (person.history ||= []).push({period: first, goals});
    person.period = next;
    person.goals = chosen.map(i => ({task: goals[i].task, stage: 'Planned', target: next}));
  }, selected, () => {
    resetTerm();
    el('add-goal').reset();
    el('portfolio').open = false;
    previewTerm();
    el('period-current').focus();
  }, {switching: 'change teaching years'});
});

const breaks = [];
for (let week = 2; week <= 10; week++) {
  const label = node('label', 'Weeks off before week ' + week);
  const field = node('input');
  field.type = 'number';
  field.min = '0';
  field.defaultValue = '0';
  field.oninput = previewTerm;
  label.append(field);
  el('term-breaks').append(label);
  breaks.push(field);
}

function resetTerm() {
  el('term-holidays').open = false;
  el('add-term').reset();
  el('term-plan').open = false;
}

function previewTerm() {
  if (earlierPeriod) return;
  const person = plan.people[selected];
  const saved = person?.goals || [];
  const spaces = milestoneLimit - saved.length;
  el('goal-spaces').textContent = spaces + ' of ' + milestoneLimit + ' milestone spaces available.';
  el('add-goal').querySelector('button').disabled = spaces <= 0;
  const title = el('review-term').value;
  const termGoals = learningWeek.goalsByTerm.get(title);
  const prefix = title + ' · Week ';
  const date = el('first-review');
  const preview = el('term-preview');
  const status = el('term-status');
  const add = el('add-term').querySelector('button');
  preview.replaceChildren();
  add.disabled = true;
  if (saved.some(g => g.task.startsWith(prefix))) {
    status.textContent = 'This profile already has ' + title + ' milestones. Review the existing dates below.';
  } else if (termGoals.length > spaces) {
    status.textContent = 'This project needs ten spaces. ' + spaces + ' available.' +
      (spaces > 0 ? ' You can still add individual weeks below.' : ' Keep a private copy before removing any work.');
  } else if (!date.value || !date.validity.valid || !person) {
    status.textContent = 'Select a valid first review date to preview all ten weeks.';
  } else {
    if (breaks.some(field => !field.validity.valid)) {
      status.textContent = 'Use whole weeks of zero or more in Allow for breaks.';
      return;
    }
    const day = date.valueAsDate;
    const goals = [];
    let skipped = 0;
    for (const [index, goal] of termGoals.entries()) {
      if (index) {
        const extra = Number(breaks[index - 1].value);
        skipped += extra;
        day.setUTCDate(day.getUTCDate() + 7 * (1 + extra));
      }
      if (!(day.getUTCFullYear() <= 9999)) {
        status.textContent = 'Choose an earlier start or a shorter break. The last date must be in year 9999 or earlier.';
        return;
      }
      const target = day.toISOString().slice(0, 10);
      goals.push({task: prefix + (index + 1) + ' · ' + goal, target, stage: 'Planned'});
    }
    goals.forEach((g, i) => preview.append(node('li', g.target + ' · ' + termGoals[i])));
    status.textContent = person.name + ' · ' + goals[0].target + ' to ' + goals.at(-1).target +
      ' · ' + countLabel(skipped, 'week') + ' off. Existing milestones will stay. ' +
      (spaces - goals.length) + ' spaces will remain.';
    add.disabled = false;
    return goals;
  }
}
el('review-term').onchange = previewTerm;
el('first-review').oninput = previewTerm;
submit('add-term', () => {
  const goals = previewTerm();
  if (!goals) return;
  update((_, person) => { (person.goals ||= []).push(...goals); }, selected, () => {
    resetTerm();
    el('term-plan').querySelector('summary').focus();
  });
});

function updateScore() {
  const missing = ['Assigned', 'Unreturned'].includes(el('work-status').value);
  const field = el('work-score');
  field.disabled = missing || el('work-kind').value === 'Reviewer comment';
  if (field.disabled) field.value = '';
}
el('work-status').onchange = el('work-kind').onchange = updateScore;

// The selected file stays in this browser. Persist a private version identifier
// only. A slow read must never attach to another attempt after a form reset.
const officeFiles = (() => {
  const desktop = !window.LampNative && !!window.crypto?.subtle;
  let generation = 0, saved = null, chosen = null, previousKind = null, pending = false, invalid = false;
  const formats = new Map([['docx', 'word/document.xml'], ['xlsx', 'xl/workbook.xml'],
                           ['pptx', 'ppt/presentation.xml']]);
  const message = text => { el('office-state').textContent = text; };
  function reset(record) {
    ++generation;
    pending = invalid = false;
    chosen = null;
    previousKind = null;
    saved = record?.office || null;
    el('office-tools').open = record?.kind === 'Office file';
    el('office-desktop').hidden = !desktop;
    el('office-manual').hidden = desktop;
    el('office-file').value = '';
    el('office-clear').hidden = true;
    el('work-kind').disabled = !!saved;
    el('office-label').textContent = saved ? 'Check a copy against the saved version (up to 16 MiB)' :
      'Choose a file to record (up to 16 MiB)';
    message(saved ? saved.format.toUpperCase() + ' version recorded. Use a new attempt to keep a different version.' : '');
  }
  async function identify(file) {
    const format = file.name.split('.').pop().toLowerCase();
    if (!file.name.includes('.') || !formats.has(format) || file.size < 22 || file.size > 16 * 1024 ** 2)
      throw Error('Choose a DOCX, XLSX or PPTX file up to 16 MiB.');
    const bytes = await file.arrayBuffer();
    // Recognise common packaging mistakes. Never unpack, render or execute a file.
    const raw = new TextDecoder('latin1').decode(bytes);
    if (!raw.startsWith('PK\x03\x04') || !raw.includes('PK\x05\x06') ||
        !raw.includes('[Content_Types].xml') || !raw.includes(formats.get(format)) ||
        raw.includes('vbaProject.bin'))
      throw Error('Check the format. Use a regular, unencrypted Office copy without macros.');
    const hash = await crypto.subtle.digest('SHA-256', bytes);
    return {format, sha256:Array.from(new Uint8Array(hash), b => b.toString(16).padStart(2, '0')).join('')};
  }
  el('office-file').oninput = event => event.stopPropagation();
  el('office-file').onchange = async event => {
    const field = event.currentTarget;
    const file = field.files[0];
    field.value = '';
    if (!file || !desktop || busy) return;
    const mine = ++generation;
    pending = true;
    el('office-clear').hidden = !!saved;
    message('Checking this copy on your device…');
    try {
      const check = await identify(file);
      if (mine !== generation) return;
      if (saved) {
        message(saved.sha256 === check.sha256 && saved.format === check.format ?
          'This copy matches the saved version.' :
          'Different version. The saved record is unchanged. Use a new attempt if needed.');
        return;
      }
      const kind = el('work-kind');
      if (kind.value === 'Reviewer comment')
        throw Error('Keep a reviewer comment separate. Start a new work record to add a file.');
      previousKind ??= kind.value;
      chosen = check;
      invalid = false;
      kind.value = 'Office file';
      kind.disabled = true;
      kind.dispatchEvent(new Event('input', {bubbles:true}));
      updateScore();
      message(check.format.toUpperCase() + ' selected. Save the record to keep its fingerprint. Keep the file separately.');
    } catch (error) {
      if (mine !== generation) return;
      const reason = error instanceof DOMException ? 'Could not read this copy. Try again.' : error.message;
      invalid = !saved;
      chosen = null;
      message(reason + (saved ? ' The saved version is unchanged.' : ' Choose another file or clear the choice.'));
      el('office-clear').hidden = !!saved;
    } finally {
      if (mine === generation) pending = false;
    }
  };
  el('office-clear').onclick = () => {
    if (busy || saved) return;
    ++generation;
    pending = invalid = false;
    chosen = null;
    const kind = el('work-kind');
    kind.disabled = false;
    if (previousKind !== null) kind.value = previousKind;
    previousKind = null;
    updateScore();
    el('office-clear').hidden = true;
    message('File choice cleared. Evidence type: ' + kind.value + '.');
    el('office-file').focus();
  };
  el('work-kind').addEventListener('change', () => {
    if (el('work-kind').value === 'Office file') el('office-tools').open = true;
  });
  return {reset, version:() => saved || chosen, checking:() => pending, invalid:() => invalid};
})();

// A declaration belongs to one entry. Keep it separate from shareable feedback.
const referenceRows = Array.from({length: 3}, (_, i) => {
  const row = node('fieldset');
  row.append(node('legend', 'Reference ' + (i + 1)));
  function input(title, limit) {
    const label = node('label', title);
    const field = node('input');
    field.maxLength = limit;
    field.spellcheck = false;
    field.autocapitalize = 'off';
    label.append(field);
    row.append(label);
    return field;
  }
  const label = input('Label', 80);
  const url = input('HTTPS address', 512);
  url.inputMode = 'url';
  el('declaration-links').append(row);
  return {label, url};
});

function fillDeclaration(value) {
  el('declaration-use').value = value?.use || '';
  freshField(el('declaration-contribution'), value?.contribution);
  freshField(el('declaration-description'), value?.description);
  referenceRows.forEach((row, i) => {
    row.label = freshField(row.label, value?.links[i]?.label);
    row.url = freshField(row.url, value?.links[i]?.url);
  });
}
el('declaration-clear').onclick = () => {
  if (readDeclaration()) el('work-entry').dataset.dirty = 'yes';
  fillDeclaration();
  el('declaration-use').focus();
};

function readDeclaration() {
  const use = el('declaration-use').value;
  const contribution = el('declaration-contribution').value.trim();
  const description = el('declaration-description').value.trim();
  const links = referenceRows.map(row => ({label: row.label.value.trim(), url: row.url.value.trim()}))
    .filter(link => link.label || link.url);
  if (use || contribution || description || links.length) return {use, contribution, description, links};
}

function privateDeclaration(value) {
  const detail = node('details');
  detail.className = 'private-declaration';
  detail.append(node('summary', 'Private declaration'));
  if (value.use) detail.append(node('p', value.use));
  if (value.contribution) detail.append(node('p', 'Learner contribution · ' + value.contribution));
  if (value.description) detail.append(node('p', 'Source or help · ' + value.description));
  for (const link of value.links) detail.append(node('p', link.label + ' · ' + link.url));
  return detail;
}

function workDay(daysAgo = 0) {
  const date = new Date();
  date.setDate(date.getDate() - daysAgo);
  return new Date(date - date.getTimezoneOffset() * 60000).toISOString().slice(0, 10);
}

function dateOffset(iso, days) {
  const date = new Date(iso + 'T00:00:00Z');
  date.setUTCDate(date.getUTCDate() + days);
  return date.getUTCFullYear() > 9999 ? '' : date.toISOString().slice(0, 10);
}

// Compare just one adult-observed result. The existing work form remains the only
// way to save it. Never import a roster or infer a result from missing data.
function workRows(goals) {
  return goals.flatMap((goal, i) => (goal.records || []).map((record, j) => ({goal, i, record, j})));
}
function workKey(text) {
  return text.normalize('NFKC').toLowerCase().replace(/\s+/g, ' ').trim();
}
function resetComparison() {
  el('coach-preview').hidden = el('coach-prepare').disabled = true;
  el('coach-distinct').checked = false;
  for (const name of ['message', 'observation', 'match', 'existing', 'detail', 'note-hint'])
    el('coach-' + name).replaceChildren();
  for (const name of ['inspect', 'note', 'prepare']) el('coach-' + name).onclick = null;
  el('coach-existing').onchange = null;
}
function coachScore() {
  const score = el('coach-score');
  score.disabled = el('coach-result').value !== 'Submitted';
  if (score.disabled) score.value = '';
}
function coachOptions() {
  const states = el('coach-source').value === 'Quiz' ? ['Submitted'] : ['Started', 'Completed'];
  el('coach-result').replaceChildren(new Option('Choose an observation', ''),
    ...[...states, 'No attempt seen', 'Unknown or stale'].map(state => new Option(state, state)));
  coachScore();
}
// Accept only Kolibri 0.19.5 class summaries. A report address never
// enters a record, the comparison form, a planner request or a downloaded copy.
function coachLink() {
  const address = el('coach-address').value;
  const link = el('coach-report-link'), status = el('coach-address-note');
  link.hidden = true;
  link.removeAttribute('href');
  link.textContent = '';
  status.textContent = '';
  if (!address || window.LampNative) return;
  const match = /^https:\/\/(localhost|[0-9.]+):8080\/en\/coach\/#\/([a-f0-9]{32})\/(quizzes|lessons)\/([a-f0-9]{32})(?:\/(tabReport|tabReports|tabLearners))?\/?$/.exec(address);
  function local(host) {
    if (host === 'localhost' || host === '127.0.0.1') return true;
    const octets = host.split('.');
    if (octets.length !== 4 || octets.some(s => !/^(0|[1-9][0-9]{0,2})$/.test(s) || +s > 255)) return false;
    const [a,b] = octets.map(Number);
    return a === 10 || (a === 172 && b >= 16 && b <= 31) || (a === 192 && b === 168);
  }
  if (!match || !local(match[1])) {
    status.textContent = 'Use your local HTTPS class report on port 8080. For other addresses, open Coach from your bookmark.';
    return;
  }
  const [, host, group, kind, activity] = match;
  const quiz = kind === 'quizzes';
  // Rebuild the summary route without learner identifiers or display options.
  link.href = 'https://' + host + ':8080/en/coach/#/' + group + '/' + kind + '/' + activity;
  link.textContent = 'Open ' + (quiz ? 'quiz' : 'lesson') + ' report on ' + host + ' in a new tab';
  link.hidden = false;
  status.textContent = 'Confirm the class and learner in Coach. The planner does not read results or save this address.';
}
function setupCoachLinks(desktop) {
  // The installed planner cannot choose a classroom or establish Firefox trust.
  // Return through the launcher (family) or the already trusted tab (example).
  if (desktop) {
    el('coach-local').textContent = desktop === 'example'
      ? 'Switch to the fictional classroom tab. Choose Open classroom and sign in as parent. The quiz uses Sample Learner, a separate example from these planner profiles.'
      : 'Save your work, sign out and close the planner window. Choose Reopen classroom in Flask and Lamp. Check the report privately, then close that window and choose Parent planner.';
    el('coach-link-panel').remove();
  } else {
    el('coach-link-panel').hidden = !!window.LampNative;
    el('coach-link-panel').oninput = coachLink;
  }
  el('coach-local').hidden = !!window.LampNative;
}

function clearComparison() {
  if (el('coach-link-panel')) {
    el('coach-link-panel').open = false;
    freshField(el('coach-address'));
    coachLink();
  }
  resetComparison();
  el('coach-form').reset();
  for (const name of ['task', 'edition', 'attempt', 'score']) freshField(el('coach-' + name));
  coachOptions();
}
el('coach-form').oninput = el('coach-form').onchange = resetComparison;
el('coach-source').onchange = () => { resetComparison(); coachOptions(); };
el('coach-result').onchange = () => { resetComparison(); coachScore(); };
el('coach-clear').onclick = () => { clearComparison(); el('coach-task').focus(); };
el('coach-distinct').onchange = () => {
  el('coach-prepare').disabled = !el('coach-distinct').checked;
};

submit('coach-form', () => {
  resetComparison();
  const person = plan.people[selected], goals = learningPeriod(person).goals;
  const goal = el('coach-goal').selectedIndex;
  const task = el('coach-task').value.trim();
  if (!task) {
    el('coach-message').textContent = 'Enter the task you checked.';
    el('coach-task').focus();
    return;
  }
  const edition = el('coach-edition').value.trim(), attempt = el('coach-attempt').value.trim();
  const ref = [task, edition, attempt].filter(Boolean).join(' · ');
  const source = el('coach-source').value, result = el('coach-result').value;
  const date = el('coach-date').value, field = el('coach-score');
  const score = field.value ? String(field.valueAsNumber) : '';
  const observed = ['Submitted', 'Started', 'Completed'].includes(result);
  const mark = source === 'Quiz' && observed ? (score ? score + '%' : 'No mark recorded') : '';
  const marker = '[Kolibri ' + source + ' · ' + task + ' · edition ' +
    (edition || 'unknown') + ' · attempt ' + (attempt || 'unknown') + ']';
  const sourceNote = [marker, date, result, mark].filter(Boolean).join(' · ');
  el('coach-observation').textContent = [person.name, goals[goal].task, task,
    'Edition ' + (edition || 'unknown'), 'Attempt ' + (attempt || 'unknown'),
    date || 'Work date unknown', 'Kolibri ' + source, result, mark].filter(Boolean).join(' · ');

  // Rank hints, including different labels for the same day. Keep all records
  // available for inspection even when the task or edition has been renamed.
  const rows = workRows(goals);
  for (const row of rows) {
    const record = row.record, key = workKey(record.ref);
    row.linked = workKey(record.note).includes(workKey(marker));
    row.same = key === workKey(ref);
    row.rank = row.linked ? 0 : row.same ? 1 : key.includes(workKey(task)) ? 2 :
      record.date === date ? 3 : row.i === goal ? 4 : 5;
  }
  rows.sort((a,b) => a.rank - b.rank || b.record.date.localeCompare(a.record.date));
  const blocked = rows.some(row => row.same || row.linked);
  const canRecord = observed && !!date;
  el('coach-preview').hidden = false;
  el('coach-message').textContent = !observed ?
    'No confirmed attempt. You can inspect saved work. No attempt or mark will be added.' :
    !date ? 'Confirm the work date before recording this result. Do not guess a date.' :
    'Check the learner and observation. Nothing has been saved.';
  el('coach-match').textContent = blocked ?
    'This reference matches saved work. Check the original. For another attempt, change the reference and compare again.' :
    rows.some(row => row.rank <= 3) ?
    'Possible match by task or date. A similar title alone does not identify the same attempt.' :
    rows.length ? 'No close match. Check other titles and dates before adding an attempt.' :
    'No saved records for this learner.';
  el('coach-new').hidden = !canRecord || blocked;
  el('coach-candidates').hidden = !rows.length;
  const existing = el('coach-existing');
  const reasons = ['Source recorded', 'Same reference', 'Similar title', 'Same date', 'Same milestone', 'Other work'];
  for (const row of rows) existing.add(new Option(
    [reasons[row.rank], row.record.ref, row.goal.task].join(' · ')));
  function selectRecord() {
    el('coach-distinct').checked = false;
    el('coach-prepare').disabled = true;
    const row = rows[existing.selectedIndex], record = row.record;
    el('coach-detail').textContent = [row.goal.task, record.ref, record.date, record.kind, record.status,
      record.score === null ? '' : record.score + '%'].filter(Boolean).join(' · ');
    const note = [record.note, sourceNote].filter(Boolean).join(' / ');
    const reason = !canRecord ? '' : rows.some(item => item.linked) ?
      'Source already recorded. Open the existing record to check or correct it.' :
      blocked && !row.same ? 'Check the entry with the matching reference first.' :
      note.length > el('work-note').maxLength ? 'The combined private note is too long. Review the existing entry first.' : '';
    el('coach-note').hidden = !canRecord || !!reason;
    el('coach-note-hint').textContent = reason || (canRecord ? 'Add to planner-only note · ' + sourceNote : '');
    const inspect = append => {
      if (busy || !canReplaceEntry()) return;
      workForm(row.i, row.j, record);
      if (append) {
        el('work-note').value = note;
        el('work-entry').dataset.dirty = 'yes';
      }
      el('coach-check').open = false;
      el(append ? 'work-note' : 'work-ref').focus();
    };
    el('coach-inspect').onclick = () => inspect(false);
    el('coach-note').onclick = () => { if (canRecord && !reason) inspect(true); };
  }
  if (rows.length) {
    existing.onchange = selectRecord;
    selectRecord();
  }
  el('coach-prepare').onclick = () => {
    if (busy || !canRecord || blocked || !el('coach-distinct').checked || !canReplaceEntry()) return;
    workForm(goal);
    el('work-ref').value = ref;
    el('work-date').value = date;
    el('work-kind').value = 'Kolibri';
    el('work-score').value = score;
    el('work-note').value = [marker, date, result].join(' · ');
    el('work-entry').dataset.dirty = 'yes';
    el('coach-check').open = false;
    el('work-ref').focus();
  };
  el('coach-message').focus();
});

el('work-entry').addEventListener('input', event => {
  if (event.target.id === 'mark-choice') return;
  el('work-entry').dataset.dirty = 'yes';
  resetComparison();
});
function canReplaceEntry(question = 'Discard the unsaved work entry and open this one?') {
  return !el('work-entry').dataset.dirty || confirm(question);
}

// Weekly review criteria from the four printable teaching guides. Only an
// exact saved objective can open that guide. Never infer an edition from a ref.
const reviewGuides = new Map(Object.entries({
  "Willow Bend · Week 1 · Draw a map that someone else can use.": "Look for a matching map key, accurate step count and a route another person can follow. If turns are reversed, walk back one segment at a time and try again tomorrow.",
  "Willow Bend · Week 2 · Use clues and equal groups to plan a welcome.": "Look for two story clues, equal groups with an explained remainder and a change based on feedback. Revisit any missing step with twelve tokens and a new group size.",
  "Willow Bend · Week 3 · Compare two designs using a fair test.": "Look for an ordered method, a measurement with units and a claim tied to one trial. If the claim is too broad, ask the learner to start again with “In our test…”.",
  "Willow Bend · Week 4 · Use a table to explain changes over time.": "Look for a readable chart, accurate changes and a distinction between an observation and a possible cause. If needed, compare only days 1 and 7 with blocks.",
  "Willow Bend · Week 5 · Explain equal fractions and review the first four weeks.": "Record separately how the learner used a map, evidence, change in height and fractions. Select one item to revisit in week six. Keep the first attempt and the revision together.",
  "Willow Bend · Week 6 · Plan within a budget and check change.": "Check that each subtotal is labelled, the total stays within budget and the learner can explain the decision when funds run short. Retry one shortfall using physical coins.",
  "Willow Bend · Week 7 · Compare sources and build a timeline.": "Look for a correctly spaced timeline and words showing uncertainty. If a guess appears as fact, ask the learner to mark the evidence that supports it or rewrite it as a possibility.",
  "Willow Bend · Week 8 · Use a survey to make a decision that includes others.": "Check that the learner distinguishes the most votes from more than half, accounts for every square and hears more than one viewpoint. Repeat the vote with eight pretend visitors if needed.",
  "Willow Bend · Week 9 · Describe a repeating pattern and test a shadow prediction.": "Look for a complete repeat, an accurate numerical comparison and a distinction between description and measured evidence. Keep the panel for the exhibition.",
  "Willow Bend · Week 10 · Present evidence, respond to questions and revise a design.": "Review four areas separately. Look for a text clue, a checked calculation, a claim supported by data and a revision that helps a visitor. Compare one early and one recent attempt. Write a specific goal and review date.",
  "Harbour Lights · Week 1 · Separate a count from a guess in a newspaper report.": "Look for a careful claim, regrouping and a second check. If a guess slips into the headline, ask the learner to point to its evidence and edit one word.",
  "Harbour Lights · Week 2 · Compare observations and choose a fair headline.": "Check equal graph units, a difference and a limit on the claim. If a large count wins automatically, compare equal time intervals again.",
  "Harbour Lights · Week 3 · Build a picture key using features that a reader can check.": "Look for a visible distinction, a working path to every picture and an area count. If two pictures share an endpoint, add a question just for that pair.",
  "Harbour Lights · Week 4 · Explain a packing decision using equal groups and repeated trials.": "Listen for a distinction between full boxes and boxes needed, a precise message and a reason for caution. If the last box disappears, point to the unpacked copies.",
  "Harbour Lights · Week 5 · Publish a correction supported by a count and a fair comparison.": "Midpoint review. Save a textual clue, a regrouped sum, a fair test and one revision. If help was needed on any part, try just that skill again with a new picture tomorrow.",
  "Harbour Lights · Week 6 · Use timing and vibration clues to explain a missing sound.": "Check the inference, a time line that crosses an hour and an observation about vibration. If the child counts rings as gaps, bridge neighbouring dots with a finger.",
  "Harbour Lights · Week 7 · Show equivalent fractions and recommend a material for a model sail.": "Look for equal parts of a fixed whole, clear instructions and a material choice tied to a result. If halves differ in size, fold and compare again.",
  "Harbour Lights · Week 8 · Use dates and measurements to tell a careful story about change.": "Check a dated caption, equal time intervals and a claim that fits all three widths. If a proposal becomes fact, circle the word that signals a plan.",
  "Harbour Lights · Week 9 · Write and test a delivery rule that reaches every reader.": "Look for an invitation a stranger can use, two sums and a rule tested with both and neither. If an order fails, trace each mark separately.",
  "Harbour Lights · Week 10 · Present an edited newspaper and defend its evidence.": "Final review. Save a kind edit, a sourced claim, a checked calculation and a limit on a test. Compare each with week five. Reteach one uncertain step and set a date to try a new example.",
  "The Clockwork Fair · Week 1 · Separate a promise from a clue and check an inventory.": "Listen for a careful inference, a count across 100 and an addition check. If a promised number becomes an observed one, make two labelled piles and compare them.",
  "The Clockwork Fair · Week 2 · Describe a turn from a fixed starting point.": "Check the starting point, direction, number of turns and final location. If left and right swap, fix the page in place and trace one turn together.",
  "The Clockwork Fair · Week 3 · Compare distances using a common start and finish rule.": "Check precise words, a distance found by subtraction and a choice using every trial. If the larger end reading wins automatically, mark the two starts on a strip.",
  "The Clockwork Fair · Week 4 · Predict linked movements and test a repeating rule.": "Look for the meaning of the metaphor, equal tooth counts and a change of direction at each join. If both wheels get six turns, circle the groups of 16 together.",
  "The Clockwork Fair · Week 5 · Teach a visitor how a toy moves and check their prediction.": "Midpoint review. Save a clear instruction, a checked prediction, a result that challenged a claim and one revision. If a prompt helped, record it and try a fresh case next week.",
  "The Clockwork Fair · Week 6 · Reflect a design across a line and check matching pairs.": "Check whether the learner distinguishes inference from fact and checks both row and distance. If dots drift up or down, trace one horizontal row at a time.",
  "The Clockwork Fair · Week 7 · Find an unknown weight using equal groups on a level balance.": "Look for a fair starting condition, equal changes to both sides and a substitution check. If a single bear gets all 14 blocks, draw a space for each bear.",
  "The Clockwork Fair · Week 8 · Compare possible outcomes with the results of a small trial.": "Listen for equally likely spaces, the difference between chance and observations, and a possible outcome after a streak. If the next win seems certain, list all possible stops again.",
  "The Clockwork Fair · Week 9 · Design a show that a visitor can follow in more than one way.": "Look for two matching cues, a correct hour change and one controlled comparison. If minutes reach sixty, split the interval at the next hour and restart at zero.",
  "The Clockwork Fair · Week 10 · Solve the key mystery and defend a toy demonstration with evidence.": "Final review. Compare week five with a revised clue, a checked calculation, a claim supported by trials and an explanation for a visitor. Pick one new example to revisit in a week.",
  "Mountain Mail · Week 1 · Use an address clue and a map scale to choose a route.": "Look for a named reader, a scale calculation and separate units for height and length. If steps become kilometres, draw a group of dots under each step and try again.",
  "Mountain Mail · Week 2 · Explain a rain record and trace a drop through the valley.": "Check that daily amounts add to the final reading when nothing leaves. Ask for one change of state. If the final level is counted twice, cover the earlier marks and count the new ones.",
  "Mountain Mail · Week 3 · Read temperatures across zero and describe a change of state.": "Listen for a start and finish in the correct order, the size of a change and a visible sign of melting. If the learner counts seven marks as seven moves, trace the gaps instead.",
  "Mountain Mail · Week 4 · Explain where a stream moved material and what the evidence supports.": "Check the order of events, a comparison of changes and a question about missing evidence. If erosion and deposition blur together, mark a departure point and an arrival point on one drawing.",
  "Mountain Mail · Week 5 · Choose a wrapper using trial results and a mass limit.": "Midpoint review. Keep a precise instruction, a checked total, an evidence-based choice and a revised claim. If the wrapper was forgotten, rebuild the sum with labelled pieces before trying a new parcel.",
  "Mountain Mail · Week 6 · Connect an old place name with a new one using independent clues.": "Look for a link supported by a dated notice, an interval check and an honest unknown. If newer always seems more trustworthy, ask which record actually names both places.",
  "Mountain Mail · Week 7 · Design a stamp that tells a story and fits a budget.": "Check the message, the difference between saving and change, and the predicted print direction. If strips are counted as one stamp, point to every stamp in a strip before pricing it.",
  "Mountain Mail · Week 8 · Use a vote and a test result to make a fair proposal.": "Check that the learner states another view fairly, uses a strict majority and distinguishes a model from a real site. If the largest group is called a majority, compare it with all other groups together.",
  "Mountain Mail · Week 9 · Shorten a message and test whether a copy keeps its meaning.": "Look for a concise message that keeps the facts, an accurate count including blanks and a check that catches a changed word. If two messages seem identical, compare one field at a time.",
  "Mountain Mail · Week 10 · Deliver a reply and compare the evidence for two decisions.": "Year review. Keep a revised inference, a calculation with units and a supported test result. Compare a first and recent sample. Record one change in independence, one unresolved question and a date to try a fresh example."
}));

// The queue contains indices for one learner and one goal only. It survives
// just the successful correction of its current entry, never a general render.
let marking = null;
function resetMarking() {
  marking = null;
  el('mark-coach').hidden = true;
  el('mark-current').hidden = el('mark-comments').hidden = true;
  el('mark-guide').open = false;
  el('mark-choice').value = '';
  el('mark-use').disabled = true;
  for (const id of ['position', 'objective', 'criterion', 'source', 'preview'])
    el('mark-' + id).textContent = '';
}
function showMarking(goals) {
  const picker = el('mark-goal');
  picker.onchange = null;
  picker.replaceChildren();
  el('mark-pick').replaceChildren();
  el('marking').open = false;
  el('mark-context').textContent = '';
  el('mark-start').disabled = true;
  const pending = workRows(goals).filter(({record}) =>
    record.kind !== 'Reviewer comment' && record.status !== 'Reviewed');
  el('marking').hidden = !pending.length;
  if (!pending.length) return;
  const learner = plan.people[selected].name;
  el('mark-context').textContent = learner + ' · ' + countLabel(pending.length, 'outstanding record') +
    (earlierPeriod ? ' · Earlier period starting ' + earlierPeriod : ' · Current teaching period');
  for (const i of new Set(pending.map(row => row.i))) picker.add(new Option(goals[i].task, i));
  picker.onchange = () => {
    const list = el('mark-pick');
    list.replaceChildren();
    el('mark-start').disabled = true;
    const rows = pending.filter(row => row.i === Number(picker.value))
      .sort((a,b) => a.record.date.localeCompare(b.record.date));
    for (const {record, j} of rows) {
      const label = node('label'), field = node('input');
      label.className = 'check';
      field.type = 'checkbox';
      field.value = j;
      label.append(field, node('span', [record.date, record.ref, record.kind, record.status].join(' · ')));
      list.append(label);
    }
  };
  picker.onchange();
}
el('mark-pick').onchange = () => {
  el('mark-start').disabled = !el('mark-pick').querySelector('input:checked');
};
el('mark-start').onclick = () => {
  const todo = [...el('mark-pick').querySelectorAll('input:checked')].map(field => +field.value);
  if (busy || !todo.length || !canReplaceEntry()) return;
  for (const field of el('mark-pick').querySelectorAll('input')) field.checked = false;
  el('mark-start').disabled = true;
  reviewOne({goal:+el('mark-goal').value, todo, total:todo.length}, false, '');
};
function reviewOne(queue, open, comment) {
  const {goal, todo, total} = queue;
  const target = learningPeriod().goals[goal];
  const record = target.records[todo[0]];
  workForm(goal, todo[0], record);
  marking = queue;
  el('marking').open = false;
  el('mark-current').hidden = el('mark-comments').hidden = false;
  el('mark-position').textContent = plan.people[selected].name + ' · Review ' +
    (total - todo.length + 1) + ' of ' + total + ' · ' + record.ref;
  el('mark-guide').open = open;
  el('mark-objective').textContent = target.task;
  const guide = reviewGuides.get(target.task);
  el('mark-criterion').textContent = guide ? 'Teaching notes · ' + guide :
    'No exact weekly guide. Check the original instructions and edition. Identify one demonstrated skill, the support given and a next step.';
  el('mark-coach').hidden = record.kind !== 'Kolibri';
  el('mark-source').textContent = record.kind === 'Kolibri' ?
    digitalEvidence(record) + ' Check the learner, attempt and date in Kolibri Coach before saving.' :
    'Check the reference against the original sample. Accept different explanations supported by evidence.';
  el('mark-choice').value = comment;
  el('mark-choice').onchange();
  el('work-save').textContent = todo.length > 1 ? 'Save and review next' : 'Save last response';
  el('mark-position').focus();
}
function advanceReview(queue, saved) {
  queue.todo.shift();
  if (queue.todo.length) {
    reviewOne(queue, queue.open, queue.comment);
    return;
  }
  workForm();
  el('work-message').textContent = saved ? 'Last response saved. Review sequence ended.' :
    'Review sequence ended. Skipped work is unchanged.';
  el('work-message').focus();
}
function currentReview() {
  return marking && {...marking, todo:[...marking.todo], open:el('mark-guide').open, comment:el('mark-choice').value};
}
el('mark-coach').onclick = () => {
  el('coach-check').open = true;
  el('coach-check').querySelector('summary').focus();
};
el('mark-skip').onclick = () => {
  if (!busy && marking && canReplaceEntry('Discard the unsaved response and skip this record?'))
    advanceReview(currentReview(), false);
};
el('mark-stop').onclick = () => {
  if (busy || !marking || !canReplaceEntry('Discard this unsaved response and end the sequence?')) return;
  workForm();
  el('work-message').textContent = 'Review sequence ended. Earlier saves are unchanged.';
  el('work-message').focus();
};
el('mark-choice').onchange = () => {
  el('mark-preview').textContent = el('mark-choice').value;
  el('mark-use').disabled = !el('mark-choice').value;
};
el('mark-use').onclick = () => {
  const field = el('work-feedback'), text = el('mark-choice').value;
  if (busy || !marking || !text || (field.value && !confirm('Replace this feedback draft with the previewed comment?'))) return;
  field.value = text;
  el('work-entry').dataset.dirty = 'yes';
  field.focus();
};

const workFields = ['date','kind','ref','status','note','feedback','next','role','followup'];
function workForm(goalIndex = 0, index = -1, record = null) {
  resetMarking();
  clearComparison();
  const form = el('work-entry');
  form.reset();
  officeFiles.reset(record);
  for (const name of ['ref', 'score', 'note', 'feedback', 'next']) freshField(el('work-' + name));
  delete form.dataset.dirty;
  form.dataset.edit = index;
  el('work-goal').value = String(goalIndex);
  el('work-goal').disabled = !!record;
  el('work-heading').textContent = record ? 'Edit saved work' : 'Record work';
  el('work-save').textContent = record ? 'Save correction' : 'Save record';
  el('declaration').open = !!record?.declaration;
  fillDeclaration(record?.declaration);
  if (record) {
    for (const field of [...workFields, 'score']) el('work-' + field).value = record[field] ?? '';
  } else {
    el('work-date').value = workDay();
  }
  updateScore();
  el('work-message').textContent = '';
}
el('work-new').onclick = () => {
  if (busy || !canReplaceEntry('Clear this unsaved work entry? Saved records will stay unchanged.')) return;
  workForm();
  el('work-goal').focus();
};

submit('work-entry', () => {
  if (officeFiles.checking()) return warn(Error('Wait for the file check to finish before saving.'));
  if (officeFiles.invalid()) return warn(Error('Choose a different Office file or clear the file choice before saving.'));
  const goal = el('work-goal').selectedIndex;
  const index = Number(el('work-entry').dataset.edit);
  const record = {};
  for (const field of workFields) {
    record[field] = el('work-' + field).value.trim();
  }
  const goals = learningPeriod().goals;
  if (record.kind === 'Kolibri' && (index < 0 || goals[goal].records[index].ref !== record.ref) &&
      workRows(goals).some(row => (row.i !== goal || row.j !== index) && workKey(row.record.ref) === workKey(record.ref))) {
    return warn(Error('Already recorded for this learner. Check the existing reference or use a distinct attempt.'));
  }
  const declaration = readDeclaration();
  if (declaration) record.declaration = declaration;
  if (officeFiles.version()) record.office = officeFiles.version();
  const score = el('work-score');
  record.score = score.disabled || !score.value ? null : score.valueAsNumber;
  const queue = currentReview();
  update((_, person) => {
    const records = learningPeriod(person).goals[goal].records ||= [];
    if (index < 0) records.push(record);
    else {
      if (records[index].evidenceId) record.evidenceId = records[index].evidenceId;
      records[index] = record;
    }
  }, selected, () => {
    if (queue) return advanceReview(queue, true);
    el('work-goal').selectedIndex = goal;
    el('work-message').textContent = (index < 0 ? 'Saved ' : 'Updated ') + record.ref;
    el('work-message').focus();
  }, {savingWork: true});
});

function describeWork(record, {marks, feedback, followup}) {
  const parts = [record.date, record.kind, record.status];
  if (marks && record.score !== null) parts.push(record.score + '%');
  const lines = [parts.join(' · ')];
  if (feedback && record.feedback) lines.push('Feedback · ' + record.feedback);
  if (followup && (record.next || record.followup)) {
    lines.push(['Follow-up', record.role, record.followup, record.next].filter(Boolean).join(' · '));
  }
  return lines;
}

// These choices belong to this selection and recipient only. A newly
// selected record must never inherit another record's sharing choices.
function shareKey(check) {
  return 'share-' + check.dataset.goal + '-' + check.dataset.record;
}
function showSharingOptions() {
  el('work-marks').checked = el('work-tasks').checked = false;
  const box = el('work-sharing'), goals = learningPeriod()?.goals || [];
  const checked = new Set([...box.querySelectorAll('input:checked')].map(field => field.id));
  box.replaceChildren();
  for (const check of el('work-list').querySelectorAll('input:checked')) {
    const goal = goals[check.dataset.goal], record = goal.records[check.dataset.record];
    if (!record.feedback && !record.next && !record.followup) continue;
    const group = node('fieldset');
    group.append(node('legend', [record.date, record.ref, goal.task].join(' · ')));
    function choice(id, text) {
      const label = node('label'), field = node('input');
      label.className = 'check';
      field.type = 'checkbox';
      field.id = shareKey(check) + '-' + id;
      field.checked = checked.has(field.id);
      label.append(field, node('span', text));
      group.append(label);
    }
    if (record.feedback) choice('feedback', 'Include feedback · ' + record.feedback);
    if (record.next || record.followup)
      choice('followup', ['Include follow-up', record.role, record.followup, record.next].filter(Boolean).join(' · '));
    box.append(group);
  }
  previewWork();
}

function resetRecipient() {
  const educator = el('work-recipient').value === 'Educator handover';
  el('handover').hidden = !educator;
  for (const field of el('handover').querySelectorAll('input')) freshField(field);
  el('work-print').hidden = !!window.LampNative;
  el('work-print').textContent = educator ? 'Print selected handover' :
    el('work-recipient').value === 'Learner feedback' ? 'Print feedback slip' : 'Print selected portfolio';
  el('work-phase').selectedIndex = 0;
  el('work-marks').checked = el('work-tasks').checked = false;
  el('work-sharing').replaceChildren();
}

function previewWork() {
  const goals = learningPeriod()?.goals || [];
  const lines = [], dates = [];
  for (const check of el('work-list').querySelectorAll('input:checked')) {
    const goal = goals[check.dataset.goal];
    const record = goal.records[check.dataset.record];
    dates.push(record.date);
    if (el('work-tasks').checked) lines.push(goal.task, record.ref);
    const key = shareKey(check);
    lines.push(...describeWork(record, {
      marks:el('work-marks').checked,
      feedback:el(key + '-feedback')?.checked,
      followup:el(key + '-followup')?.checked
    }), '');
  }
  // The learner and omission counts are a private check outside the output.
  const extras = el('work-sharing').querySelectorAll('input');
  const included = [...extras].filter(field => field.checked).length;
  el('work-sharing-count').textContent = dates.length ?
    plan.people[selected].name + ' · ' + countLabel(dates.length, 'record') + ' selected' +
    (extras.length ? ' · ' + included + ' of ' + extras.length + ' feedback and follow-up items included' : '') : '';
  const heading = [el('work-recipient').value + ' · ' + el('work-phase').value];
  if (!el('handover').hidden && dates.length) {
    dates.sort();
    const from = el('work-from').value || dates[0];
    const through = el('work-through').value || dates.at(-1);
    heading.push('Review period · ' + from + ' to ' + through);
    for (const [id, label] of [['role','For'], ['goals','Agreed goals'], ['responsibility','Responsibilities'],
                               ['return','Return by'], ['questions','Questions']]) {
      const text = el('handover-' + id).value.trim();
      if (text) heading.push(label + ' · ' + text);
    }
    heading.push('', 'Selected work');
    lines.push('Reviewer comments', '', '________________________________________', '',
      'Next step and check-in', '', '________________________________________');
  }
  el('work-export').disabled = el('work-print').disabled = !lines.length;
  el('work-preview').textContent = lines.length ?
    [...heading, '', ...lines].join('\n').trimEnd() : 'Select work to preview a copy.';
}
el('work-recipient').onchange = () => {
  resetRecipient();
  showSharingOptions();
};
el('work-list').onchange = showSharingOptions;
el('work-phase').onchange = el('work-sharing').onchange = el('handover').oninput =
  el('work-tasks').onchange = el('work-marks').onchange = previewWork;
el('work-clear-copy').onclick = () => {
  if (hasHandoverDraft() &&
      !confirm('Discard the handover details and clear your selection? Saved work will stay unchanged.')) return;
  for (const box of el('work-list').querySelectorAll('input:checked')) box.checked = false;
  el('work-recipient').selectedIndex = 0;
  resetRecipient();
  previewWork();
  el('work-history-title').focus();
};
function validHandoverDate() {
  const field = el('handover-return');
  return el('handover').hidden || !field.value || field.reportValidity();
}
el('work-export').onclick = () => {
  if (!el('work-export').disabled && validHandoverDate())
    download('family-portfolio.txt', el('work-preview').textContent);
};
el('work-print').onclick = () => {
  if (el('work-print').hidden || el('work-print').disabled || !validHandoverDate()) return;
  const output = node('pre', el('work-preview').textContent);
  output.id = 'handover-print';
  document.body.append(output);
  document.body.classList.add('print-handover');
  try { window.print(); }
  finally {
    output.remove();
    document.body.classList.remove('print-handover');
  }
};

function digitalEvidence(record) {
  if (!record) return 'No matching Kolibri entry. Classroom progress is unknown.';
  const result = ['Assigned', 'Unreturned'].includes(record.status) ? 'No confirmed attempt' :
    record.score === null ? 'No score recorded' : 'Recorded score ' + record.score + '%';
  return [record.date, record.status, result].join(' · ') + '. This manual entry may be stale.';
}

// Count the same records as the visible list. Never infer a mark, completion or
// outstanding task from missing evidence or an unverified classroom report.
function reviewOverview(matches) {
  const totals = el('work-totals'), next = el('work-next-review');
  totals.replaceChildren();
  next.replaceChildren();
  el('work-results').hidden = !matches.length;
  for (const id of ['work-marks-summary', 'work-kolibri']) el(id).textContent = '';
  if (!matches.length) return;
  const work = matches.map(row => row.record).filter(r => r.kind !== 'Reviewer comment');
  function addCount(label, count) {
    const item = node('div');
    item.append(node('dt', label), node('dd', String(count)));
    totals.append(item);
  }
  for (const option of el('work-filter').options) {
    if (option.value) addCount(option.value, work.filter(r => r.status === option.value).length);
  }
  addCount('Reviewer comments', matches.length - work.length);
  if (work.length) {
    const attempts = work.filter(r => !['Assigned', 'Unreturned'].includes(r.status));
    const missing = attempts.filter(r => r.score === null).length;
    const zero = attempts.filter(r => r.score === 0).length;
    el('work-marks-summary').textContent = attempts.length ?
      'Marks across attempts and reviews · ' + missing + ' without a mark · ' + zero + ' scored zero · ' +
      (attempts.length - missing - zero) + ' scored above zero' : 'No attempted work in this view.';
  }

  const dated = matches.filter(({goal, record}) => goal.stage !== 'Complete' && record.followup);
  dated.sort((a, b) => a.record.followup.localeCompare(b.record.followup));
  const focus = dated[0] || matches.find(({goal, record}) => goal.stage !== 'Complete' && record.next);
  if (focus) {
    const {record, i, j} = focus;
    const today = workDay(), date = record.followup;
    const when = !date ? 'Next step' : date < today ? 'Follow-up date passed' :
      date === today ? 'Follow up today' : 'Next follow-up';
    next.append(node('h4', [when, date].filter(Boolean).join(' · ')),
      node('p', [record.role, record.next || 'Check in together', record.ref].join(' · ')),
      button('Find this record', () => el('work-row-' + i + '-' + j).focus()));
  } else {
    next.append(node('p', 'No follow-up recorded for an unfinished milestone in this view.'));
  }
  const latest = work.find(r => r.kind === 'Kolibri');
  el('work-kolibri').textContent = (latest ? 'Latest matching Kolibri entry · ' : '') +
    digitalEvidence(latest) + ' Check lesson completion and quiz attempts in the learner’s coach report.';
}

el('work-week').onclick = () => {
  el('work-from').value = workDay(6);
  el('work-through').value = workDay();
  listWork();
};
el('work-all').onclick = () => {
  el('work-from').value = el('work-through').value = '';
  el('work-milestone').selectedIndex = el('work-filter').selectedIndex = 0;
  listWork();
};
el('work-entry-jump').onclick = () => el('work-ref').focus();
el('work-jump').onclick = () => el('work-history-title').focus();

function listWork() {
  const goals = learningPeriod()?.goals || [];
  const from = el('work-from').value, through = el('work-through').value;
  const filter = el('work-filter').value, milestone = el('work-milestone').value;
  const list = el('work-list');
  list.replaceChildren();
  const rows = workRows(goals);
  el('work-overview').hidden = el('work-history').hidden = !rows.length;
  el('work-overview-title').textContent = 'Progress by work date' + (rows.length ? ' · ' + plan.people[selected].name : '');
  const matches = rows.filter(({record, i}) =>
    (!from || record.date >= from) && (!through || record.date <= through) &&
    (!filter || record.status === filter) && (!milestone || i === Number(milestone)));
  el('work-count').textContent = from && through && from > through ? 'Choose an end date on or after the start.' :
    countLabel(matches.length, 'record') + ' shown';
  matches.sort((a, b) => b.record.date.localeCompare(a.record.date));
  reviewOverview(matches);
  for (const {goal, i, record, j} of matches) {
    const row = node('article');
    row.id = 'work-row-' + i + '-' + j;
    row.tabIndex = -1;
    const label = node('label');
    label.className = 'check';
    const check = node('input');
    check.type = 'checkbox';
    check.dataset.goal = i;
    check.dataset.record = j;
    label.append(check, node('span', 'Select ' + record.ref + ' · ' + goal.task));
    row.append(label);
    for (const line of describeWork(record, {marks:true, feedback:true, followup:true})) row.append(node('p', line));
    if (record.note) {
      const note = node('p', 'Planner only · ' + record.note);
      note.className = 'private-note';
      row.append(note);
    }
    if (record.declaration) row.append(privateDeclaration(record.declaration));
    if (record.office) {
      const version = node('p', record.office.format.toUpperCase() + ' · Choose Edit record to check a saved copy.');
      version.className = 'private-note';
      row.append(version);
    }
    row.append(button('Edit record', () => {
      if (busy || !canReplaceEntry()) return;
      workForm(i, j, record);
      el('work-ref').focus();
    }), button('Remove record', () => {
      if (confirm('Remove this record from the learning plan? Saved copies stay separate.')) {
        update((_, p) => learningPeriod(p).goals[i].records.splice(j, 1), selected, () => {
          el('work-message').textContent = 'Record removed';
          el('work-message').focus();
        });
      }
    }));
    if (record.kind !== 'Reviewer comment' && goal.records.length < 24) {
      const label = ['Assigned', 'Unreturned'].includes(record.status) ? 'Record submission' : 'Record another attempt';
      row.append(button(label, () => {
        if (busy || !canReplaceEntry()) return;
        workForm(i);
        el('work-kind').value = record.kind;
        if (record.kind === 'Office file') el('office-tools').open = true;
        el('work-entry').dataset.dirty = 'yes';
        el('work-heading').textContent = label;
        el('work-message').textContent = 'Give this attempt a new reference. The earlier record stays unchanged.';
        el('work-ref').focus();
      }));
    }
    if (record.feedback) row.append(button('Reuse feedback', () => {
      if (busy || !canReplaceEntry()) return;
      workForm(i);
      el('work-feedback').value = record.feedback;
      el('work-entry').dataset.dirty = 'yes';
      el('work-ref').focus();
    }));
    if (record.next && !earlierPeriod) row.append(button('Plan next step', () => {
      el('task').value = record.next;
      el('target').value = record.followup;
      el('task').focus();
    }));
    label.lastChild.id = 'work-label-' + i + '-' + j;
    for (const action of row.querySelectorAll('button')) action.setAttribute('aria-describedby', label.lastChild.id);
    list.append(row);
  }
  showSharingOptions();
}
el('work-filter').onchange = el('work-milestone').onchange = el('work-from').oninput = el('work-through').oninput = listWork;

// Week-end decisions belong to the current view. Only new practice milestones
// can be saved. Never change the evidence or replace a household week here.
function resetPractice(goals) {
  const panel = el('practice-review'), first = el('practice-start');
  panel.open = false;
  panel.hidden = !!earlierPeriod || !goals.some(g => g.records?.some(r => r.kind !== 'Reviewer comment'));
  first.value = panel.hidden ? '' : plan.week?.start || workDay(6);
  showPractice();
}

function showPractice() {
  learningWeek.discardPractice();
  const first = el('practice-start'), target = el('practice-target'), list = el('practice-list');
  const context = el('practice-context');
  const previous = el('practice-previous');
  previous.hidden = el('practice-review').hidden || !plan.week || plan.week.start < '0001-01-08';
  previous.disabled = previous.hidden || first.value === dateOffset(plan.week.start, -7);
  list.replaceChildren();
  el('practice-preview').replaceChildren();
  el('practice-message').textContent = context.textContent = target.value = '';
  el('practice-save').disabled = el('practice-date').hidden = el('practice-schedule').hidden = true;
  el('practice-week').checked = false;
  el('practice-minutes').value = '15';
  if (el('practice-review').hidden) return;
  if (!first.value || !first.validity.valid) {
    context.textContent = 'Choose a valid start date with room for a follow-up after the week.';
    return;
  }
  const person = plan.people[selected], through = dateOffset(first.value, 6);
  target.min = dateOffset(first.value, 7);
  target.value = dateOffset(first.value, 13) || target.min;
  const rows = workRows(person.goals).filter(({record}) => record.kind !== 'Reviewer comment' &&
    record.date >= first.value && record.date <= through).sort((a,b) => a.record.date.localeCompare(b.record.date));
  context.textContent = [person.name, first.value + ' to ' + through, countLabel(rows.length, 'record')].join(' · ');
  for (const {goal, record} of rows) {
    const row = node('article'), label = node('label');
    const choice = node('select');
    choice.add(new Option('Leave undecided', ''));
    for (const value of ['Keep', 'Practise', 'Defer', 'Drop']) choice.add(new Option(value, value));
    label.append(node('span', [record.date, record.ref, goal.task].join(' · ')), choice);
    const wording = node('label', 'Practice milestone for ' + record.ref), field = node('input');
    field.maxLength = 120;
    field.autocomplete = 'off';
    field.value = record.next;
    wording.append(field);
    wording.hidden = true;
    choice.onchange = () => { wording.hidden = choice.value !== 'Practise'; };
    row.append(label, node('p', record.kind === 'Kolibri' ? digitalEvidence(record) :
      [record.kind, record.status].join(' · ')), wording);
    list.append(row);
  }
}

function previewPractice() {
  const target = el('practice-target'), preview = el('practice-preview'), person = plan.people[selected];
  const tasks = [];
  preview.replaceChildren();
  for (const row of el('practice-list').children) {
    const choice = row.querySelector('select').value;
    if (!choice) continue;
    const task = row.querySelector('input').value.trim();
    if (choice === 'Practise') tasks.push(task);
    preview.append(node('p', choice + ' · ' + row.querySelector('span').textContent +
      (choice === 'Practise' && task ? ' → ' + task : '')));
  }
  el('practice-date').hidden = el('practice-schedule').hidden = !tasks.length;
  if (!tasks.length) el('practice-week').checked = false;
  const schedule = el('practice-week').checked;
  el('practice-length').hidden = el('practice-explain').hidden = !schedule;
  const start = dateOffset(el('practice-start').value, 7);
  const unique = new Set(person.goals.map(g => workKey(g.task)));
  const before = unique.size;
  for (const task of tasks) unique.add(workKey(task));
  const noPractice = preview.childElementCount ?
    'Review only. These choices are temporary. No milestones or activities will change.' :
    'Choose Practise to add a milestone.';
  const problem = !tasks.length ? noPractice :
    tasks.includes('') ? 'Enter a milestone for each practice item.' :
    unique.size !== before + tasks.length ? 'Choose distinct wording for each new milestone or use the existing goal.' :
    person.goals.length + tasks.length > milestoneLimit ? 'Too many milestones for this teaching year.' :
    !target.value || !target.validity.valid ? 'Choose a review date after this week.' :
    schedule && (!start || !dateOffset(start,6)) ? 'Choose an earlier week to preview seven days.' :
    schedule && !el('practice-minutes').validity.valid ? 'Choose 1 to 480 whole minutes per activity.' : '';
  el('practice-message').textContent = problem ||
    [person.name, countLabel(tasks.length, 'new milestone'), 'Review on ' + target.value].join(' · ');
  el('practice-save').disabled = !!problem;
  const goals = tasks.map(task => ({task, stage:'Planned', target:target.value}));
  let blocked = '';
  if (schedule && !problem) {
    const box = node('div');
    box.id = 'practice-timetable';
    blocked = learningWeek.practiceSummary(box,start,goals,+el('practice-minutes').value);
    preview.append(node('h3','Suggested week · nothing saved yet'),box);
  }
  return {goals, blocked};
}
el('practice-start').oninput = showPractice;
el('practice-previous').onclick = () => {
  if (el('practice-previous').disabled) return;
  if (el('practice-list').querySelector('option:checked:not([value=""])') &&
      !confirm('Clear these unsaved choices and review the week before your saved plan?')) return;
  el('practice-start').value = dateOffset(plan.week.start, -7);
  showPractice();
  el('practice-start').focus();
};
el('practice-list').onchange = el('practice-list').oninput = el('practice-target').oninput = previewPractice;
el('practice-week').onchange = el('practice-minutes').oninput = previewPractice;
el('practice-save').onclick = () => {
  if (busy || earlierPeriod || el('practice-review').hidden) return;
  const {goals:additions, blocked} = previewPractice();
  if (el('practice-save').disabled) return;
  if (marking || el('work-entry').dataset.dirty || editedMilestones()) {
    el('practice-message').textContent = 'Finish your milestone edits, work entry or review sequence first.';
    el('practice-message').focus();
    return;
  }
  const schedule = el('practice-week').checked;
  const start = dateOffset(el('practice-start').value, 7), minutes = +el('practice-minutes').value;
  update((_, person) => person.goals.push(...additions), selected, () => {
    el('practice-review').open = true;
    el('practice-message').textContent = 'Added ' + countLabel(additions.length, 'practice milestone') + '.' +
      (blocked ? ' Saved but not scheduled. ' + blocked + ' Use Plan from current milestones to schedule later.' : '');
    el('practice-message').focus();
    if (schedule && !blocked) learningWeek.previewPractice(start, additions, minutes);
  });
};

function showPortfolio(goals) {
  showMarking(goals);
  resetPractice(goals);
  el('portfolio').hidden = !goals.length;
  el('coach-check').open = false;
  el('coach-learner').textContent = goals.length ? 'You are viewing the planner for ' + plan.people[selected].name + '.' : '';
  el('coach-goal').replaceChildren(...goals.map((g, i) => new Option(g.task, i)));
  el('work-goal').replaceChildren(...goals.map((g, i) => new Option(g.task, i)));
  el('work-milestone').replaceChildren(new Option('All milestones', ''),
    ...goals.map((g, i) => new Option(g.task, i)));
  workForm();
  el('work-from').value = el('work-through').value = '';
  el('work-filter').selectedIndex = el('work-recipient').selectedIndex = 0;
  resetRecipient();
  listWork();
}

// A report reads one saved teaching period. It never changes portfolio filters,
// history, completion or the family week. Optional choices live only in this view.
const datedReport = (() => {
  const get = id => el('report-' + id);
  const first = get('from'), last = get('through'), kind = get('kind');
  const preview = get('preview');

  function uncheck() {
    get('checked').checked = false;
    get('save').disabled = get('print').disabled = true;
  }
  function clearChoices() {
    for (const field of get('extras').querySelectorAll('input')) {
      if (field.type === 'checkbox') field.checked = false;
      else freshField(field);
    }
    get('samples').hidden = get('format').value !== 'index';
    get('details').hidden = get('format').value !== 'full';
  }
  function clear() {
    uncheck();
    get('review').hidden = true;
    get('format').value = 'full';
    get('extras').onchange = get('extras').oninput = null;
    for (const id of ['activities', 'carry', 'pick', 'message', 'preview']) get(id).replaceChildren();
    clearChoices();
  }
  function endDate() {
    clear();
    const date = first.value;
    last.readOnly = kind.value === 'Week';
    last.value = '';
    if (!date || !first.validity.valid) return;
    if (kind.value === 'Year') {
      const person = plan.people[selected];
      const next = earlierPeriod && [...person.history, person].find(p => p.period > earlierPeriod);
      if (next && date === earlierPeriod) last.value = dateOffset(next.period, -1);
      else {
        const year = new Date(date + 'T00:00:00Z');
        year.setUTCFullYear(year.getUTCFullYear() + 1);
        last.value = year.getUTCFullYear() > 9999 ? '9999-12-31' : dateOffset(year.toISOString().slice(0, 10), -1);
      }
    } else last.value = dateOffset(date, last.readOnly ? 6 : 69);
    if (!last.value) get('message').textContent = 'Choose an earlier start date or a shorter reporting period.';
  }
  function dates() {
    const period = learningPeriod()?.period;
    first.value = kind.value === 'Week' && !earlierPeriod ? workDay(6) : period || workDay().slice(0, 4) + '-01-01';
    endDate();
  }
  function reset(person, period) {
    clear();
    el('period-report').open = false;
    el('period-report').hidden = !period?.goals?.length && !(person && !earlierPeriod &&
      plan.week?.tasks.some(task => task.name === person.name));
    get('context').textContent = person ? person.name + ' · ' +
      (period?.period ? 'Teaching year starting ' + period.period : 'Current teaching period') : '';
    get('print').hidden = !!window.LampNative;
    kind.selectedIndex = 0;
    dates();
  }
  kind.onchange = dates;
  first.oninput = endDate;
  last.oninput = clear;
  get('clear').onclick = () => { clear(); kind.focus(); };
  get('checked').onchange = () => {
    get('save').disabled = get('print').disabled = !get('checked').checked || !preview.childElementCount;
  };

  function choices(id, title, options, hint) {
    const group = get(id);
    group.append(node('h4', title), node('p', hint));
    return options.map(text => {
      const label = node('label'), field = node('input');
      label.className = 'check';
      field.type = 'checkbox';
      label.append(field, node('span', text));
      group.append(label);
      return field;
    });
  }

  submit('report-form', () => {
    clear();
    const from = first.value, through = last.value;
    const message = get('message');
    if (!from || !through || from > through) {
      message.textContent = 'Choose a valid range ending on or after the first date.';
      message.focus();
      return;
    }
    const inside = date => date >= from && date <= through;
    const person = plan.people[selected], period = learningPeriod();
    const goals = period.goals || [];
    const due = goals.filter(goal => inside(goal.target));
    const rows = workRows(goals).filter(row => inside(row.record.date))
      .sort((a, b) => a.record.date.localeCompare(b.record.date));
    const work = rows.map(row => row.record).filter(record => record.kind !== 'Reviewer comment');
    const counts = status => work.filter(record => record.status === status).length;
    const attempts = work.filter(record => !['Assigned', 'Unreturned'].includes(record.status));
    // There is only one current working week. Never assume shared work was
    // completed by this learner or reconstruct resources for an earlier year.
    const week = plan.week;
    const activities = !earlierPeriod && week ? week.tasks
      .filter(t => t.name === person.name)
      .map(t => ({date:dateOffset(week.start, t.day), task:t}))
      .filter(a => inside(a.date) && (!period.period || a.date >= period.period))
      .sort((a, b) => a.date.localeCompare(b.date))
      .map(({date, task}) => [date, task.task, task.minutes + ' min', task.done ? 'Done' : 'Planned',
        task.material && 'Resources · ' + task.material].filter(Boolean).join(' · ')) : [];
    if (!due.length && !rows.length && !activities.length) {
      message.textContent = 'No review dates, saved work or individual activities here. Check the dates and teaching period.';
      message.focus();
      return;
    }
    const carry = rows.filter(({record}) => record.next || record.followup)
      .map(({record, goal}) => [record.followup, record.role, record.next || 'Check in together',
        goal.task, record.ref].filter(Boolean).join(' · '));
    const extras = choices('activities', 'Activities and resources', activities,
      activities.length ? 'Choose individual activities from the current working week only. Check the resource text.' :
        'No matching individual activities. Shared tasks and previous weeks are unavailable here.');
    const steps = choices('carry', 'Next steps to carry forward', carry,
      carry.length ? 'Choose steps that still apply. A later attempt may have resolved an earlier one.' :
        'No follow-up saved on these records.');
    const samples = rows.map(({record, goal}) =>
      [record.date, goal.task, record.ref, record.kind, record.status,
        record.status === 'Unreturned' && record.kind !== 'Reviewer comment' && 'Missing sample']
        .filter(Boolean).join(' · '));
    let picks;
    get('review').hidden = false;
    function draw() {
      uncheck();
      preview.replaceChildren();
      const chosen = fields => fields.filter(field => field.checked).map(field => field.nextElementSibling.textContent);
      const selectedTasks = chosen(extras), selectedSteps = chosen(steps);
      const format = get('format').value;
      if (format === 'full' && !due.length && !rows.length && !selectedTasks.length) {
        message.textContent = 'Select an activity below to preview this report.';
        return;
      }
      const heading = text => preview.append(node('h4', text));
      const line = text => preview.append(node('p', text));
      const index = format === 'index';
      if (index) {
        if (!picks) picks = choices('pick', 'Dated samples', samples, samples.length ?
          'Original work and revisions can be chosen separately.' : 'No saved samples in this date range.');
        if (!picks.some(box => box.checked)) {
          message.textContent = samples.length ? 'Select a sample for the index.' : 'Choose dates with saved work.';
          return;
        }
      }
      message.textContent = 'Check the preview below before printing or saving.';
      heading(format === 'full' ? kind.value + ' progress report · ' + person.name :
        (index ? 'Evidence index' : 'Family summary') + ' · ' + kind.value);
      const subject = get('subject').value.trim();
      if (subject) line('Subject · ' + subject);
      line(from + ' through ' + through + ' inclusive · Prepared ' + workDay());
      line(period.period ? 'Teaching year starting ' + period.period : 'Current teaching period');
      if (index) {
        for (const [id, title] of [['folder', 'Paper folder'], ['reflection', 'Learner reflection'], ['support', 'Support received']]) {
          const text = get(id).value.trim();
          if (text) line(title + ' · ' + text);
        }
        heading('Selected samples');
        let number = 0;
        picks.forEach((box, i) => {
          if (!box.checked) return;
          const item = node('article');
          item.append(node('p', (++number) + '. ' + samples[i]));
          const r = rows[i].record;
          if (get('next').checked && (r.next || r.followup))
            item.append(node('p', ['Next step', r.role, r.followup, r.next].filter(Boolean).join(' · ')));
          preview.append(item);
        });
        return;
      }
      heading('At a glance');
      line('Milestones with review dates in range · ' + due.filter(g => g.stage === 'Complete').length +
        ' of ' + due.length + ' currently complete');
      line('Assigned · ' + counts('Assigned') + ' · Unreturned · ' + counts('Unreturned') +
        ' · Reviewer comments · ' + (rows.length - work.length));
      if (format === 'summary') {
        line('Attempts · ' + attempts.length + ' · Needs revision · ' + counts('Needs revision') +
          ' · Reviewed · ' + counts('Reviewed'));
        if (activities.length) line('Individual activities in the current week within these dates · ' + activities.length);
        line('Each attempt counts separately. An unreturned sample is missing work.');
        heading('Discuss together');
        line('What felt easier this time? Choose one example and agree on the next step.');
        return;
      }
      line('Attempts · ' + attempts.length + ' · Unscored · ' + attempts.filter(r => r.score === null).length +
        ' · Scored zero · ' + attempts.filter(r => r.score === 0).length +
        ' · Above zero · ' + attempts.filter(r => r.score > 0).length);
      line('Attempted · ' + counts('Attempted') + ' · Needs revision · ' + counts('Needs revision') +
        ' · Reviewed · ' + counts('Reviewed'));
      if (selectedTasks.length) {
        heading('Selected activities and resources · Current working week');
        selectedTasks.forEach(line);
      }
      if (due.length || rows.length) {
        heading('Goals and evidence by work date');
        line('Stages reflect the saved plan today. Each attempt is shown separately.');
      }
      goals.forEach((goal, index) => {
        const history = rows.filter(row => row.i === index);
        if (!inside(goal.target) && !history.length) return;
        heading(goal.task);
        line(inside(goal.target) ? 'Review · ' + goal.target + ' · ' + goal.stage : 'Review date outside this range');
        if (!history.length) line('No work recorded in this range.');
        for (const {record} of history) {
          const item = node('article');
          const mark = record.kind === 'Reviewer comment' || ['Assigned', 'Unreturned'].includes(record.status) ?
            '' : record.score === null ? 'Unscored' : record.score + '%';
          item.append(node('p', [record.date, record.ref, record.kind, record.status, mark].filter(Boolean).join(' · ')));
          if (get('feedback').checked && record.feedback) item.append(node('p', 'Feedback · ' + record.feedback));
          preview.append(item);
        }
      });
      heading('Selected next steps');
      if (selectedSteps.length) selectedSteps.forEach(line);
      else line('No next steps selected for this copy.');
    }
    get('extras').oninput = event => {
      if (event.target.type === 'text') draw();
    };
    get('extras').onchange = event => {
      if (event.target === get('format')) clearChoices();
      if (event.target.type !== 'text') draw();
    };
    draw();
    message.focus();
  });

  get('save').onclick = () => {
    if (busy || get('save').disabled || !get('checked').checked) return;
    const lines = [...preview.querySelectorAll('h4,p')].map(item =>
      (item.tagName === 'H4' ? '\n' : '') + item.textContent);
    download('family-progress.txt', lines.join('\n').trim());
  };
  get('print').onclick = () => {
    if (busy || get('print').hidden || get('print').disabled || !get('checked').checked) return;
    const copy = preview.cloneNode(true);
    copy.id = 'report-printout';
    document.body.append(copy);
    document.body.classList.add('print-report');
    try { window.print(); }
    finally {
      copy.remove();
      document.body.classList.remove('print-report');
    }
  };
  return {reset};
})();

// Only the reviewed projection can leave the planner. Identifiers are random,
// stable across corrections and never derived from names, dates or list positions.
const adultTransfer = (() => {
  const get = id => el('transfer-' + id);
  const panel = el('adult-transfer'), options = get('options'), message = get('message');
  const from = get('from'), through = get('through'), check = get('check'), save = get('save');
  function invalidate() {
    save.disabled = check.disabled = true;
    check.checked = false;
    get('preview').replaceChildren();
    get('exact').open = false;
    get('file').textContent = get('state').textContent = '';
  }
  function clear() {
    invalidate();
    message.textContent = '';
    get('results').hidden = true;
    options.replaceChildren();
    options.oninput = save.onclick = null;
  }
  function reset(person, period) {
    clear();
    panel.open = false;
    panel.hidden = !!window.LampNative || !person;
    get('context').textContent = person ? person.name + ' · ' +
      (period.period ? 'Teaching year starting ' + period.period : 'Current teaching period') : '';
    from.value = earlierPeriod || plan.week?.start || workDay(6);
    through.value = dateOffset(from.value, 6);
  }
  get('clear').onclick = () => { clear(); from.focus(); };
  from.oninput = through.oninput = clear;
  check.onchange = () => { save.disabled = !check.checked || check.disabled; };

  submit('transfer-form', () => {
    clear();
    if (busy || panel.hidden) return;
    const start = from.value, end = through.value;
    const person = plan.people[selected], period = learningPeriod(), goals = period.goals || [];
    const inside = value => start <= value && value <= end;
    if (start > end) {
      message.textContent = 'Check that the last date follows or matches the first.';
      return message.focus();
    }
    const activities = (earlierPeriod ? [] : plan.week?.tasks || [])
      .map(task => ({task, day:dateOffset(plan.week.start, task.day)}))
      .filter(({task, day}) => (!task.name || task.name === person.name) &&
        inside(day) && (!period.period || day >= period.period));
    const rows = workRows(goals).filter(({record}) => inside(record.date) && record.kind !== 'Reviewer comment');
    const entries = [];
    function choice(caption) {
      const label = node('label'), box = node('input'), fields = node('div');
      box.type = 'checkbox';
      label.className = 'check';
      label.append(box, node('span', caption));
      fields.hidden = true;
      options.append(label, fields);
      box.oninput = () => { fields.hidden = !box.checked; };
      return {box, fields};
    }
    function match(fields, title, items, empty) {
      const label = node('label', title), list = node('select');
      list.add(new Option(empty, ''));
      items.forEach((text, i) => list.add(new Option(text, String(i))));
      label.append(list);
      if (items.length) fields.append(label);
      return list;
    }
    if (activities.length) options.append(node('h4', 'Plans only · current working week'));
    const names = activities.map(({task, day}) => [day, task.name ? '' : 'Shared', task.task].filter(Boolean).join(' · '));
    activities.forEach(({task, day}, index) => {
      const {box, fields} = choice(names[index]);
      const goal = match(fields, 'Goal for this learner', goals.map(g => g.task), 'No saved goal');
      entries.push({box, read:link => ({
        id:link(task), activityId:link(task), type:'plan', title:task.task.trim(),
        goal:goals[goal.value]?.task || '', plannedDate:day, date:'', areas:[], resources:task.material.trim(),
        activity:'', observation:'', source:'Weekly planner', checkedDate:''
      })});
    });
    if (rows.length) options.append(node('h4', 'Saved attempts · review each before including it'));
    let missing = 0;
    for (const {goal, record:r} of rows) {
      if (['Assigned', 'Unreturned'].includes(r.status)) { missing++; continue; }
      const mark = r.score === null ? 'No mark recorded' : r.score + '%';
      const {box, fields} = choice([r.date, r.ref, goal.task, r.kind, r.status, mark].join(' · '));
      const task = match(fields, 'Related plan for this copy', names, 'Use the milestone only');
      let checked;
      if (r.kind === 'Kolibri') {
        const label = node('label', 'Last checked against the Kolibri coach report');
        checked = node('input');
        checked.type = 'date';
        checked.min = r.date;
        checked.max = workDay();
        label.append(checked);
        fields.append(label, node('p', 'Manual results may be stale. If uncertain, leave this attempt out.'));
      }
      entries.push({box, read:link => {
        if (checked && (!checked.value || !checked.validity.valid))
          throw Error('Enter the confirmed Kolibri check date between the attempt and today, or deselect the attempt.');
        const related = activities[task.value];
        return {
          id:link(r), activityId:link(related?.task || goal), type:'actual', title:r.ref,
          goal:goal.task, plannedDate:related?.day || '', date:r.date, areas:[],
          resources:related?.task.material.trim() || '',
          activity:[related?.task.task.trim(), r.ref, r.status, mark].filter(Boolean).join(' · '),
          observation:r.feedback, source:r.kind, checkedDate:checked?.value || ''
        };
      }});
    }
    message.textContent = entries.length + ' choices. ' + missing + ' assigned or unreturned items excluded. ' +
      (rows.some(row => row.record.kind === 'Kolibri') ? 'Check digital results separately.' : digitalEvidence());
    message.focus();
    if (!entries.length) return;
    get('results').hidden = false;
    const proposed = new Map();
    let pending;
    function link(source) {
      if (source.evidenceId) return source.evidenceId;
      if (!proposed.has(source)) proposed.set(source, Array.from(crypto.getRandomValues(new Uint8Array(12)),
        n => n.toString(16).padStart(2, '0')).join(''));
      pending.set(source, proposed.get(source));
      return proposed.get(source);
    }
    function project() {
      pending = new Map();
      const chosen = entries.filter(entry => entry.box.checked);
      if (!chosen.length || chosen.length > 200) throw Error('Choose 1 to 200 items for one learner.');
      const records = chosen.map(entry => entry.read(link));
      if (records.some(row => row.resources.length > 240))
        throw Error('Shorten the material list for a selected activity to 240 characters or leave it out.');
      return {schema:'lamp-adult-evidence-v1', learnerId:link(person), learner:person.name, records};
    }
    function draw() {
      invalidate();
      try {
        const data = project(), json = JSON.stringify(data);
        if (new TextEncoder().encode(json).length > 1024 * 1024)
          throw Error('Choose fewer items to keep the file within 1 MiB.');
        get('state').textContent = data.learner + ' · ' + data.records.length + ' selected';
        for (const r of data.records) {
          const item = node('article');
          item.append(node('h4', r.title + ' · ' + r.source));
          for (const [title,value] of [['Goal',r.goal],['Planned',r.plannedDate],['Work date',r.date],
            ['Checked',r.checkedDate],['Materials',r.resources],['Activity',r.activity],['Feedback',r.observation]])
            if (value) item.append(node('p', title + ' · ' + value));
          get('preview').append(item);
        }
        get('file').textContent = json;
        check.disabled = false;
      } catch (error) {
        get('state').textContent = error.message;
      }
    }
    options.oninput = draw;
    draw();
    save.onclick = () => {
      if (busy || save.disabled || !check.checked || person !== plan.people[selected] || period !== learningPeriod()) return;
      const copy = get('file').textContent;
      try {
        if (from.value !== start || through.value !== end || JSON.stringify(project()) !== copy) return clear();
      } catch { return draw(); }
      function finish() {
        clear();
        panel.open = true;
        download('adult-evidence.json', copy);
        message.textContent = 'Download requested. Check the saved file before closing the planner.';
        message.focus();
      }
      if (!pending.size) return finish();
      if (marking || el('work-entry').dataset.dirty || (goals.length && editedMilestones())) {
        message.textContent = 'Finish the current review and save any work or milestone edits before transferring.';
        return message.focus();
      }
      update((draft, target) => {
        function attach(source, item) {
          if (pending.has(source)) item.evidenceId = pending.get(source);
        }
        attach(person, target);
        const saved = learningPeriod(target).goals;
        goals.forEach((goal, i) => {
          attach(goal, saved[i]);
          goal.records?.forEach((record, j) => attach(record, saved[i].records[j]));
        });
        plan.week?.tasks.forEach((task, i) => attach(task, draft.week.tasks[i]));
      }, selected, finish);
    };
  });
  return {reset};
})();

// Moving focus must not save a draft, switch learners or change the teaching year.
function shortcuts(person, goals) {
  const picker = el('jump-to');
  el('planner-jump').hidden = !person;
  picker.replaceChildren();
  el('jump-context').textContent = '';
  if (!person) return;
  const period = learningPeriod(person).period;
  el('jump-context').textContent = 'Jump to · ' + person.name +
    (period ? ' · ' + (earlierPeriod ? 'Earlier ' : 'Current ') + period : '');
  function add(title, id) {
    picker.add(new Option(title, id));
  }
  add('Learning plan and progress', 'learning');
  add('Plan my week', 'week-panel');
  add('Choose a profile', 'people');
  if (!el('paperwork').hidden) add('Paperwork preferences', 'paperwork');
  add('Provider library', 'provider-library');
  if (!el('period-report').hidden) add('Dated progress report', 'period-report');
  if (!el('adult-transfer').hidden) add('Transfer to offline evidence', 'adult-transfer');
  if (period) add('Change teaching year', 'period-view');
  if (!earlierPeriod) {
    add('Plan a term', 'term-plan');
    if (goals.length < milestoneLimit) add('Add a milestone', 'task');
    if (goals.length) add('Start a new teaching year', 'period-start');
  }
  if (!goals.length) return;
  add('Record work', 'work-ref');
  if (goals.some(g => g.records?.some(r => r.kind !== 'Reviewer comment' && r.status !== 'Reviewed')))
    add('Review outstanding work', 'marking');
  if (!earlierPeriod && goals.some(g => g.records?.some(r => r.kind !== 'Reviewer comment')))
    add('Review the week and choose practice', 'practice-review');
  add('Compare with Kolibri', 'coach-check');
  if (goals.some(g => g.records?.length)) {
    add('Review saved work', 'work-history-title');
    add('Prepare a private copy', 'work-recipient');
  }
  add('Progress report', 'progress-export');
  goals.forEach((goal, i) => add('Milestone ' + (i + 1) + ' · ' + goal.task, 'goal-task-' + i));
}

submit('planner-jump', () => {
  const target = el(el('jump-to').value);
  if (!target || busy) return;
  for (let item = target; item; item = item.parentElement) {
    if (item.tagName === 'DETAILS') item.open = true;
  }
  if (target.id === 'people') target.querySelector('[aria-current]').focus();
  else if (target.tagName === 'DETAILS') target.querySelector('summary').focus();
  else target.focus();
});
el('jump-back').onclick = () => el('jump-to').focus();

function refreshWeekViews(person, period) {
  // A changed week invalidates dated previews, even if the learner stays the same.
  datedReport.reset(person, period);
  adultTransfer.reset(person, period);
  shortcuts(person, period?.goals || []);
}

function showGoals(person) {
  showPeriod(person);
  previewTerm();
  learningWeek.currentMilestones(earlierPeriod ? null : person);
  const period = learningPeriod(person);
  const goals = period?.goals || [];
  refreshWeekViews(person, period);
  showPortfolio(goals);
  const pending = goals.filter(g => g.stage !== 'Complete').sort((a, b) => a.target.localeCompare(b.target));
  const summary = !goals.length ? 'No milestones recorded.' :
    (goals.length - pending.length) + ' of ' + goals.length + ' complete. ' +
    (pending.length ? 'Next review on ' + pending[0].target + ' · ' + pending[0].task : 'Choose the next goal together.');
  el('progress-note').textContent = summary;
  const today = workDay();
  const overdue = pending.filter(goal => goal.target < today).length;
  const due = pending.filter(goal => goal.target === today).length;
  el('progress-review').hidden = !overdue && !due;
  el('progress-review').textContent = [overdue && countLabel(overdue, 'overdue review'),
    due && countLabel(due, 'review') + ' due today'].filter(Boolean).join(' · ');
  if (overdue || due) {
    const index = goals.indexOf(pending[0]);
    el('progress-review').append(' ', button('Open earliest review', () => el('goal-stage-' + index).focus()));
  }
  el('progress-export').disabled = !goals.length;
  el('progress-export').onclick = () => download('family-progress.txt', [
    'Learning plan · ' + person.name, ...(period.period ? ['Teaching year starting ' + period.period] : []),
    'Saved on ' + new Date().toLocaleDateString(), summary, '',
    ...Array.from(learningWeek.goalsByTerm.keys(), title => {
      const project = goals.filter(g => g.task.startsWith(title + ' · Week '));
      const complete = project.filter(g => g.stage === 'Complete').length;
      return project.length ? title + ' · ' + complete + ' of ' + project.length + ' complete' : '';
    }).filter(Boolean), '',
    ...goals.map(g => [g.target, g.stage, g.task].join(' · '))
  ].join('\n'));
  el('milestones').replaceChildren();
  goals.forEach((goal, i) => {
    const form = node('form');
    form.autocomplete = 'off';
    const task = node('input'), target = node('input'), stage = node('select');
    task.required = target.required = true;
    task.maxLength = 120;
    target.type = 'date';
    target.max = '9999-12-31';
    for (const name of ['Planned', 'Practising', 'Complete']) stage.append(node('option', name));
    for (const [label, field, key] of [['Milestone', task, 'task'], ['Review date', target, 'target'], ['Progress', stage, 'stage']]) {
      field.id = 'goal-' + key + '-' + i;
      field.value = goal[key];
      const caption = node('label', label + ' ' + (i + 1));
      caption.htmlFor = field.id;
      form.append(caption, field);
    }
    form.append(node('button', 'Save milestone'), button('Remove milestone', () => {
      if (confirm('Remove this milestone and all its saved work records from this teaching period?')) {
        update((_, p) => learningPeriod(p).goals.splice(i, 1), selected, () => el(earlierPeriod ? 'period-view' : 'task').focus());
      }
    }));
    form.onsubmit = event => {
      event.preventDefault();
      update((_, p) => {
        Object.assign(learningPeriod(p).goals[i], {task: task.value, target: target.value, stage: stage.value});
      }, selected, () => el(stage.id).focus(), {savingMilestone: i});
    };
    for (const action of form.querySelectorAll('button')) action.setAttribute('aria-describedby', task.id);
    el('milestones').append(form);
  });
}

function render({controlsOnly = false} = {}) {
  const person = plan.people[selected];
  if (!controlsOnly) {
    paperwork.render();
    providerLibrary.render();
    learningWeek.render();
    showGoals(person);
  }
  selectControls();
  el('pair-option').hidden = !person?.devices.some(d => !enrolled(d));
  el('dns-note').textContent = '';
  el('people').replaceChildren();
  plan.people.forEach((p, i) => {
    const pick = button(p.name, () => {
      if (busy || siteBusy || weekBusy || !canLeaveLearning({switching: 'select this profile'})) return;
      activeMac = p.devices.find(enrolled)?.mac;
      el('pair-both').checked = false;
      earlierPeriod = '';
      selected = i;
      el('add-device').reset();
      el('assign').open = false;
      el('add-pause').reset();
      el('add-goal').reset();
      el('learning').open = el('portfolio').open = false;
      resetTerm();
      resetCoverage();
      render();
      el('heading').focus();
    });
    if (selected === i) pick.setAttribute('aria-current', 'true');
    pick.append(node('span', countLabel(p.devices.length, 'device') + ' · ' + countLabel(p.pauses.length, 'pause')));
    el('people').append(pick);
  });
  el('library').replaceChildren();
  el('choices').replaceChildren();
  el('scope-options').replaceChildren();
  for (const [id, name] of Object.entries(managedLists)) {
    el(id).checked = !!person?.[id] || inherited(id);
    el(id).disabled = inherited(id);
    scopeChoice(name, inherited(id), p => !!p[id], (draft, all) => {
      draft.household = (draft.household || []).filter(key => key !== id);
      if (all) draft.household.push(id);
      if (!draft.household.length) delete draft.household;
    });
  }
  plan.lists.forEach((g, i) => {
    const open = button(g.name, () => edit(i));
    const count = plan.people.filter(p => g.all || p.lists.includes(g.name)).length;
    if (g.kind === 'block') scopeChoice('Custom · ' + g.name, !!g.all, p => p.lists.includes(g.name), (draft, all) => {
      if (all) draft.lists[i].all = true;
      else delete draft.lists[i].all;
    });
    open.append(node('span', g.kind + ' · ' + countLabel(g.sites.length, 'domain') + ' · ' + countLabel(count, 'profile')));
    el('library').append(open);
    if (!person) return;
    const label = node('label', '');
    label.className = 'check';
    const check = document.createElement('input');
    check.type = 'checkbox';
    check.checked = !!g.all || person.lists.includes(g.name);
    check.disabled = !!g.all;
    check.onchange = async () => {
      const activate = check.checked;
      check.disabled = true;
      await update((_, p) => {
        p.lists = activate ? [...p.lists, g.name] : p.lists.filter(n => n !== g.name);
      }, selected, () => el('choices').querySelectorAll('input')[i].focus());
      if (check.isConnected) {
        check.checked = !activate;
        check.disabled = false;
      }
    };
    label.append(check, (g.kind === 'block' ? 'Block' : 'Allow') + ' · ' + g.name);
    el('choices').append(label);
  });
  if (!plan.lists.length) el('choices').append(button('+ Create a shared list', () => edit(-1)));
  el('empty').hidden = el('profile-hint').hidden = !!person;
  el('profile').hidden = !person;
  renderDevices(person);
  showWeekly();
  showSites();
  showTimeRequests();
  scheduleRefresh();
  if (!person) return;
  el('pauses').replaceChildren();
  person.pauses.forEach((s, i) => {
    addRow('pauses', s.start + ' – ' + s.end, el('days').querySelector('[value=' + s.days + ']').textContent +
      (s.end < s.start ? ' · ends next day' : ''), () => update((_, p) => p.pauses.splice(i, 1)));
  });
  if (!person.pauses.length) el('pauses').textContent = 'No pauses scheduled.';
  checkPlan();
}

function download(name, contents) {
  if (window.LampNative) return LampNative.save(name, contents);
  const link = document.createElement('a');
  const type = name.endsWith('.json') ? 'application/json' : 'text/plain';
  link.href = URL.createObjectURL(new Blob([name === 'adult-evidence.json' ? contents : contents + '\n'], {type}));
  link.download = name;
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 30000);
}
function clearPreview() {
  revision++;
  el('files').replaceChildren();
  el('verdict').textContent = 'Choose Check to update the result and files.';
}
async function checkPlan() {
  clearPreview();
  const id = revision;
  try {
    const data = await api('preview', {person: selected, day: el('day').value,
      time: el('at').value, site: el('site').value});
    if (revision !== id || !key) return;
    el('verdict').textContent = data.result;
    const names = {router: 'OpenWrt draft', allow: 'Allowed domains', block: 'Blocked domains'};
    for (const [type, text] of Object.entries(data.exports)) {
      if (!text) continue;
      el('files').append(node('pre', text), button('Download ' + names[type],
        () => download('family-' + type + '.txt', text)));
    }
    if (!el('files').childElementCount) {
      el('files').textContent = 'Assign a list, or add a device and a pause to generate a draft.';
    }
  } catch (error) {
    if (key && revision === id) el('verdict').textContent = error.message;
  }
}
el('test').oninput = clearPreview;
submit('test', checkPlan);
el('logout').onclick = () => {
  api('logout').catch(() => {});
  lock();
};
window.addEventListener('pagehide', () => { if (key) lock(); });
async function openPlanner() {
  if (!key) return;
  const data = await api('open');
  key = data.key;
  plan = data.plan;
  setupCoachLinks(data.desktop);
  paperwork.setup(data.paperwork, data.worksheets);
  pairings = data.pairings || {weekly: [data.weekly].filter(Boolean), sites: [data.sites].filter(Boolean)};
  el('nextdns-option').open = data.nextdns;
  el('nextdns-option').hidden = Boolean(window.LampNative);
  leases = data.leases;
  el('locked').hidden = true;
  el('logout').hidden = el('workspace').hidden = false;
  setTimeout(() => { if (key) lock(); }, 3600000);
  render();
}
openPlanner().catch(() => { if (key) lock(); });

// A trial is separate from the saved plan. The router owns the timeout.
let poll, confirmation, trialTag, live = false;
const trialMessage = text => { if (key) el('trial-status').textContent = text; };
const trialRequest = (action, data) => api('trial/' + action, data);

function waiting(state) {
  for (const id of ['verify', 'begin', 'end-test']) el(id).disabled = state;
  if (!el('consent').checked || !confirmation) el('begin').disabled = true;
}

async function prepareTest(device) {
  if (busy) return;
  live = false;
  confirmation = trialTag = '';
  el('trial-device').textContent = device.name + ' · ' + device.mac;
  el('trial-line').value = '';
  el('consent').checked = false;
  el('pair').hidden = el('confirm-test').hidden = el('running').hidden = true;
  el('end-test').textContent = 'Cancel setup';
  el('copy-line').textContent = 'Copy full line';
  el('timer').textContent = '';
  trialMessage('Checking this assignment against the router…');
  waiting(true);
  el('trial').showModal();
  try {
    const data = await trialRequest('prepare', {mac: device.mac});
    if (!key) return;
    const d = data.device;
    trialTag = data.tag;
    el('trial-device').textContent = [d.profile, d.name, d.mac, d.ip].join(' · ');
    el('trial-line').value = data.line;
    el('deadline').textContent = 'Start by ' + new Date(data.deadline * 1000).toLocaleTimeString() +
      '. Remove flask-lamp-test-' + trialTag + ' from OpenWrt after the test.';
    el('pair').hidden = false;
    trialMessage('No traffic changes until you verify and confirm.');
  } catch (error) {
    trialMessage(error.message);
  } finally {
    if (key) waiting(false);
  }
}

el('copy-line').onclick = async () => {
  try {
    await navigator.clipboard.writeText(el('trial-line').value);
    el('copy-line').textContent = 'Copied';
  } catch {
    el('trial-line').select();
    trialMessage('Use your browser’s Copy command to copy the selected line.');
  }
};
el('verify').onclick = async () => {
  waiting(true);
  trialMessage('Checking the key and rule without applying it…');
  try {
    const result = await trialRequest('check');
    if (!key) return;
    confirmation = result.confirmation;
    el('pair').hidden = true;
    el('confirm-test').hidden = false;
    el('consent').focus();
    trialMessage('Verified. No pause has started.');
  } catch (error) {
    trialMessage(error.message);
  } finally {
    if (key) waiting(false);
  }
};
el('consent').onchange = () => { el('begin').disabled = !el('consent').checked || !confirmation; };

async function monitorTest(report) {
  if (!key || !live) return;
  if (report.expired) {
    el('timer').textContent = 'The router timer expired.';
    return closeTest();
  }
  const seconds = report.seconds;
  el('timer').textContent = Math.floor(seconds / 60) + ':' + String(seconds % 60).padStart(2, '0') +
    ' remaining · ' + countLabel(report.packets, 'rejected packet');
  trialMessage('Pause confirmed by OpenWrt. Updated ' + new Date().toLocaleTimeString() + '.');
  poll = setTimeout(async () => {
    try {
      const state = await trialRequest('status');
      if (live && key) monitorTest(state);
    } catch {
      if (key && live) {
        el('timer').textContent = 'Lost contact with OpenWrt. Attempting to resume.';
        await closeTest();
      }
    }
  }, Math.min(5000, (seconds + 1) * 1000));
}

el('begin').onclick = async () => {
  if (!confirmation || !el('consent').checked) return;
  waiting(true);
  trialMessage('Rechecking the lease and starting the trial…');
  const grant = confirmation;
  confirmation = '';
  try {
    const report = await trialRequest('start', {confirmation: grant});
    if (!key) return;
    live = true;
    el('confirm-test').hidden = true;
    el('running').hidden = false;
    el('end-test').textContent = 'Resume now';
    monitorTest(report);
  } catch (error) {
    if (!key) return;
    el('confirm-test').hidden = true;
    el('end-test').textContent = 'Stop and close';
    trialMessage(error.message);
  } finally {
    if (key) waiting(false);
  }
};

async function closeTest() {
  const wasLive = live;
  live = false;
  clearTimeout(poll);
  waiting(true);
  try {
    if (trialTag) await trialRequest('close');
    if (!key) return;
    el('trial').close();
    el('trial-line').value = '';
    if (trialTag) deviceStatus((wasLive ? 'Trial removed. Check internet access. ' : '') +
      'Remove flask-lamp-test-' + trialTag + ' from OpenWrt if you added it.');
  } catch (error) {
    trialMessage(error.message + ' If a pause started, it expires within ten minutes. Retry removal.');
    if (key) el('end-test').disabled = false;
  }
}
el('trial').oncancel = event => {
  event.preventDefault();
  if (!el('end-test').disabled) closeTest();
};
el('end-test').onclick = closeTest;

const hoursText = pauses => pauses.map(p => {
  const days = {daily: 'Every day', weekdays: 'Weekdays', weekends: 'Weekends'}[p.days];
  return days + ' ' + p.start + ' – ' + p.end + (p.end < p.start ? ' next day' : '');
}).join(' · ');

let familyTag, familyPrevious, appSignature, familyEdited = false;
const presets = {bedtime: ['daily', '20:30', '07:00'], school: ['weekdays', '09:00', '15:00']};

function showFamily(reset = false) {
  const {family, activity, remaining, tag, zone, enabled, timer} = weekly;
  el('activity').hidden = !enabled;
  const fresh = activity && Date.now() / 1000 - activity.seen < 2700;
  const ready = activity?.minutes != null;
  el('last-sync').textContent = activity ? (fresh ? 'Updated ' : 'Last report · stale · ') +
    new Date(activity.seen * 1000).toLocaleString(undefined, {timeZone: zone}) : 'No report yet';
  const limit = family?.daily || 0;
  el('daily-summary').textContent = (ready ? activity.minutes + ' min of screen time today' : 'Screen time unavailable') +
    (limit ? ' · ' + limit + ' min daily limit' : ' · No daily limit') +
    (remaining == null ? '' : ' · ' + remaining + ' min left' + (remaining <= 10 ? ' · Low time' : ''));
  el('daily-progress').hidden = !limit || !ready;
  el('daily-progress').max = limit || 1;
  el('daily-progress').value = activity?.minutes || 0;
  const hours = [family?.bedtime && 'Bedtime · ' + hoursText([family.bedtime]),
    family?.school && 'School · ' + hoursText([family.school])].filter(Boolean);
  if (!ready) hours.push('To share usage, open Screen time settings in My Lamp.');
  el('activity-note').textContent = hours.join(' · ');
  el('family-zone').textContent = weekly.device.name + ' · Router time · ' + zone;
  el('family-save').disabled = !enabled || !timer;
  if (familyTag !== tag || reset || (!familyEdited && JSON.stringify(familyPrevious) !== JSON.stringify(family || null))) {
    if (familyTag !== tag) el('family-details').open = false;
    familyTag = tag;
    familyPrevious = family || null;
    familyEdited = false;
    appSignature = '';
    el('family-result').textContent = '';
    el('daily').value = limit;
    for (const [name, defaults] of Object.entries(presets)) {
      el(name).checked = !!family?.[name];
      ['days', 'start', 'end'].forEach((field, i) => {
        el(name + '-' + field).value = family?.[name]?.[field] || defaults[i];
      });
    }
  }
  const managed = fresh && ready && activity.managed;
  el('app-note').textContent = managed ?
    'Select apps to suspend on this managed device. Changes take effect when My Lamp syncs. Internet extensions do not lift app restrictions.' :
    'App suspension requires a managed Android device and a recent shared report. On a personal phone, use Android’s Digital Wellbeing app timers.';
  const list = el('app-choices');
  const signature = JSON.stringify([!!managed, activity?.apps, activity?.suspended, family?.blocked_apps]);
  if (appSignature === signature) return;
  const selectedApps = familyEdited ? Array.from(list.querySelectorAll(':checked'), i => i.value) : family?.blocked_apps || [];
  const focused = list.contains(document.activeElement) && document.activeElement.value;
  appSignature = signature;
  list.replaceChildren();
  const apps = new Map((activity?.apps || []).map(app => [app.id, app]));
  for (const id of new Set([...apps.keys(), ...selectedApps, ...(family?.blocked_apps || [])])) {
    const app = apps.get(id);
    const requested = family?.blocked_apps.includes(id);
    const actual = activity?.suspended.includes(id);
    const status = actual ? (requested ? 'Suspended at last sync' : 'Release pending') :
      requested ? 'Suspension not confirmed' : '';
    const label = node('label', '');
    label.className = 'check';
    const input = document.createElement('input');
    input.type = 'checkbox';
    input.value = id;
    input.checked = selectedApps.includes(id);
    if (!managed || !app) {
      input.disabled = !input.checked;
      input.onchange = () => { if (!input.checked) input.disabled = true; };
    }
    label.append(input, node('span', [app && app.label, id, app && app.minutes + ' min', status].filter(Boolean).join(' · ')));
    list.append(label);
    if (focused === id) input.focus({preventScroll: true});
  }
}

el('family-form').oninput = () => { familyEdited = true; el('family-result').textContent = 'Unsaved edits'; };
el('family-reset').onclick = () => showFamily(true);
el('family-form').onsubmit = async event => {
  event.preventDefault();
  if (!weekly || weekBusy || busy || timeBusy || siteBusy || familyTag !== weekly.tag) return;
  const rules = {daily: Number(el('daily').value),
    blocked_apps: Array.from(el('app-choices').querySelectorAll(':checked'), i => i.value)};
  for (const name of Object.keys(presets)) {
    rules[name] = el(name).checked ? {days: el(name + '-days').value,
      start: el(name + '-start').value, end: el(name + '-end').value} : null;
  }
  if (!confirm('Apply these controls to ' + weekly.device.profile + ' · ' + weekly.device.name +
      '? Home internet could pause immediately.')) return;
  weekBusy = true;
  pollVersion++;
  const mac = weekly.device.mac;
  el('family-form').inert = true;
  try {
    const record = await api('weekly/family', {mac, tag: familyTag, rules, previous: familyPrevious});
    remember('weekly', mac, record);
    weekly = record;
    showFamily(true);
    showWeekly();
    showTimeRequests();
    el('family-result').textContent = ['released', 'paused'].includes(record.state) ?
      'Saved. App changes are confirmed on the next report.' : 'Saved. Check the router before relying on a pause.';
  } catch (error) {
    if (key) el('family-result').textContent = error.message;
  } finally {
    weekBusy = false;
    if (key) { el('family-form').inert = false; scheduleRefresh(); }
  }
};

function showWeekly() {
  el('live-week').hidden = !weekly;
  el('publish').replaceChildren();
  showMode();
  const person = plan.people[selected];
  const unpaired = person?.devices.filter(d => !paired('weekly', d.mac)) || [];
  if (unpaired.length) {
    el('publish').append(node('p', 'Pair a device for manual pauses or apply the draft hours.'));
    for (const device of unpaired) {
      el('publish').append(button('Pair for manual pauses · ' + device.name, () => reviewWeek(device, true)));
      if (person.pauses.length) {
        el('publish').append(button('Set schedule for ' + device.name, () => reviewWeek(device)));
      }
    }
  }
  if (!weekly) { familyTag = null; return; }
  const {device, enabled, pauses, zone, state, timer, checked, allow_until: until} = weekly;
  const now = Date.now() / 1000;
  const draft = plan.people.find(p => p.devices.some(d => d.mac === device.mac));
  const differs = !draft || draft.name !== device.profile ||
    draft.devices.find(d => d.mac === device.mac).name !== device.name || hoursText(draft.pauses) !== hoursText(pauses);
  el('live-device').textContent = [device.profile, device.name, device.mac, device.ip].join(' · ');
  showFamily();
  const manual = !pauses.length && !weekly.family?.bedtime && !weekly.family?.school && !weekly.family?.daily;
  el('live-title').textContent = manual ? 'Manual pauses' : 'Weekly schedule';
  el('live-hours').textContent = !pauses.length ? 'No weekly hours' : hoursText(pauses) + ' · ' + zone;
  let label = 'Disabled';
  let detail = '';
  if (enabled) {
    label = manual ? 'Ready to pause' : 'Following schedule';
    if (until > now) label = 'Allowed until ' + new Date(until * 1000).toLocaleTimeString(undefined,
      {timeZone: zone, hour: 'numeric', minute: '2-digit', timeZoneName: 'short'});
    if (state === 'paused') label = weekly.pause_until > now ? 'Manual pause' : 'Internet paused';
    if (state === 'paused' && !weekly.due) label = 'Waiting for release';
    if (state === 'released' && weekly.due) label = 'Waiting for router';
    if (weekly.next) {
      const when = new Date(weekly.next.at * 1000).toLocaleString(undefined, {
        timeZone: zone, weekday: 'short', month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit',
        timeZoneName: 'short'
      });
      detail = (weekly.next.pause ? 'Next pause' : 'Scheduled return') + ' · ' + when + '. ';
      if (weekly.pause_until > now && weekly.next.at > weekly.pause_until) {
        detail += 'Weekly hours continue the pause. ';
      }
    }
    if (!timer || state === 'skipped' || (state === 'paused' && now - checked > 65)) {
      label = manual ? 'Manual controls interrupted' : 'Schedule interrupted';
      detail = 'Check the server timer, router key and current lease. The last pause expires within 90 seconds. ';
    }
  }
  if (state === 'unknown') {
    label = enabled ? 'Router unconfirmed' : 'Disabled · release unconfirmed';
    detail = 'The last pause expires within 90 seconds. ';
  }
  if (checked) detail += 'Last router check ' + new Date(checked * 1000).toLocaleString(undefined,
    {timeZone: zone, timeZoneName: 'short'}) + '. ';
  if (differs) detail += 'Draft changes have not been applied.';
  el('week-state').textContent = label;
  el('live-report').textContent = detail;
  el('week-review').textContent = enabled ? 'Review changes' : 'Review and enable';
  el('week-review').hidden = enabled && manual && !differs;
  el('week-review').disabled = !draft;
  el('week-pause').hidden = !enabled || weekly.due || state !== 'released';
  el('week-pause').disabled = !timer;
  el('week-allow').textContent = manual ? 'Resume now' : 'Allow 30 minutes';
  el('week-allow').classList.toggle('primary', manual && weekly.due);
  el('week-disable').textContent = manual ? 'Disable controls' : 'Disable schedule';
  el('week-disable').hidden = !enabled;
  el('week-allow').hidden = !enabled || (manual && !weekly.due && state === 'released');
  el('week-allow').disabled = until > now && state === 'released';
  if (draft === person && differs) {
    el('publish').append(node('p', 'These changes are a draft. The live controls above are unchanged.'));
  }
}

function showTimeRequests() {
  if (!key || timeBusy) return;
  clearTimeout(expiryTimer);
  const now = Date.now();
  const requests = pairings.weekly.filter(r => r.time_request?.expires * 1000 > now);
  const result = el('time-result');
  el('time-requests').hidden = !requests.length && !result.textContent;
  if (requests.length) {
    const expires = Math.min(...requests.map(r => r.time_request.expires * 1000));
    expiryTimer = setTimeout(() => {
      if (!key || timeBusy) return;
      result.textContent = 'A request expired without a decision.';
      result.removeAttribute('data-failed');
      showTimeRequests();
    }, expires - now + 1);
  }
  // Keep the keyboard position stable across routine status polls.
  const signature = JSON.stringify(requests.map(r => [r.time_request.id, r.tag, r.device]));
  if (signature === requestKey) return;
  requestKey = signature;
  const list = el('time-list');
  const focused = list.contains(document.activeElement) && document.activeElement.id;
  list.replaceChildren();
  el('time-count').textContent = requests.length ? requests.length + ' pending' : 'None pending';
  for (const record of requests) {
    const {device, time_request: request} = record;
    const who = [device.profile, device.name, device.ip].join(' · ');
    const row = node('div', '');
    row.className = 'row';
    const text = node('span', who);
    const clock = seconds => new Date(seconds * 1000).toLocaleTimeString();
    text.append(node('small', 'Requested at ' + clock(request.created) + ' · Expires at ' + clock(request.expires)));
    row.append(text);
    for (const action of ['approve', 'decline']) {
      const label = action === 'approve' ? 'Approve 30 minutes' : 'Decline';
      const choice = button(label, () => decideTime(action, record, who));
      choice.id = action + '-' + request.id;
      choice.setAttribute('aria-label', label + ' for ' + who);
      if (action === 'approve') choice.className = 'primary';
      row.append(choice);
    }
    list.append(row);
  }
  if (focused) (el(focused) || result).focus();
}

function applyPairings(all) {
  pairings = all;
  weekly = paired('weekly', activeMac);
  sites = paired('sites', activeMac);
  showWeekly();
  showSites();
  showTimeRequests();
}

async function decideTime(action, record, who) {
  if (!key || timeBusy) return;
  const result = el('time-result');
  const {device: {mac}, tag, time_request: {id, expires}} = record;
  if (weekBusy || siteBusy || busy || expires * 1000 <= Date.now()) {
    result.textContent = expires * 1000 <= Date.now() ? 'This request expired.' : 'Finish the current change first.';
    result.focus();
    showTimeRequests();
    return;
  }
  timeBusy = true;
  pollVersion++;
  clearTimeout(expiryTimer);
  result.removeAttribute('data-failed');
  result.textContent = (action === 'approve' ? 'Approving extra time for ' : 'Declining the request from ') + who + '…';
  result.focus();
  el('time-list').setAttribute('aria-busy', 'true');
  for (const item of el('time-list').querySelectorAll('button')) item.disabled = true;
  for (const item of document.querySelectorAll('#control-picker,#live-week,#live-sites,.layout')) item.inert = true;
  try {
    const all = await api('time/' + action, {id, mac, tag});
    if (!key) return;
    result.textContent = (action === 'approve' ? 'Approved 30 minutes for ' : 'Declined the request from ') + who + '.';
    applyPairings(all);
  } catch (error) {
    if (!key) return;
    result.textContent = error.message;
    result.setAttribute('data-failed', '');
    queueMicrotask(refreshControls);
  } finally {
    timeBusy = false;
    if (key) {
      for (const item of document.querySelectorAll('#control-picker,#live-week,#live-sites,.layout')) item.inert = false;
      el('time-list').removeAttribute('aria-busy');
      for (const item of el('time-list').querySelectorAll('button')) item.disabled = false;
      showTimeRequests();
      scheduleRefresh();
    }
  }
}

function scheduleRefresh() {
  clearTimeout(siteTimer);
  if (pairings.weekly.length || pairings.sites.length) siteTimer = setTimeout(refreshControls, 15000);
}

async function refreshControls() {
  if (!key) return;
  if (timeBusy || weekBusy || siteBusy || busy) return scheduleRefresh();
  const version = ++pollVersion;
  try {
    const all = await api('pairings');
    if (!key || weekBusy || siteBusy || version !== pollVersion) return;
    applyPairings(all);
  } catch {
    if (!key || version !== pollVersion) return;
    el('week-state').textContent = el('sites-state').textContent = 'Status unavailable';
    el('week-pause').disabled = true;
    el('family-save').disabled = true;
    el('last-sync').textContent = 'Offline · status unavailable';
  } finally {
    if (key) scheduleRefresh();
  }
}

function weekWait(value) {
  weekBusy = value;
  for (const id of ['week-verify', 'week-cancel', 'week-enable']) el(id).disabled = value;
  if (!approval || !el('week-consent').checked) el('week-enable').disabled = true;
}

async function reviewWeek(device, manualOnly = false) {
  if (busy || weekBusy) return;
  proposed = approval = null;
  weekMac = device.mac;
  el('week-scope').textContent = '';
  el('week-device').textContent = device.name;
  el('week-feedback').textContent = 'Checking assignment and lease…';
  el('week-consent').checked = false;
  el('week-line').value = el('week-hours').textContent = '';
  el('week-copy').textContent = 'Copy full line';
  el('week-setup').hidden = el('week-approval').hidden = true;
  el('weekly').showModal();
  weekWait(true);
  try {
    proposed = await api('weekly/prepare', {mac: weekMac, manual_only: manualOnly, pair_both: el('pair-both').checked && !enrolled(device)});
    if (!key) return;
    const d = proposed.device;
    el('week-device').textContent = [d.profile, d.name, d.mac, d.ip].join(' · ');
    el('week-hours').textContent = hoursText(proposed.pauses) || 'Manual pauses only. No weekly hours.';
    el('week-verify').textContent = proposed.pauses.length ? 'Verify schedule' : 'Verify device';
    el('week-scope').textContent = scopeNote(proposed);
    el('week-pair').hidden = !proposed.line;
    el('week-line').value = proposed.line || '';
    el('week-setup').hidden = false;
    el('week-feedback').textContent = 'This review has not changed your network.';
  } catch (error) {
    if (key) el('week-feedback').textContent = error.message;
  } finally {
    if (key) weekWait(false);
  }
}

el('week-copy').onclick = async () => {
  try {
    await navigator.clipboard.writeText(el('week-line').value);
    el('week-copy').textContent = 'Copied';
  } catch {
    el('week-line').select();
    el('week-feedback').textContent = 'Copy the entire selected line.';
  }
};
el('week-verify').onclick = async () => {
  weekWait(true);
  try {
    const result = await api('weekly/verify', {mac: weekMac});
    if (!key) return;
    approval = result.token;
    el('week-zone').textContent = 'Router time zone · ' + result.zone +
      (result.starts_paused ? '. These hours would pause access now.' : '. These hours allow access now.') +
      (result.preserved_family ? ' Existing screen time, bedtime, school and app settings continue.' : '');
    el('week-setup').hidden = true;
    el('week-approval').hidden = false;
    el('week-enable').textContent = !proposed.pauses.length ? 'Enable manual pauses' :
      paired('weekly', weekMac)?.enabled ? 'Apply updated schedule' : 'Enable weekly schedule';
    el('week-feedback').textContent = 'Verified. Confirm within three minutes. Applying this review ends any manual pause or extra time.';
    el('week-consent').focus();
  } catch (error) {
    if (key) el('week-feedback').textContent = error.message;
  } finally {
    if (key) weekWait(false);
  }
};
el('week-consent').onchange = () => weekWait(false);

async function weekAction(action) {
  if (timeBusy || weekBusy || siteBusy) return;
  if (action === 'enable' && (!approval || !el('week-consent').checked)) return;
  weekWait(true);
  try {
    el('message').textContent = '';
    const mac = el('weekly').open ? weekMac : weekly.device.mac;
    const args = {mac, tag: paired('weekly', mac)?.tag};
    if (action === 'enable') args.token = approval;
    const result = await api('weekly/' + action, args);
    if (!key) return;
    el('pair-both').checked = false;
    if (action !== 'cancel') remember('weekly', mac, result);
    if (result?.disconnected) {
      deviceStatus((result.retained ? 'Disconnected. Keep the shared key for website filtering.' :
        'Disconnected. Remove ' + keyName('week', result) + ' from OpenWrt.') +
        (result.confirmed ? '' : ' Release unconfirmed. Any remaining pause expires within 90 seconds.'));
    } else if (action === 'cancel' && proposed?.line) {
      deviceStatus('If you added ' + keyName('week', proposed) + ', remove it from OpenWrt.');
    }
    proposed = approval = null;
    el('week-line').value = '';
    el('weekly').close();
    render({controlsOnly: true});
    if (action === 'pause' && weekly.state !== 'paused') {
      warn(Error('The router did not confirm this pause. Check the device and router before retrying.'));
    }
    if (action === 'pause' || action === 'allow') {
      const next = el('week-pause').hidden ? el('week-allow') : el('week-pause');
      if (!next.hidden && !next.disabled) next.focus();
    }
    if (action === 'enable') el('live-week').scrollIntoView({block: 'center'});
  } catch (error) {
    if (!key) return;
    if (el('weekly').open) el('week-feedback').textContent = error.message;
    else warn(error);
  } finally {
    if (key) weekWait(false);
  }
}
el('weekly').oncancel = event => { event.preventDefault(); weekAction('cancel'); };
el('week-cancel').onclick = () => weekAction('cancel');
el('week-enable').onclick = () => weekAction('enable');
el('week-review').onclick = () => reviewWeek(weekly.device);
el('week-pause').onclick = () => {
  if (weekBusy) return;
  const {name, ip} = weekly.device;
  const note = weekly.pauses.length ? ' This replaces extra time. Weekly hours still apply afterwards.' : '';
  if (confirm('Pause new IPv4 internet connections for ' + name + ' (' + ip + ') for 30 minutes?' + note)) {
    weekAction('pause');
  }
};
el('week-allow').onclick = () => weekAction('allow');
el('week-disable').onclick = () => weekAction('disable');
el('week-disconnect').onclick = () => {
  if (confirm('Stop manual and weekly pauses for this device and remove its key from this server?')) {
    weekAction('disconnect');
  }
};

let dnsReview, dnsWorking = false;
function dnsBusy(value) {
  dnsWorking = value;
  for (const name of ['close', 'verify', 'undo', 'publish', 'unlink', 'check']) {
    el('dns-' + name).disabled = value;
  }
  if (!el('dns-check').checked || !dnsReview?.token) el('dns-publish').disabled = true;
}

function dnsDetails(label, domains) {
  if (!domains.length) return;
  const group = node('details', '');
  group.append(node('summary', label + ' · ' + domains.length), node('pre', domains.join('\n')));
  el('dns-diff').append(group);
}

function displayDNS(data) {
  dnsReview = data;
  el('dns-title').textContent = (data.undo ? 'Restore lists for ' : 'Website filters for ') + data.owner;
  el('dns-target').textContent = data.profile ? data.name + ' · ' + data.profile :
    'New dedicated profile · ' + data.name;
  el('dns-diff').replaceChildren();
  for (const [kind, label] of [['allowlist', 'Allow'], ['denylist', 'Block']]) {
    const {add, remove} = data.changes[kind];
    el('dns-diff').append(node('h3', label + ' · ' + countLabel(data.counts[kind], 'domain')));
    dnsDetails('Add', add);
    dnsDetails('Remove', remove);
  }
  if (data.overlap.length) {
    el('dns-diff').append(node('p', 'Some rules overlap. Allows take priority over blocks, including subdomains.'));
    dnsDetails('Check exceptions', data.overlap);
  }
  el('dns-access').textContent = data.connected ?
    'Device names and addresses stay local. Publishing replaces both lists in this dedicated profile. Confirm within three minutes.' :
    'Local preview. To publish, restart the planner with --nextdns and enter the API key in your terminal.';
  el('dns-check').checked = false;
  el('dns-confirm').hidden = !data.token;
  el('dns-publish').textContent = data.undo ? 'Restore these lists' :
    data.profile ? 'Publish changes' : 'Create NextDNS profile';
  el('dns-status').textContent = data.changed ? '' : data.profile ?
    'The draft matches the last publication.' : 'Select a shared website list to get started.';
  el('dns-routing').hidden = !data.profile;
  el('dns-routing').open = false;
  el('dns-map').textContent = data.profile ? data.devices.map(mac =>
    '-profile ' + mac + '=' + data.profile).join('\n') || 'No devices assigned.' : '';
  el('dns-verify').hidden = !data.connected || !data.profile;
  el('dns-undo').hidden = data.undo || !data.canUndo;
  el('dns-unlink').hidden = !data.profile;
}

async function dnsAction(action) {
  if (dnsWorking || busy) return;
  if (action === 'publish' && (!dnsReview?.token || !el('dns-check').checked)) return;
  if (action === 'unlink' && !confirm('Forget this link and local history? The NextDNS profile and its rules will remain in your account.')) return;
  dnsBusy(true);
  const person = selected;
  try {
    if (action === 'review' || action === 'undo') {
      const data = await api('dns/' + action, {person});
      if (!key || selected !== person) return;
      displayDNS(data);
      if (!el('dns').open) el('dns').showModal();
    } else if (action === 'verify') {
      await api('dns/verify', {person});
      el('dns-status').textContent = 'NextDNS confirmed the last published lists.';
    } else if (action === 'publish') {
      el('dns-status').textContent = 'Publishing and reading back the saved lists…';
      el('dns-confirm').hidden = true;
      const result = await api('dns/publish', {token: dnsReview.token});
      displayDNS(await api('dns/review', {person}));
      el('dns-status').textContent = 'Verified on NextDNS · ' + result.profile + '. Device routing is unchanged.';
    } else if (action === 'unlink') {
      const {owner, profile} = dnsReview;
      await api('dns/unlink', {owner, profile});
      el('dns').close();
      el('dns-note').textContent = 'Local link removed. The remote profile is unchanged.';
    }
  } catch (error) {
    if (key && el('dns').open) el('dns-status').textContent = error.message;
    else warn(error);
  } finally {
    if (key) dnsBusy(false);
  }
}
for (const action of ['review', 'verify', 'publish', 'undo', 'unlink']) {
  el('dns-' + action).onclick = () => dnsAction(action);
}
el('dns-check').onchange = () => dnsBusy(false);
el('dns-close').onclick = () => el('dns').close();
el('dns').oncancel = event => { if (dnsWorking) event.preventDefault(); };
el('dns').onclose = () => { dnsReview = null; };

function showMode() {
  const modes = [];
  if (weekly?.enabled) modes.push(weekly.pauses.length ? 'Weekly schedule' : 'Manual pauses');
  if (sites?.enabled) modes.push('Website filter');
  const others = new Set([...pairings.weekly, ...pairings.sites]
    .filter(r => r.enabled && r.device.mac !== activeMac).map(r => r.device.mac));
  if (others.size) modes.push(countLabel(others.size, 'other device') + ' enabled');
  el('mode-badge').textContent = modes.length ? modes.join(' · ') : 'Drafts only';
}

const managedLists = {hagezi: 'HaGeZi NSFW', social: 'HaGeZi Social'};
const inherited = id => !!plan.household?.includes(id);
for (const id of Object.keys(managedLists)) {
  el(id).onchange = async event => {
    const box = event.target, enabled = box.checked;
    box.disabled = true;
    await update((_, person) => {
      if (enabled) person[id] = true;
      else delete person[id];
    });
    if (!key || !box.isConnected) return;
    box.checked = !!plan.people[selected]?.[id] || inherited(id);
    box.disabled = inherited(id);
    if (document.activeElement === document.body) box.focus();
  };
}

function scopeChoice(name, all, directlySelected, change) {
  const label = node('label', name);
  const select = document.createElement('select');
  select.add(new Option('Selected profiles', 'selected'));
  select.add(new Option('All managed profiles', 'all'));
  select.value = all ? 'all' : 'selected';
  const index = el('scope-options').childElementCount;
  select.onchange = async () => {
    const affected = plan.people.map(p => p.name + ' · ' +
      (p.devices.map(d => d.name).join(', ') || 'no devices') +
      (directlySelected(p) ? ' (also selected directly)' : ''));
    select.value = all ? 'all' : 'selected';
    if (busy || !confirm('Change ' + name + ' to ' + (all ? 'selected profiles' : 'all managed profiles') +
        '? Review these profiles and devices before changing the draft. Each device needs separate approval.\n' +
        affected.join('\n'))) return;
    await update(d => change(d, !all), selected, () => el('scope-options').querySelectorAll('select')[index].focus());
  };
  label.append(select);
  el('scope-options').append(label);
}

function effectiveLists(person) {
  const shared = [], direct = [];
  for (const [id, name] of Object.entries(managedLists)) {
    if (inherited(id)) shared.push(name);
    if (person[id]) direct.push(name);
  }
  for (const list of plan.lists) {
    if (list.all) shared.push(list.name);
    if (person.lists.includes(list.name)) direct.push(list.kind + ' · ' + list.name);
  }
  const view = el('effective');
  view.replaceChildren(node('strong', 'Draft for ' + person.name),
    node('p', 'Inherited · ' + (shared.join(', ') || 'None')),
    node('p', 'Direct · ' + (direct.join(', ') || 'None')));
  if (shared.length && plan.lists.some(g => g.kind === 'allow' && person.lists.includes(g.name))) {
    view.append(node('p', 'Check exceptions. Allowed domains can override a household block for this device.'));
  }
  for (const d of person.devices) {
    const control = paired('sites', d.mac);
    const state = control?.enabled && !control.changed ? 'Approved' :
      control?.enabled ? 'Pending review · previous approval retained' : 'Not applied';
    view.append(node('p', d.name + ' · ' + state));
  }
}

function showSites() {
  showMode();
  const choices = el('sites-choices'), person = plan.people[selected];
  choices.replaceChildren();
  el('live-sites').hidden = !sites;
  if (person) effectiveLists(person);
  const candidates = person?.devices.filter(d => !paired('sites', d.mac)) || [];
  if (person && (!person.devices.length || !person.hagezi && !person.social && !plan.household?.length && !plan.lists.some(g => g.kind === 'block' && (g.all || person.lists.includes(g.name))))) {
    choices.append(node('p', 'Assign a device and select a block list to get started.'));
  } else {
    for (const d of candidates) choices.append(button('Filter sites for ' + d.name, () => reviewSites(d)));
  }
  if (!sites) return;
  const {device, checked, enabled, state, timer, changed, count} = sites;
  const draft = plan.people.find(p => p.devices.some(d => d.mac === device.mac));
  const stale = !timer || Date.now() / 1000 - checked > 75;
  const verified = enabled && !stale && state === 'active';
  el('sites-state').textContent = verified ? 'Filter active' :
    state === 'disabled' ? 'Disabled' : enabled ? 'Filtering unconfirmed' : 'Removal unconfirmed';
  el('sites-device').textContent = [device.profile, device.name, device.mac, device.ip].join(' · ');
  const feeds = Object.keys(managedLists).filter(id => sites[id]).map(id => managedLists[id]);
  const approved = feeds.length ? feeds.join(' and ') + (count ? ' and ' + countLabel(count, 'custom block') : '') :
    countLabel(count, 'blocked domain');
  el('sites-report').textContent = approved + ' in the approved version. ' +
    (checked ? 'Last check ' + new Date(checked * 1000).toLocaleString() + '. ' : '') +
    (enabled && !verified ? 'Check the server timer, router and current Wi-Fi address. ' : '') +
    (changed ? 'Draft changes have not been applied.' : '');
  el('sites-review').textContent = enabled ? 'Review website changes' : 'Review and enable filter';
  el('sites-disable').hidden = !enabled;
  if (draft === person) choices.append(node('p', 'Review website changes for ' + device.name + ' above.'));
}

function siteWait(value) {
  siteBusy = value;
  for (const id of ['verify', 'enable', 'cancel', 'review', 'disable', 'disconnect']) {
    el('sites-' + id).disabled = value;
  }
  if (!siteToken || !el('sites-consent').checked || (siteProposal?.rules.exceptions?.length && !el('exception-consent').checked)) el('sites-enable').disabled = true;
}

async function reviewSites(device) {
  if (busy || siteBusy) return;
  siteMac = device.mac;
  siteToken = siteProposal = null;
  el('sites-scope').textContent = '';
  el('sites-feedback').textContent = 'Checking the current device address…';
  el('sites-target').textContent = device.name;
  el('sites-consent').checked = el('exception-consent').checked = false;
  el('exception-review').hidden = true;
  el('sites-setup').hidden = el('sites-approval').hidden = true;
  el('sites-rules').replaceChildren();
  el('sites-copy').textContent = 'Copy full line';
  el('sites').showModal();
  siteWait(true);
  try {
    siteProposal = await api('sites/prepare', {mac: siteMac, pair_both: el('pair-both').checked && !enrolled(device)});
    if (!key) return;
    const {device: d, line, rules} = siteProposal;
    el('sites-target').textContent = [d.profile, d.name, d.mac, d.ip].join(' · ');
    if (rules.hagezi) {
      const {count, version} = siteProposal.feed;
      el('sites-rules').append(node('p', 'HaGeZi NSFW · ' + count.toLocaleString() +
        ' domains · version ' + version + '. This device will follow automatic list updates.'));
    }
    if (rules.social) {
      const {count, version, refreshed} = siteProposal.social;
      el('sites-rules').append(node('p', 'HaGeZi Social · ' + count.toLocaleString() + ' domains · version ' + version +
        ' · last validated ' + new Date(refreshed * 1000).toLocaleString() +
        (Date.now() / 1000 - refreshed > 36000 ? ' · overdue. Check the refresh timer.' : ' · updates every eight hours.')));
    }
    if (rules.exceptions?.length) {
      el('exception-list').textContent = 'Potential household overrides for ' + d.name + ' · ' + rules.exceptions.join(', ');
      el('exception-review').hidden = false;
    }
    for (const [title, entries] of [['Custom blocks', rules.block], ['Exceptions', rules.allow]]) {
      const group = node('details', '');
      group.append(node('summary', title + ' · ' + countLabel(entries.length, 'domain')),
        node('pre', entries.join('\n') || 'None'));
      group.open = entries.length > 0 && entries.length < 8;
      el('sites-rules').append(group);
    }
    el('sites-line').value = line || '';
    el('sites-scope').textContent = scopeNote(siteProposal);
    el('sites-pair').hidden = !line;
    el('sites-setup').hidden = false;
    el('sites-feedback').textContent = 'Review includes only effective blocks and exceptions. No change yet.';
  } catch (error) {
    if (key) el('sites-feedback').textContent = error.message;
  } finally {
    if (key) siteWait(false);
  }
}

async function siteAction(action) {
  if (timeBusy || weekBusy || siteBusy || (action === 'enable' && (!siteToken || !el('sites-consent').checked))) return;
  siteWait(true);
  try {
    const mac = el('sites').open ? siteMac : sites.device.mac;
    const args = {mac, tag: paired('sites', mac)?.tag};
    if (action === 'enable') {
      args.token = siteToken;
      args.approve_exceptions = el('exception-consent').checked;
    }
    const result = await api('sites/' + action, args);
    if (!key) return;
    if (action === 'verify') {
      siteToken = result.token;
      el('sites-setup').hidden = true;
      el('sites-approval').hidden = false;
      el('sites-feedback').textContent = 'Verified. Confirm within three minutes.';
      el('sites-consent').focus();
      return;
    }
    el('pair-both').checked = false;
    if (action !== 'cancel') remember('sites', mac, result);
    const removed = result?.disconnected ? result : (action === 'cancel' && siteProposal?.line && siteProposal);
    if (removed) deviceStatus(removed.retained ? 'Disconnected. Keep the shared key for pause controls.' :
      'Remove ' + keyName('sites', removed) + ' from OpenWrt if you added it.');
    el('sites-line').value = '';
    el('sites').close();
    siteToken = siteProposal = null;
    render({controlsOnly: true});
    if (action === 'enable') el('live-sites').scrollIntoView({block: 'center'});
  } catch (error) {
    if (!key) return;
    if (el('sites').open) el('sites-feedback').textContent = error.message;
    else { warn(error); refreshControls(); }
  } finally {
    if (key) siteWait(false);
  }
}
el('sites-copy').onclick = async () => {
  try {
    await navigator.clipboard.writeText(el('sites-line').value);
    el('sites-copy').textContent = 'Copied';
  } catch {
    el('sites-line').select();
    el('sites-feedback').textContent = 'Copy the entire selected line.';
  }
};
el('sites').oncancel = event => { event.preventDefault(); siteAction('cancel'); };
el('exception-consent').onchange = el('sites-consent').onchange = () => siteWait(false);
el('sites-review').onclick = () => reviewSites(sites.device);
for (const action of ['verify', 'cancel', 'enable', 'disable']) {
  el('sites-' + action).onclick = () => siteAction(action);
}
el('sites-disconnect').onclick = () => {
  if (confirm('Stop filtering and remove the website key from this server?')) siteAction('disconnect');
};
