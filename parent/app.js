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

let key = location.hash.slice(1);
history.replaceState(null, '', '/');
let newDevices = new Set();
let sites, siteProposal, siteToken, siteTimer, siteBusy = false;
let weekly, proposed, approval, weekBusy = false, weekTimer;

let plan, leases, selected = 0, editing, busy = false, revision = 0;

function lock() {
  if (!el('workspace')) return;
  key = '';
  plan = leases = null;
  newDevices.clear();
  clearTimeout(poll);
  clearTimeout(siteTimer);
  sites = siteProposal = siteToken = null;
  el('sites').close();
  el('sites').remove();
  clearTimeout(weekTimer);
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
  return response.json();
}

function warn(error) {
  if (!key) return;
  const target = el('editor').open ? el('problem') : el('message');
  target.textContent = error.message;
  if (target.id === 'message') target.focus();
}

async function update(change, next = selected, done = () => {}) {
  if (busy) return;
  busy = true;
  const draft = structuredClone(plan);
  el('workspace').setAttribute('aria-busy', 'true');
  try {
    change(draft, draft.people[selected]);
    plan = await api('save', draft);
    if (next !== selected || plan.people.length !== el('people').childElementCount) {
      el('add-device').reset();
      el('assign').open = false;
      el('add-pause').reset();
    }
    selected = Math.max(0, Math.min(next, plan.people.length - 1));
    el('message').textContent = '';
    el('saved').textContent = 'Saved at ' + new Date().toLocaleTimeString();
    render();
    if (sites) refreshSites();
    done();
  } catch (error) {
    warn(error);
  } finally {
    busy = false;
    el('workspace')?.removeAttribute('aria-busy');
  }
}

function submit(id, handler) {
  el(id).onsubmit = event => {
    event.preventDefault();
    handler();
  };
}
submit('add-person', () => update(d => {
  d.people.push({name: el('person').value, devices: [], pauses: [], lists: []});
}, plan.people.length, () => {
  el('add-person').reset();
  el('heading').focus();
}));
el('rename').onclick = () => {
  const name = prompt('Profile name', plan.people[selected].name);
  if (name !== null) update((_, p) => { p.name = name; });
};
el('remove').onclick = () => {
  if (confirm('Remove this profile, its schedules and device assignments? Shared lists will stay.')) {
    update(d => d.people.splice(selected, 1));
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
    render();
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
    d.lists.splice(editing, 1, ...(item ? [item] : []));
    for (const p of d.people) {
      p.lists = item ? p.lists.map(n => n === old ? item.name : n) : p.lists.filter(n => n !== old);
    }
  }, selected, () => el('editor').close());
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
    test.disabled = Boolean(weekly?.enabled);
    row.insertBefore(test, row.lastChild);
  });
  if (!person.devices.length) el('devices').textContent = 'No devices assigned. You can still preview this profile.';
}

function render() {
  const person = plan.people[selected];
  el('dns-note').textContent = '';
  el('people').replaceChildren();
  plan.people.forEach((p, i) => {
    const pick = button(p.name, () => {
      if (busy) return;
      selected = i;
      el('add-device').reset();
      el('assign').open = false;
      el('add-pause').reset();
      render();
      el('heading').focus();
    });
    if (selected === i) pick.setAttribute('aria-current', 'true');
    pick.append(node('span', countLabel(p.devices.length, 'device') + ' · ' + countLabel(p.pauses.length, 'pause')));
    el('people').append(pick);
  });
  el('library').replaceChildren();
  el('choices').replaceChildren();
  plan.lists.forEach((g, i) => {
    const open = button(g.name, () => edit(i));
    const count = plan.people.filter(p => p.lists.includes(g.name)).length;
    open.append(node('span', g.kind + ' · ' + countLabel(g.sites.length, 'domain') + ' · ' + countLabel(count, 'profile')));
    el('library').append(open);
    if (!person) return;
    const label = node('label', '');
    label.className = 'check';
    const check = document.createElement('input');
    check.type = 'checkbox';
    check.checked = person.lists.includes(g.name);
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
  el('empty').hidden = !!person;
  el('profile').hidden = !person;
  renderDevices(person);
  showWeekly();
  showSites();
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
  const link = document.createElement('a');
  link.href = URL.createObjectURL(new Blob([contents + '\n'], {type: 'text/plain'}));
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
  weekly = data.weekly;
  sites = data.sites;
  el('nextdns-option').open = data.nextdns;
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

function showWeekly() {
  clearTimeout(weekTimer);
  el('live-week').hidden = !weekly;
  el('publish').replaceChildren();
  showMode();
  const person = plan.people[selected];
  if (!weekly) {
    if (person?.devices.length) {
      el('publish').append(node('p', 'Pair one device for manual pauses. You can apply weekly hours separately.'));
      for (const device of person.devices) {
        el('publish').append(button('Pair for manual pauses · ' + device.name, () => reviewWeek(device, true)));
        if (person.pauses.length) {
          el('publish').append(button('Set schedule for ' + device.name, () => reviewWeek(device)));
        }
      }
    }
    return;
  }
  const {device, enabled, pauses, zone, state, timer, checked, allow_until: until} = weekly;
  const now = Date.now() / 1000;
  const draft = plan.people.find(p => p.devices.some(d => d.mac === device.mac));
  const differs = !draft || draft.name !== device.profile ||
    draft.devices.find(d => d.mac === device.mac).name !== device.name || hoursText(draft.pauses) !== hoursText(pauses);
  el('live-device').textContent = [device.profile, device.name, device.mac, device.ip].join(' · ');
  const manual = !pauses.length;
  el('live-title').textContent = manual ? 'Manual pauses' : 'Weekly schedule';
  el('live-hours').textContent = manual ? 'No weekly hours' : hoursText(pauses) + ' · ' + zone;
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
  if (enabled) weekTimer = setTimeout(refreshWeekly, 15000);
}

async function refreshWeekly() {
  if (!key || !weekly) return;
  if (weekBusy) {
    weekTimer = setTimeout(refreshWeekly, 15000);
    return;
  }
  const previous = weekly;
  try {
    const state = await api('weekly/status');
    if (!key || weekBusy || weekly !== previous) return;
    weekly = state;
    showWeekly();
  } catch {
    if (!key) return;
    el('week-state').textContent = 'Status unavailable';
    weekTimer = setTimeout(refreshWeekly, 15000);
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
  el('week-device').textContent = device.name;
  el('week-feedback').textContent = 'Checking assignment and lease…';
  el('week-consent').checked = false;
  el('week-line').value = el('week-hours').textContent = '';
  el('week-copy').textContent = 'Copy full line';
  el('week-setup').hidden = el('week-approval').hidden = true;
  el('weekly').showModal();
  weekWait(true);
  try {
    proposed = await api('weekly/prepare', {mac: device.mac, manual_only: manualOnly});
    if (!key) return;
    const d = proposed.device;
    el('week-device').textContent = [d.profile, d.name, d.mac, d.ip].join(' · ');
    el('week-hours').textContent = hoursText(proposed.pauses) || 'Manual pauses only. No weekly hours.';
    el('week-verify').textContent = proposed.pauses.length ? 'Verify schedule' : 'Verify device';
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
    const result = await api('weekly/verify');
    if (!key) return;
    approval = result.token;
    el('week-zone').textContent = 'Router time zone · ' + result.zone +
      (result.starts_paused ? '. These hours would pause access now.' : '. These hours allow access now.');
    el('week-setup').hidden = true;
    el('week-approval').hidden = false;
    el('week-enable').textContent = !proposed.pauses.length ? 'Enable manual pauses' :
      weekly?.enabled ? 'Apply updated schedule' : 'Enable weekly schedule';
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
  if (weekBusy) return;
  if (action === 'enable' && (!approval || !el('week-consent').checked)) return;
  weekWait(true);
  try {
    el('message').textContent = '';
    const args = action === 'enable' ? {token: approval} : action === 'pause' ? {tag: weekly.tag} : {};
    const result = await api('weekly/' + action, args);
    if (!key) return;
    if (result?.disconnected) {
      weekly = null;
      deviceStatus('Disconnected. Remove flask-lamp-week-' + result.disconnected + ' from OpenWrt.' +
        (result.confirmed ? '' : ' Release unconfirmed. Any remaining pause expires within 90 seconds.'));
    } else {
      weekly = result;
      if (action === 'cancel' && proposed?.line) {
        deviceStatus('If you added flask-lamp-week-' + proposed.tag + ', remove it from OpenWrt.');
      }
    }
    proposed = approval = null;
    el('week-line').value = '';
    el('weekly').close();
    render();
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
  el('mode-badge').textContent = modes.length ? modes.join(' · ') : 'Drafts only';
}

function showSites() {
  clearTimeout(siteTimer);
  showMode();
  const choices = el('sites-choices'), person = plan.people[selected];
  choices.replaceChildren();
  el('live-sites').hidden = !sites;
  if (!sites) {
    if (!person) return;
    if (!person.devices.length || !plan.lists.some(g => g.kind === 'block' && person.lists.includes(g.name))) {
      choices.append(node('p', 'Assign a device and select a block list to get started.'));
    } else {
      for (const d of person.devices) choices.append(button('Filter sites for ' + d.name, () => reviewSites(d)));
    }
    return;
  }
  const {device, checked, enabled, state, timer, changed, count} = sites;
  const draft = plan.people.find(p => p.devices.some(d => d.mac === device.mac));
  const stale = !timer || Date.now() / 1000 - checked > 75;
  const verified = enabled && !stale && state === 'active';
  el('sites-state').textContent = verified ? 'Filter active' :
    state === 'disabled' ? 'Disabled' : enabled ? 'Filtering unconfirmed' : 'Removal unconfirmed';
  el('sites-device').textContent = [device.profile, device.name, device.mac, device.ip].join(' · ');
  el('sites-report').textContent = countLabel(count, 'blocked domain') + ' in the approved version. ' +
    (checked ? 'Last check ' + new Date(checked * 1000).toLocaleString() + '. ' : '') +
    (enabled && !verified ? 'Check the server timer, router and current Wi-Fi address. ' : '') +
    (changed ? 'Draft changes have not been applied.' : '');
  el('sites-review').textContent = enabled ? 'Review website changes' : 'Review and enable filter';
  el('sites-disable').hidden = !enabled;
  choices.append(node('p', draft === person ? 'Review your draft using Website filter above.' :
    'One device is paired. Disconnect its website filter before pairing another.'));
  if (enabled || state === 'unknown') siteTimer = setTimeout(refreshSites, 15000);
}

async function refreshSites() {
  if (!key || !sites) return;
  const before = sites;
  try {
    const status = await api('sites/status');
    if (key && !siteBusy && before === sites) sites = status;
  } catch {
    if (key && sites === before) sites.timer = false;
  }
  if (key) showSites();
}

function siteWait(value) {
  siteBusy = value;
  for (const id of ['verify', 'enable', 'cancel', 'review', 'disable', 'disconnect']) {
    el('sites-' + id).disabled = value;
  }
  if (!siteToken || !el('sites-consent').checked) el('sites-enable').disabled = true;
}

async function reviewSites(device) {
  if (busy || siteBusy) return;
  siteToken = siteProposal = null;
  el('sites-feedback').textContent = 'Checking the current device address…';
  el('sites-target').textContent = device.name;
  el('sites-consent').checked = false;
  el('sites-setup').hidden = el('sites-approval').hidden = true;
  el('sites-rules').replaceChildren();
  el('sites-copy').textContent = 'Copy full line';
  el('sites').showModal();
  siteWait(true);
  try {
    siteProposal = await api('sites/prepare', {mac: device.mac});
    if (!key) return;
    const {device: d, line, rules} = siteProposal;
    el('sites-target').textContent = [d.profile, d.name, d.mac, d.ip].join(' · ');
    for (const [title, entries] of [['Block', rules.block], ['Exceptions', rules.allow]]) {
      const group = node('details', '');
      group.append(node('summary', title + ' · ' + countLabel(entries.length, 'domain')),
        node('pre', entries.join('\n') || 'None'));
      group.open = entries.length > 0 && entries.length < 8;
      el('sites-rules').append(group);
    }
    el('sites-line').value = line || '';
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
  if (siteBusy || (action === 'enable' && (!siteToken || !el('sites-consent').checked))) return;
  siteWait(true);
  try {
    const result = await api('sites/' + action, action === 'enable' ? {token: siteToken} : {});
    if (!key) return;
    if (action === 'verify') {
      siteToken = result.token;
      el('sites-setup').hidden = true;
      el('sites-approval').hidden = false;
      el('sites-feedback').textContent = 'Verified. Confirm within three minutes.';
      el('sites-consent').focus();
      return;
    }
    sites = result?.disconnected ? null : result;
    const removed = result?.disconnected || (action === 'cancel' && siteProposal?.line && siteProposal.tag);
    if (removed) deviceStatus('Remove flask-lamp-sites-' + removed + ' from OpenWrt if you added it.');
    el('sites-line').value = '';
    el('sites').close();
    siteToken = siteProposal = null;
    render();
    if (action === 'enable') el('live-sites').scrollIntoView({block: 'center'});
  } catch (error) {
    if (!key) return;
    if (el('sites').open) el('sites-feedback').textContent = error.message;
    else { warn(error); refreshSites(); }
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
el('sites-consent').onchange = () => siteWait(false);
el('sites-review').onclick = () => reviewSites(sites.device);
for (const action of ['verify', 'cancel', 'enable', 'disable']) {
  el('sites-' + action).onclick = () => siteAction(action);
}
el('sites-disconnect').onclick = () => {
  if (confirm('Stop filtering and remove the website key from this server?')) siteAction('disconnect');
};
