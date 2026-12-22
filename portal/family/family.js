'use strict';

const el = id => document.getElementById(id);
const domain = /^(?=.{1,253}$)(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}$/;

function ipv4(host) {
  const parts = host.split('.');
  return parts.length === 4 && parts.every(p => /^(0|[1-9]\d{0,2})$/.test(p) && Number(p) <= 255);
}

function privateClient(host) {
  if (!ipv4(host)) return false;
  const [a, b, , d] = host.split('.').map(Number);
  return d > 0 && d < 255 && (a === 10 || (a === 172 && b >= 16 && b <= 31) ||
    (a === 192 && b === 168));
}

function routerPlan() {
  const macs = [...new Set(el('devices').value.toUpperCase().split(/\r?\n/).map(s => s.trim()).filter(Boolean))];
  if (!macs.length) throw Error('Add a learner device to preview the schedule.');
  if (macs.length > 32) throw Error('Use up to 32 devices in one group.');
  if (!macs.every(m => /^[0-9A-F][02468ACE](:[0-9A-F]{2}){5}$/.test(m) && m !== '00:00:00:00:00:00')) {
    throw Error('Enter one individual device address per line, such as 02:00:00:00:00:01.');
  }
  const start = el('start').value;
  const stop = el('stop').value;
  if (![start, stop].every(t => /^([01]\d|2[0-3]):[0-5]\d$/.test(t)) || stop <= start) {
    throw Error('Choose a start and a later end time on the same day.');
  }
  const weekdays = el('days').value === 'weekdays';
  const contents = [
    '# Disabled draft. Review as a new rule in LuCI. Do not replace /etc/config/firewall.',
    'config rule',
    "    option name 'Flask and lamp study time'",
    "    option enabled '0'",
    "    option src 'lan'",
    "    option dest 'wan'",
    "    option proto 'all'",
    ...macs.map(m => "    list src_mac '" + m + "'"),
    ...(weekdays ? ["    option weekdays 'Mon Tue Wed Thu Fri'"] : []),
    "    option start_time '" + start + ":00'",
    "    option stop_time '" + stop + ":00'",
    "    option target 'REJECT'"
  ].join('\n');
  const summary = 'If enabled, pause new internet connections for ' + macs.length +
    (macs.length === 1 ? ' device' : ' devices') + ' from ' + start + ' to ' + stop +
    (weekdays ? ' on weekdays.' : ' every day.');
  return {contents, summary, file: 'openwrt-study-time.txt'};
}

function readPlan() {
  if (el('target').value === 'router') return routerPlan();
  const dns = el('target').value === 'dns';
  const focus = !dns && el('mode').value === 'focus';
  const server = el('server').value.trim().toLowerCase();
  const ip = el('ip').value.trim();
  const sites = [...new Set(el('domains').value.toLowerCase().split(/\r?\n/).map(s => s.trim()).filter(Boolean))];
  if (dns && (!privateClient(ip) || ip === location.hostname)) {
    throw Error('Enter the learner device’s private IPv4 address, separate from this server.');
  }
  if (!dns && !domain.test(server) && !ipv4(server) && server !== 'localhost') {
    throw Error('Enter a classroom hostname or IPv4 address without a port or path.');
  }
  if (!focus && sites.length === 0) throw Error('Add at least one domain to block.');
  if (sites.length > 999) throw Error('Use up to 999 different domains.');
  if (!sites.every(s => domain.test(s))) {
    throw Error('Use one domain per line, such as example.org. Omit URLs, wildcards and ports.');
  }
  const listed = host => sites.some(s => host === s || host.endsWith('.' + s));
  if (!focus && listed(dns ? location.hostname : server)) {
    throw Error('Remove the classroom host or its parent domain from the block list.');
  }
  let contents;
  if (dns) {
    contents = sites.map(site => '||' + site + '^$client=' + ip).join('\n');
  } else {
    const patterns = sites.map(s => '*://*.' + s + '/*');
    const WebsiteFilter = focus
      ? { Block: ['*://*/*'], Exceptions: ['*://' + server + '/*', ...patterns] }
      : { Block: patterns };
    contents = JSON.stringify({ policies: { WebsiteFilter } }, null, 2);
  }
  const count = sites.length + (sites.length === 1 ? ' domain' : ' domains');
  const summary = focus
    ? 'Allow ' + server + (sites.length ? ' and ' + count : ' only') + ' for web browsing.'
    : 'Block ' + count + (dns ? ' for ' + ip : ' in Firefox') + '.';
  return { contents, listed, focus, server, summary, file: dns ? 'adguard-rules.txt' : 'policies.json' };
}

function preview(plan) {
  const input = el('check').value.trim();
  if (!input) return 'Enter a domain or web address.';
  let url;
  try {
    url = new URL(input.includes('://') ? input : 'https://' + input);
  } catch {
    return 'Check the spelling of the address.';
  }
  if (!['https:', 'http:'].includes(url.protocol) || url.username || url.password) {
    return 'Use a web address without credentials.';
  }
  const host = url.hostname.replace(/\.$/, '');
  if (!domain.test(host) && !ipv4(host) && host !== 'localhost') return 'Use a domain or IPv4 address.';
  const block = plan.focus ? host !== plan.server && !plan.listed(host) : plan.listed(host);
  return host + (block ? ' would be blocked.' : ' passes these rules.');
}

function render() {
  const target = el('target').value;
  const router = target === 'router';
  const dns = target === 'dns';
  const focus = target === 'firefox' && el('mode').value === 'focus';
  el('router-help').hidden = !router;
  el('router').hidden = !router;
  el('tester').hidden = router;
  el('sites').hidden = router;
  el('firefox-help').hidden = target !== 'firefox';
  el('network').hidden = !dns;
  el('browser').hidden = target !== 'firefox';
  el('dns-help').hidden = !dns;
  el('list-label').textContent = focus ? 'Extra sites to allow' : 'Sites to block';
  el('list-note').textContent = 'One domain per line. Subdomains are included.' +
    (focus ? ' Leave blank for classroom only.' : '');
  el('scope').textContent = router
    ? 'The OpenWrt rule starts disabled. The local classroom stays accessible on the same LAN. See the test steps below.'
    : dns
    ? 'Use these lines in AdGuard Home. Only requests from this client through that resolver are covered.'
    : 'This file controls web navigation in Firefox. Other browsers and apps have their own settings.';
  el('download').textContent = router ? 'Download OpenWrt rule' : dns ? 'Download AdGuard rules' : 'Download policies.json';
  try {
    const plan = readPlan();
    el('summary').textContent = plan.summary;
    el('summary').removeAttribute('data-error');
    el('contents').textContent = plan.contents;
    el('verdict').textContent = router ? '' : preview(plan);
    el('download').disabled = false;
  } catch (error) {
    el('summary').textContent = error.message;
    el('summary').setAttribute('data-error', '');
    el('contents').textContent = 'Complete the settings to review your file.';
    el('verdict').textContent = '';
    el('download').disabled = true;
  }
}

el('server').defaultValue = location.hostname;
if (['localhost','127.0.0.1'].includes(location.hostname)) {
  el('server-note').textContent = 'This is a local address. For a learner on another computer, use the server’s LAN address unless that computer has its own tunnel. The rule covers all web ports on the host.';
}
el('rules').addEventListener('submit', event => event.preventDefault());
// Keep allow and block lists separate when a parent switches modes.
const drafts = new Map();
const modeKey = () => el('target').value === 'firefox' ? el('mode').value : el('target').value;
let current = modeKey();
el('rules').addEventListener('input', () => {
  if (modeKey() !== current) {
    drafts.set(current, el('domains').value);
    current = modeKey();
    el('domains').value = drafts.get(current) || '';
  }
  render();
});
el('rules').addEventListener('reset', () => {
  el('check').value = '';
  drafts.clear();
  setTimeout(() => { current = modeKey(); render(); }, 0);
});
el('check').addEventListener('input', render);
el('download').addEventListener('click', () => {
  const plan = readPlan();
  const blob = new Blob([plan.contents + '\n'], {type: plan.file.endsWith('.json') ? 'application/json' : 'text/plain'});
  const link = document.createElement('a');
  link.href = URL.createObjectURL(blob);
  link.download = plan.file;
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 30000);
});
document.querySelector('.builder').hidden = false;
render();

async function checkClassroom() {
  const status = el('health');
  status.textContent = 'Checking classroom…';
  status.removeAttribute('data-ready');
  try {
    const response = await fetch('/status/', { cache: 'no-store', signal: AbortSignal.timeout(5000) });
    if (!response.ok) throw Error();
    status.textContent = 'Classroom reachable';
    status.setAttribute('data-ready', '');
  } catch {
    status.textContent = 'Classroom unavailable. Refresh to check again.';
  }
}
window.addEventListener('pageshow', checkClassroom);
