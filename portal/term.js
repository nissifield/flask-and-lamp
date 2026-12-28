'use strict';
const byId = id => document.getElementById(id);
const edition = byId('pack');
const scope = byId('scope');
const week = byId('week-choice');
const day = byId('day-choice');
const compact = byId('compact');
const weeks = Array.from(document.querySelectorAll('main section'));
const selection = [];
const term = document.querySelector('h1').textContent;
const descriptions = {
  family: byId('edition').textContent,
  learner: 'Learner pack · Use the field notes or a notebook. Speak, sign, write or draw.',
  parent: 'Teaching companion · Use with the ' + term + ' learner pack. Each week includes worked examples and a space for a review note.'
};

function element(tag, text) {
  const item = document.createElement(tag);
  item.textContent = text;
  return item;
}

function button(label, action) {
  const item = element('button', label);
  item.type = 'button';
  item.onclick = action;
  return item;
}

// Supply missing context when an activity travels home without the rest of the week.
const context = term === 'Willow Bend' ? {
  '1-3': 'From the gate, take two steps east and one north to the willow.',
  '1-4': 'Draw a four-by-four grid. From the bottom left, plot the gate, a willow two east and one north, and the hall three east and three north from the gate.',
  '1-5': 'First draw this map. From the gate go two steps east and one north to the willow. Continue two north and one east to the hall. Cover these directions.',
  '2-5': 'Make a welcome sign for a visitor. Ask someone what they think it means, then improve it.',
  '4-4': 'On days 1, 4 and 7, plant A measured 4, 6 and 9 cm. Plant B measured 5, 6 and 8 cm.',
  '4-5': 'Plant A went from 4 to 9 cm. Plant B went from 5 to 8 cm.',
  '5-5': 'From the gate walk two east, one north, two north and one east to the hall. Flat paper held one pencil and folded paper held four. Plant A grew from 4 to 9 cm.',
  '6-4': 'A pot costs $3 and a label costs $1.',
  '6-5': 'Pots cost $3, seed packets $2 and labels $1. For the picnic review, show three quarters of twelve using counters.',
  '7-5': 'Notice dated 1998. “Our first timber footbridge opens on 3 May.” Diary dated 6 May 1998. “At last we crossed today. The rain kept us waiting for three days.”',
  '8-5': 'Of sixteen votes, seven favoured drawing, five reading and four games. Visitors want quiet seats that are easy to find. Draw a plan of sixteen squares with four quiet, six drawing, four games and two entrance squares.',
  '9-5': 'Repeat leaf, leaf, star, wave. One paper bird cast a shadow 5 cm wide near the wall and 15 cm near the lamp.',
  '10-2': 'Gather three earlier pieces, such as a map, a graph and a story.',
  '10-4': 'A card shaped like a bird cast a 5 cm shadow near the wall and a 15 cm shadow near the lamp. Make a chart of these results if you need a display.',
  '10-5': 'Prepare three exhibits from your earlier work. Include evidence from a reading, a maths problem and an investigation.'
} : {};
function returnChecklist() {
  const box = document.createElement('div');
  box.className = 'take-home';
  const list = document.createElement('ul');
  list.append(element('li', 'I can show one step.'), element('li', 'My response is ready.'));
  box.append(element('p', 'An adult may read aloud or help set up. Try the task yourself.'),
    element('b', 'Return your work · Write, draw, sign or explain aloud.'),
    list, element('p', 'Question for my teacher (optional) __________________________'));
  return box;
}
const days = new Map();

function selectWeek() {
  day.replaceChildren();
  for (const [id, task] of days) {
    if (week.value === task.number) day.add(new Option(task.title, id));
  }
}

function pick(number, id) {
  edition.value = 'learner';
  week.value = number;
  selectWeek();
  if (id) day.value = id;
  scope.value = id ? 'day' : 'week';
  choosePack();
  byId('print-options').scrollIntoView();
  edition.focus({preventScroll: true});
}

weeks.forEach((section, index) => {
  const number = String(index + 1);
  const name = section.querySelector('h2').textContent;
  week.add(new Option(number + ' · ' + name, number));
  const print = button('Print week ' + number, () => pick(number));
  print.className = 'online';
  section.querySelector('.weeklinks').prepend(print);
  section.querySelectorAll('.day').forEach((item, i) => {
    const id = number + '-' + (i + 1);
    const weekday = item.querySelector('strong').textContent;
    const title = weekday + ' · ' + item.querySelector('h3').textContent;
    days.set(id, {section, item, title, number, i});
    const select = button('Print activity', () => pick(number, id));
    select.setAttribute('aria-label', 'Print activity · Week ' + number + ' · ' + title);
    select.className = 'online';
    item.lastElementChild.append(select);
  });
});

function renderSelection() {
  const list = byId('selection');
  list.replaceChildren();
  selection.forEach((id, index) => {
    const task = days.get(id);
    const label = 'Week ' + task.number + ' · ' + task.title;
    const row = element('li', label);
    const actions = document.createElement('div');
    function edit(offset) {
      selection.splice(index, 1);
      if (offset) selection.splice(index + offset, 0, id);
      choosePack();
      const next = list.children[Math.min(index + offset, selection.length - 1)];
      (next?.querySelector('button:enabled') || byId('add-day')).focus();
    }
    for (const [title, offset] of [['Earlier', -1], ['Later', 1], ['Remove', 0]]) {
      const change = button(title, () => edit(offset));
      change.setAttribute('aria-label', title + ' · ' + label);
      change.disabled = index + offset < 0 || index + offset >= selection.length;
      actions.append(change);
    }
    row.append(actions);
    list.append(row);
  });
  byId('add-day').disabled = selection.includes(day.value);
}

function handout(id, adult) {
  const {section, item, title, number, i} = days.get(id);
  const page = document.createElement('article');
  page.className = adult ? 'teaching' : 'task';
  const reference = document.documentElement.dataset.edition;
  const code = ' · ' + reference + '-' + id;
  const heading = term + code + ' · Week ' + number + (adult ? ' · Teaching notes' : ' · 20–35 min');
  page.append(element('strong', heading), element('h2', title),
    element('p', section.querySelector('.topline span').textContent));
  if (adult) {
    const guide = section.querySelector('.guidebody');
    page.append(element('h3', 'Check together'), element('p', guide.querySelectorAll('li')[i].textContent));
    for (const tip of guide.querySelectorAll('p > b')) page.append(tip.parentElement.cloneNode(true));
    page.append(element('h3', 'Weekly review'), guide.querySelector('h3:last-of-type + p').cloneNode(true));
  } else {
    page.append(element('p', 'Name ____________________    Date __________'),
      section.querySelector('.lesson > p').cloneNode(true));
    if (context[id]) page.append(element('p', context[id]));
    for (const step of item.querySelectorAll('p')) page.append(step.cloneNode(true));
    if (term === 'Willow Bend' && id === '3-4') {
      page.append(element('p', 'Example · If pencil three makes the bridge touch the table, record two.'),
        element('p', 'No supplies? Use sample counts instead. Flat paper held 1, 2 and 1 pencils. Folded paper held 4, 3 and 4. Compare one trial. How would you keep it fair?'));
    }
    page.append(element('h3', compact.checked ? 'In your notebook' : 'Your response'),
      section.querySelectorAll('.sheet p')[i].cloneNode(true));
    if (!compact.checked) page.append(byId('week-1').querySelector('.lines').cloneNode());
    page.append(returnChecklist());
  }
  return page;
}

function choosePack() {
  const single = scope.value === 'week';
  const custom = scope.value === 'custom';
  const activities = scope.value === 'day' || custom;
  const feedback = edition.value === 'feedback';
  const teacher = edition.value === 'parent';
  const learner = edition.value === 'learner';
  const ids = custom ? selection : [day.value];
  compact.disabled = feedback || teacher;
  scope.disabled = feedback;
  byId('week-label').hidden = feedback || scope.value === 'all';
  byId('day-label').hidden = feedback || !activities;
  byId('custom').hidden = feedback || !custom;
  if (custom) renderSelection();
  byId('edition').textContent = descriptions[edition.value] || '';
  const notebook = !compact.disabled && compact.checked;
  const large = byId('large').checked;
  const classes = {
    learner, parent: teacher, 'single-week': single, 'selected-pages': feedback || activities,
    notebook, large, mono: byId('low-ink').checked, letter: byId('paper').value === 'letter'
  };
  for (const [name, enabled] of Object.entries(classes)) document.body.classList.toggle(name, enabled);
  weeks.forEach(section => section.classList.toggle('chosen', section.id === 'week-' + week.value));

  const pages = byId('handouts');
  pages.replaceChildren();
  let count, description;
  if (feedback) {
    for (let i = 0; i < 2; i++) pages.append(byId('slip').content.cloneNode(true));
    count = large && classes.letter ? 2 : 1;
    description = 'Two blank feedback slips';
  } else if (activities) {
    // A reference follows its activity. The position follows the chosen order,
    // even when two activities share one sheet in notebook mode.
    for (const adult of [false, true]) {
      if (adult ? learner : teacher) continue;
      ids.forEach((id, index) => {
        const sheet = handout(id, adult);
        if (ids.length > 1) sheet.firstChild.append(' · ' + (index + 1) + '/' + ids.length);
        pages.append(sheet);
      });
    }
    const learnerPages = notebook && !large ? Math.ceil(ids.length / 2) : ids.length;
    count = (teacher ? 0 : learnerPages) + (learner ? 0 : ids.length);
    description = count === 0 ? 'Add an activity to start your pack.' :
      ids.length === 1 ? 'Week ' + days.get(ids[0]).number + ' · ' + days.get(ids[0]).title : ids.length + ' activities';
  } else {
    const textPages = large ? 2 : 1;
    const sheets = (teacher ? 0 : textPages + (notebook ? 0 : 1)) + (learner ? 0 : textPages);
    const cover = large && !learner ? 2 : 1;
    count = single ? sheets : cover + sheets * weeks.length;
    description = single ? 'Week ' + week.selectedOptions[0].text : 'Full term · 50 activities';
  }
  byId('print-pack').disabled = !count;
  byId('print-status').textContent = description + (count ? ' · ' +
    'about ' + count + (count === 1 ? ' page' : ' pages') + ' per copy.' : '');
}

selectWeek();
const initialWeek = new URLSearchParams(location.search).get('week');
if (initialWeek && weeks.some(section => section.id === 'week-' + initialWeek)) {
  scope.value = 'week';
  week.value = initialWeek;
  selectWeek();
}
week.onchange = selectWeek;
byId('print-options').addEventListener('change', choosePack);
byId('add-day').onclick = () => {
  if (!selection.includes(day.value)) selection.push(day.value);
  choosePack();
  day.focus();
};
choosePack();

const closed = new Set();
window.addEventListener('beforeprint', () => {
  choosePack();
  if (edition.value === 'learner') return;
  for (const notes of document.querySelectorAll('details:not([open])')) {
    closed.add(notes);
    notes.open = true;
  }
});
window.addEventListener('afterprint', () => {
  for (const notes of closed) notes.open = false;
  closed.clear();
});
byId('print-pack').addEventListener('click', () => window.print());
byId('print-options').hidden = false;
