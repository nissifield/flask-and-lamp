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

// Short demonstrations use other facts so the learner still does the task.
// Each row runs Monday to Friday. Keep these apart from the adult solutions.
const reference = document.documentElement.dataset.edition;
const examples = {
  WB: [
    ['One idea can fit two lists. Tea is both warm and wet.', 'A jingling sound might point to a bell.', 'One east and one north take two steps.', 'A triangle on a key could mean a tent.', 'To undo two steps west, walk two east.'],
    ['First I fell. Then Jo helped me up. Finally I walked home.', '“Is it time?” asked Jo. “Nearly,” said Sam.', 'Seven shared by two gives three each and one left.', 'A spoon and “Eat here” point to lunch.', 'Nine shared by four gives two each and one spare.'],
    ['A sturdy bag can show how a good choice helps later.', '“Slide” tells me more than “move”.', 'A 12 cm strip over 8 cm leaves 4 cm, or 2 cm per end.', 'If pencil three makes the bridge touch the table, record two.', 'Five counters beat two by three in one test.'],
    ['A bare branch, then a leafy one, shows change.', '“Wet soil” is a sight. “It rained” is a guess.', 'From 3 cm to 7 cm is a gain of 7 − 3 = 4 cm.', 'For 3 cm, draw a bar from zero to three.', 'Two to six is a gain of four. Was the light the same?'],
    ['A speech bubble can show an imagined “What a surprise!”', 'Come to the park at noon for games. Bring a ball.', 'To find a third of nine, make three piles of three.', 'Half of six is three. Half of ten is five.', '“How did you check?” “I counted backwards.”'],
    ['A garden needs seeds and time for watering.', '“Only today!” asks me to decide quickly.', 'Two $4 books cost $8. From $10 I get $2 back.', 'If a $5 toy costs more than my $4, I put it back.', 'From $10 for a $7 gift, count on $3 to check.'],
    ['An old shoe might remind me of a long walk.', '“Race planned” leaves open whether anyone ran.', 'From 2010 to 2020 is two five-year gaps.', 'A cup shows a crack. It might have fallen. When is unknown.', 'A poster promised music. A photo shows a band.'],
    ['“Did you say you need more light?” checks my hearing.', 'I like singing but my friend likes silence.', 'Six of ten votes is one more than half.', 'A dot can mark every seat. Put “dot = seat” in the key.', 'Move one of five chairs. Four here and one there still make five.'],
    ['A high shelf and low shelf give different views.', '“Clouds like wool” compares two things.', 'In red, blue, red, blue, each pair has one red.', 'I can label a short shadow “2 cm wide”.', '“It spans 3 cm” measures. “It dances” imagines.'],
    ['“Thanks for fixing the door” names the job.', '“Which would float?” invites a guess.', 'Two $5 signs cost $10, leaving $2 from $12.', 'Adding “minutes” tells a reader what 8 means.', 'I added arrows because a visitor missed a turn.']
  ],
  HL: [
    ['“I saw three” gives a count someone can check.', 'I see tracks. A dog might have passed.', '18 + 5 makes 23. Ten loose marks make a new ten.', 'Mark a dot as counted so you can spot a missed one.', 'Three red and two blue flags give “Five flags fly”.'],
    ['“Could you wait with me?” asks for company.', 'A puddle could be a clue to rain.', 'A bar at nine is three higher than one at six.', 'For two paper planes I use the same launch point.', 'Five jumps beat three by two in this round.'],
    ['A beetle might have tiny lines on its back.', 'A beak helps me tell a bird from a cat.', 'A 1 by 2 box covers two squares. A 2 by 4 covers eight.', '“Does it have ears?” splits cats from fish.', '“Has wings?” is easier to check than “lovely?”.'],
    ['Two cooks could each serve one table.', '“At the gate” names a place more clearly than “there”.', 'Seven in threes fills two boxes and starts a third.', 'For trials of 9, 8 and 10 the smallest is 8.', 'Five in pairs needs three bags, one only half full.'],
    ['“Can we check the date together?” invites help.', '“Two cats” becomes “Two pets” if one is a dog.', '46 fills four tens and needs four more for 50.', 'Ten jumps in two minutes averages five per minute.', '“Nine birds” becomes “Nine birds, two nesting” after a check.'],
    ['I heard a knock, then checked the door.', '“And then …” makes the listener wait.', 'From 2:58 to 3:02 takes 2 + 2 = 4 minutes.', 'A moving hand and a shifting shadow change together.', 'Every three minutes from 1:59 gives 2:02 next.'],
    ['A knot can be shown slowly, one turn at a time.', 'First draw a line. Next trace it.', 'One of three equal parts covers the same as two of six.', 'From 5 to 8 cm is a stretch of 3 cm.', 'Two of four matching tiles cover half the floor.'],
    ['An old photo helps me remember who came.', 'A ticket shows a booking. A diary could record the trip.', 'From 2010 to 2025 is three five-year gaps.', 'A line through 4, 6, 5 changes from rising to falling.', 'A sketch shows an idea. A photo shows what stood there.'],
    ['A smile can show a friend you are glad to see them.', 'Meet at the park at noon. Bring a ball for games.', 'A six-minute walk and two-minute wait take eight minutes.', 'If rain means boots, check a sunny day too.', 'Two bags with one apple each need two apples.'],
    ['“Could we name the town?” gives a writer a specific idea.', 'A bike by the gate may belong to a visitor.', 'Ten items in threes need four packs. 4 × 3 leaves two spaces.', 'One tie challenges “Red always wins”.', 'Ten made and two left means eight sold if none went missing.']
  ],
  CF1: [
    ['I would start at the coat rack because I just hung up my coat.', 'A feather suggests a bird. Did anyone see wings?', 'From 47 to 60, jump 3 then 10. Add back 13 to check.', 'A wet patch could come from a spill or a leak.', 'Ten listed and six found leaves four to look for.'],
    ['Sharing a timer gives both players a turn.', '“By the door” works from either end of the room.', 'From the right, a clockwise quarter turn reaches the bottom.', 'Swap seats. Does the squeak stay with the chair?', 'Four quarter turns bring a pointer back to its start.'],
    ['After a long walk, a seat can help tired feet.', '“Crept” suggests a slower trip than “dashed”.', 'From 7 cm to 19 cm is 19 − 7 = 12 cm.', 'The shortest of 8, 6 and 9 cm is 6 cm.', 'For a 4 to 9 cm target, 7 fits but 11 misses.'],
    ['A steep step can keep a trolley out. A ramp helps.', 'The “arm” of a clock could mean its moving hand.', 'Three turns of four teeth pass 12 teeth, two turns of six.', 'I mark a clockwise turn with an arrow from top to right.', 'Two turns of three teeth pass six teeth, half a wheel of 12.'],
    ['I heard “It floats”, so I watched a trial.', '“Push the red button” tells me which one.', 'Six quarter turns make one full turn and two more quarters.', 'One cloudy day challenges “Every day is sunny”.', 'Three turns of two teeth pass six teeth, one turn of six.'],
    ['A tiny heart might remind someone of a friend.', 'An empty plate might mean lunch is over or has yet to start.', 'A dot five left reflects five right on the same row.', 'Fold two matching corners. Their tips meet.', 'One space left matches one space right on the same row.'],
    ['A slow race clock could make a runner seem faster.', '“Did you see it?” “I saw only the end.”', 'A bag and two blocks balance six. Remove two each side to leave four.', 'A ruler missing its zero mark needs a check before use.', 'Three equal toys balance nine blocks, so one balances three.'],
    ['A race is unfair if one runner starts closer to the finish.', '“Try your luck” invites a player without promising a win.', 'Two red spaces in six equal spaces give a 2/6 chance.', 'A coin can land heads twice. Try another set of flips.', 'A bag with three blue slips and one red favours blue.'],
    ['A low window lets a shorter visitor see through.', 'A green flag and “Go!” can give the same signal.', 'At 1:57, four minutes takes us past 2:00 to 2:01.', 'To compare colours of signs, use matching letters.', 'From 3:58 a five-minute act ends at 4:03.'],
    ['“Thanks for carrying the box” names the help.', 'Muddy tracks suggest looking near the door.', 'A wheel of two teeth needs five turns to pass ten teeth.', 'A target of 2 to 6 cm rules out a run of 8 cm.', 'Every four clicks gives two moves in nine clicks, with one left.']
  ],
  MM1: [
    ['“In the shed” helps me find a missing tool.', '“Dear baker” names a job. Which bakery?', 'Three steps of 4 km make 3 × 4 = 12 km.', 'From 90 m to 70 m the road drops 20 m.', 'Four steps of 5 km give 20 km of road.'],
    ['Rain fills a tank so someone can wash clothes.', 'Because it was hot, I rested, so I missed the bus.', 'A rise from 3 to 7 mm adds 4 mm. Check 3 + 4 = 7.', 'Puddle → vapour shows a change in water.', 'From 4 mm to 9 mm adds 5 mm. Check 4 + 5 = 9.'],
    ['Dry at dawn, the path glistened after rain.', 'I see muddy paws. I think the dog ran outside.', 'From −1 to 2 is one step to zero then two more, a rise of three.', 'A candle starts solid. Melted wax is liquid.', 'From −4 to 2 is a rise of 4 + 2 = 6 degrees.'],
    ['Dry clay can turn sticky after a shower.', 'The bus broke down. As a result we were late.', 'From 18 cm to 12 cm is a loss of 6 cm.', 'Ten beads rolled away. Finding eight leaves two untraced.', 'Of nine lost beads, six found leaves three missing.'],
    ['An umbrella can keep someone dry on the walk home.', '“Keep flat” tells me more than “Be careful”.', 'With a 500 g limit, 410 g leaves 90 g for a bag.', 'In three tests, 0, 2 and 1 holes give three holes in all.', 'A 40 g box and a 5 g lid fit a 50 g limit.'],
    ['A shell can remind a family of a beach trip.', 'An old and new map both show the same church by the bend.', '2000 to 2005 to 2015 spans 5 + 10 = 15 years.', 'In a fresh stack of papers, the first sheet lies underneath.', 'A 2010 note calls Oak Lane “formerly Pine Lane”.'],
    ['One desk might have extra pens while another needs them.', '“Our night watch” could go with a lighthouse.', 'A pair for five saves one over two singles at three each.', 'A letter on a window looks reversed from outside.', 'Two packs of three and one single make seven.'],
    ['A ramp can include people who use wheels.', '“Do you mean the bus leaves too early?” checks the concern.', 'Half of ten is five. A majority needs at least six.', 'Of 50 mL poured, 30 mL caught leaves 20 mL unaccounted for.', 'A four-token job fits a five-token budget with one left.'],
    ['Changing noon to night could make someone miss a train.', '“Two pens to school by noon” keeps four key details.', '“GO UP” uses four letters and one blank, five spaces.', '“One hat” and “one cat” have equal word counts.', '“13” and “31” have the same digits in a different order.'],
    ['A baker needs flour from a miller.', '“Dear Jo” opens a letter. “From Ari” closes it.', 'Two steps of 4 km at three tokens per km cost 8 × 3 = 24.', 'A lid leaking once beat one leaking twice in this test.', 'I thought it was late until I checked the date.']
  ]
}[reference];

// Supply missing context when an activity travels home without the rest of the week.
const context = reference === 'WB' ? {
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
    const example = element('div', examples[index][i]);
    example.prepend(element('b', 'Practice example · '));
    days.set(id, {section, item, title, number, i, example});
    const hint = example.cloneNode(true);
    hint.className = 'online practice';
    item.lastElementChild.append(hint);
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
  const {section, item, title, number, i, example} = days.get(id);
  const page = document.createElement('article');
  page.className = adult ? 'teaching' : 'task';
  const code = ' · ' + reference + '-' + id;
  const heading = term + code + ' · Week ' + number + (adult ? ' · Practice answers' : ' · 20–35 min');
  page.append(element('strong', heading), element('h2', title),
    element('p', section.querySelector('.topline span').textContent));
  if (adult) {
    const guide = section.querySelector('.guidebody');
    page.append(example.cloneNode(true), element('h3', 'Check together'),
      element('p', guide.querySelectorAll('li')[i].textContent));
    for (const tip of guide.querySelectorAll('p > b')) page.append(tip.parentElement.cloneNode(true));
    page.append(element('h3', 'Weekly review'), guide.querySelector('h3:last-of-type + p').cloneNode(true));
  } else {
    page.append(element('p', 'Name ____________________    Date __________'),
      section.querySelector('.lesson > p').cloneNode(true));
    if (context[id]) page.append(element('p', context[id]));
    page.append(example.cloneNode(true));
    for (const source of item.querySelectorAll('p')) {
      const step = source.cloneNode(true);
      if (!step.classList.contains('story')) step.prepend(element('b', 'Your turn · '));
      page.append(step);
    }
    if (reference === 'WB' && id === '3-4') {
      page.append(element('p', 'No supplies? Use sample counts instead. Flat paper held 1, 2 and 1 pencils. Folded paper held 4, 3 and 4. Compare one trial. How would you keep it fair?'));
    }
    const prompt = section.querySelectorAll('.sheet p')[i].cloneNode(true);
    page.append(element('h3', compact.checked ? 'Finish in your notebook' : 'Finish here'), prompt);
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
