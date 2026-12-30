'use strict';
// The teaching week is a private working sheet. It never modifies network schedules.
const learningWeek = (() => {
  const get = id => document.getElementById('teach-' + id);
  // Refresh from all terms with python3 classroom/week_templates.py --refresh.
  const templates = [
    ["Willow Bend 1", "A place at the bend", "Grid paper, pencil, counters.", ["Notice a place", "Read for direction", "Count the spaces", "Invent map symbols", "Guide a visitor"], "Willow Bend", "Draw a map that someone else can use."],
    ["Willow Bend 2", "The basket on the step", "Eighteen counters, three paper circles.", ["Who stopped to help?", "Find the missing guest", "Make equal packs", "Design for everyone", "Host a small gathering"], "Willow Bend", "Use clues and equal groups to plan a welcome."],
    ["Willow Bend 3", "A bridge made of paper", "Two identical paper sheets, two books of equal height, pencils.", ["A strong foundation", "Choose precise verbs", "Measure a span", "Test a fold", "Report the result"], "Willow Bend", "Compare two designs using a fair test."],
    ["Willow Bend 4", "The willow nursery", "Grid paper, pencil, two colours or patterns.", ["A tiny beginning", "Read a field notebook", "Track growth", "Turn numbers into a picture", "Write to the gardener"], "Willow Bend", "Use a table to explain changes over time."],
    ["Willow Bend 5", "The halfway picnic", "Two equal paper rectangles, twelve counters, previous work.", ["Share a meal", "Edit a muddled note", "Compare shares", "Check a claim", "Take stock"], "Willow Bend", "Explain equal fractions and review the first four weeks."],
    ["Willow Bend 6", "The market purse", "Paper coins worth one dollar each, pencil, scrap paper.", ["Count the cost", "Read a persuasive sign", "Budget for supplies", "Write a checking routine", "Open a pretend stall"], "Willow Bend", "Plan within a budget and check change."],
    ["Willow Bend 7", "A tale of two notices", "Paper strips, pencil, coloured pencils.", ["Remember the crossing", "Compare two sources", "Make a timeline", "Curate an object", "Record an interview"], "Willow Bend", "Compare sources and build a timeline."],
    ["Willow Bend 8", "A quiet corner", "Grid paper, sixteen paper squares, pencil.", ["Make room to listen", "Hear two voices", "Read a survey", "Design the room", "Hold a council"], "Willow Bend", "Use a survey to make a decision that includes others."],
    ["Willow Bend 9", "A lantern for the hall", "Paper, pencil, a card, desk lamp or supplied observations.", ["Where does light go?", "Paint with words", "Make a border", "Test a shadow", "Make an exhibition panel"], "Willow Bend", "Describe a repeating pattern and test a shadow prediction."],
    ["Willow Bend 10", "Welcome to Willow Bend", "Earlier work, three sheets of paper, counters.", ["Many parts, one exhibition", "Write the opening speech", "Solve the last order", "Check your evidence", "Open the doors"], "Willow Bend", "Present evidence, respond to questions and revise a design."],
    ["Harbour Lights 1", "A harbour newspaper", "Paper, pencil, counters or marks.", ["Keep an honest record", "Listen to the lookout", "Count in groups of ten", "Test a counting method", "Check the front page"], "Harbour Lights", "Separate a count from a guess in a newspaper report."],
    ["Harbour Lights 2", "The wind desk", "Paper, pencil, two paper strips.", ["Listen in a storm", "Find the hidden wind", "Compare the observations", "Make a tiny wind flag", "Choose a headline"], "Harbour Lights", "Compare observations and choose a fair headline."],
    ["Harbour Lights 3", "Postcards from the shore", "Paper, pencil, ruler or square grid.", ["Notice a living world", "Match a mystery animal", "Enlarge a sketch", "Sort by a feature", "Design a picture key"], "Harbour Lights", "Build a picture key using features that a reader can check."],
    ["Harbour Lights 4", "The delivery boat", "Paper, pencil, counters or marks.", ["Share a task", "Edit a muddled message", "Pack every copy", "Test a paper hull", "Tell the boat crew"], "Harbour Lights", "Explain a packing decision using equal groups and repeated trials."],
    ["Harbour Lights 5", "The first edition", "Paper and pencil. Earlier work optional.", ["Ask for advice", "Correct a report", "Check the print run", "Challenge a test", "Publish a correction"], "Harbour Lights", "Publish a correction supported by a count and a fair comparison."],
    ["Harbour Lights 6", "The missing bell", "Paper, pencil, ruler or paper strip.", ["Hear a quiet call", "Build suspense", "Measure gaps in time", "Investigate a vibration", "Write a sound puzzle"], "Harbour Lights", "Use timing and vibration clues to explain a missing sound."],
    ["Harbour Lights 7", "A patchwork sail", "Paper, pencil, square grid or folded paper.", ["Offer a skill", "Give a clear instruction", "Find equivalent parts", "Compare two fabrics", "Defend a design"], "Harbour Lights", "Show equivalent fractions and recommend a material for a model sail."],
    ["Harbour Lights 8", "Yesterday at the quay", "Paper, pencil, counters or marks.", ["Pass on a memory", "Compare two sources", "Build a time line", "Read the changing shore", "Label a museum piece"], "Harbour Lights", "Use dates and measurements to tell a careful story about change."],
    ["Harbour Lights 9", "The travelling press", "Paper, pencil, twelve paper squares or marks.", ["Welcome a stranger", "Invite a new reader", "Compare two routes", "Debug a delivery rule", "Send a test copy"], "Harbour Lights", "Write and test a delivery rule that reaches every reader."],
    ["Harbour Lights 10", "Harbour Lights goes to print", "Paper and pencil. Earlier work optional.", ["Choose a helpful word", "Rewrite for a reader", "Plan a final run", "Review the evidence", "Present the special edition"], "Harbour Lights", "Present an edited newspaper and defend its evidence."],
    ["The Clockwork Fair 1", "The trunk of wonders", "Paper, pencil and a folded page for a ticket.", ["Look for what is lost", "Read a maker’s note", "Count the missing tickets", "Study a mystery mark", "Issue a detective ticket"], "The Clockwork Fair", "Separate a promise from a clue and check an inventory."],
    ["The Clockwork Fair 2", "The painted roundabout", "Paper, pencil and a folded paper pointer or a finger.", ["Take turns", "Spot the speaker", "Turn a pointer", "Check a sticking point", "Send a turning ticket"], "The Clockwork Fair", "Describe a turn from a fixed starting point."],
    ["The Clockwork Fair 3", "The runaway wagon", "Paper and pencil. A ruler is optional.", ["Make room for a pause", "Choose verbs for speed", "Measure the run", "Compare two tracks", "Make a stopping ticket"], "The Clockwork Fair", "Compare distances using a common start and finish rule."],
    ["The Clockwork Fair 4", "The fox with two wheels", "Paper and pencil. Use marks for wheel teeth.", ["Help across a gap", "Read a moving picture", "Count passing teeth", "Trace the middle wheel", "Write a wheel ticket"], "The Clockwork Fair", "Predict linked movements and test a repeating rule."],
    ["The Clockwork Fair 5", "A rehearsal behind the curtain", "Paper and pencil. Earlier tickets are optional.", ["Test a first idea", "Edit the stage directions", "Catch a counting error", "Test a confident claim", "Open a practice stall"], "The Clockwork Fair", "Teach a visitor how a toy moves and check their prediction."],
    ["The Clockwork Fair 6", "The folded butterfly", "Paper, pencil and an optional square grid.", ["Notice a small detail", "Describe a pair", "Match the spots", "Try a folding test", "Repair a wing ticket"], "The Clockwork Fair", "Reflect a design across a line and check matching pairs."],
    ["The Clockwork Fair 7", "The balancing bear", "Paper, pencil and equal-sized marks for weights.", ["Use fair measures", "Hear both sides", "Weigh a mystery parcel", "Check an empty balance", "Make a balance ticket"], "The Clockwork Fair", "Find an unknown weight using equal groups on a level balance."],
    ["The Clockwork Fair 8", "The wheel of surprises", "Paper and pencil. A page folded into eight parts is optional.", ["Choose fairly", "Challenge a promise", "Count possible stops", "Read a surprising trial", "Offer a fair ticket"], "The Clockwork Fair", "Compare possible outcomes with the results of a small trial."],
    ["The Clockwork Fair 9", "The silent performance", "Paper, pencil and a page to use as a cue card.", ["Invite a child", "Turn sound into action", "Fit in a pause", "Compare cue cards", "Make a rehearsal ticket"], "The Clockwork Fair", "Design a show that a visitor can follow in more than one way."],
    ["The Clockwork Fair 10", "The smallest performer", "Paper and pencil. Bring earlier tickets if available.", ["Thank the team", "Find the key", "Wake the theatre", "Give the mouse a landing", "Raise the curtain"], "The Clockwork Fair", "Solve the key mystery and defend a toy demonstration with evidence."],
    ["Mountain Mail 1", "A letter without a street", "Paper, pencil and marks for map steps.", ["Leave a clear message", "Read the greeting", "Read a map scale", "Climb on paper", "Post a route card"], "Mountain Mail", "Use an address clue and a map scale to choose a route."],
    ["Mountain Mail 2", "Rain at the ridge", "Paper and pencil. A square grid is optional.", ["Follow the rain", "Repair a wet note", "Find each day’s rain", "Travel as a drop", "Send a weather card"], "Mountain Mail", "Explain a rain record and trace a drop through the valley."],
    ["Mountain Mail 3", "The frozen postbag", "Paper, pencil and a number line or spoken counts.", ["Describe the thaw", "Replace a vague word", "Count across zero", "Sort the changes", "Post a thaw report"], "Mountain Mail", "Read temperatures across zero and describe a change of state."],
    ["Mountain Mail 4", "The wandering stream", "Paper, pencil and marks for grains of sand.", ["Notice the furrows", "Put causes in order", "Measure a retreat", "Follow the sand", "Send a stream card"], "Mountain Mail", "Explain where a stream moved material and what the evidence supports."],
    ["Mountain Mail 5", "A parcel for the pass", "Paper and pencil. Earlier cards are optional.", ["Remember useful work", "Repair the label", "Weigh the whole parcel", "Test a wrapper", "Send a parcel proposal"], "Mountain Mail", "Choose a wrapper using trial results and a mass limit."],
    ["Mountain Mail 6", "Two names for a village", "Paper, pencil and three paper slips or marks.", ["Mark a memory", "Compare two addresses", "Date the change", "Read layers of sand", "Write an archive card"], "Mountain Mail", "Connect an old place name with a new one using independent clues."],
    ["Mountain Mail 7", "A stamp for the valley", "Paper, pencil and a folded page or words.", ["Share what is available", "Honour a small ferry", "Compare two stamp offers", "Test the print direction", "Post a stamp proposal"], "Mountain Mail", "Design a stamp that tells a story and fits a budget."],
    ["Mountain Mail 8", "Seats at the council", "Paper and pencil. Use marks for votes.", ["Hear the overlooked group", "Speak for a neighbour", "Check a majority", "Compare runoff", "Send a council motion"], "Mountain Mail", "Use a vote and a test result to make a fair proposal."],
    ["Mountain Mail 9", "The message relay", "Paper, pencil and two scraps to compare copies.", ["Carry the news", "Fit the message on a slip", "Count the spaces", "Check the copy", "Post a checked relay"], "Mountain Mail", "Shorten a message and test whether a copy keeps its meaning."],
    ["Mountain Mail 10", "The keepers of the lake", "Paper and pencil. Earlier work is optional.", ["Name the team", "Answer the letter", "Plan the final trip", "Defend a choice", "Deliver and look back"], "Mountain Mail", "Deliver a reply and compare the evidence for two decisions."]
  ];
  let preview, undo, roster, offered, packDraft, practice, milestones, initialised = false;
  const iso = (start, offset) => {
    const value = new Date(start + 'T00:00:00Z');
    value.setUTCDate(value.getUTCDate() + offset);
    return value.toISOString().slice(0, 10);
  };
  function today() {
    const now = new Date();
    return new Date(now.getTime() - now.getTimezoneOffset() * 60000).toISOString().slice(0, 10);
  }
  const dayName = (start, offset) => {
    const date = iso(start, offset);
    return new Date(date).toLocaleDateString(undefined, {weekday:'short', timeZone:'UTC'}) + ' ' + date;
  };
  const available = () => Array.from(get('days').querySelectorAll('input:checked'), box => +box.value);
  const defaultDays = [0,1,2,3,4];
  const byReview = (start, days, target) => days.filter(d => iso(start,d) <= target);
  const suggestedDay = (days, index) => days.length ? days[index % days.length] : '';
  const windowLabel = (sheet, day) => sheet.windows?.[day] ? ' · ' + sheet.windows[day] + ' only' : '';
  const teachingDay = (sheet, day) => dayName(sheet.start,day) + windowLabel(sheet,day);
  const needsAdult = t => !t.done && (t.mode === 'Adult help' || t.support === 'Model together' ||
    t.support === 'Try with prompts');
  const minute = time => Number(time.slice(0,2)) * 60 + Number(time.slice(3));
  const timing = task => (task.at ? task.at + ' · ' : '') + task.minutes + ' min';
  function validTime(field, minutes) {
    if (!field.reportValidity()) return false;
    if (!field.value || minute(field.value) + minutes <= 1440) return true;
    note('This activity runs past midnight. Choose an earlier start or split it across days.');
    field.focus();
    return false;
  }
  function checkTimes(box, tasks, sheet, day) {
    // Only announce the date and type of conflict. A different learner's
    // private task label and start time must never appear on this sheet.
    const active = tasks.filter(t => !t.done);
    const timed = active.filter(t => t.at);
    const adults = active.filter(needsAdult);
    const warnings = new Set();
    if (adults.length > 1 && adults.some(t => !t.at))
      warnings.add('Plan separate adult help times. Add start times to compare them.');
    const window = sheet.windows?.[day];
    for (let i=0; i<timed.length; i++) {
      const a = timed[i], start = minute(a.at), end = start + a.minutes;
      if (a.mode !== 'Fixed' && ((window === 'Morning' && end > 720) || (window === 'Afternoon' && start < 720)))
        warnings.add('An activity falls outside the teaching window.');
      for (const b of timed.slice(i+1)) {
        if (end <= minute(b.at) || minute(b.at) + b.minutes <= start) continue;
        if (a.mode === 'Fixed' || b.mode === 'Fixed') {
          if (!a.name || !b.name || a.name === b.name)
            warnings.add('A fixed event overlaps another activity.');
        } else if (!a.name || !b.name || a.name === b.name) {
          warnings.add('Two activities overlap for the same learner. Change one of the times.');
        } else if ((needsAdult(a) || a.mode === 'Together') && (needsAdult(b) || b.mode === 'Together')) {
          warnings.add('Adult help overlaps. Change a time or arrange another adult.');
        }
      }
    }
    if (warnings.size) box.append(node('br'), node('b', iso(sheet.start,day) + ' · '), [...warnings].join(' '));
  }
  const guidance = t => [t.support, t.alternative && 'Independent alternative · ' + t.alternative]
    .filter(Boolean).join(' · ');
  const note = message => { get('note').textContent = message; };
  function options(select, values, fallback = '') {
    const last = select.value;
    select.replaceChildren(...values.map(([value, label]) => new Option(label, String(value))));
    select.value = values.some(([v]) => String(v) === last) ? last : String(fallback);
  }
  function schedule() {
    if (get('template').value === 'practice') return practice;
    if (get('template').value === 'milestones') return milestones;
  }
  function practiceSlot({task,target}) {
    const row = node('fieldset'), day = node('select'), at = node('input'), material = node('input');
    row.append(node('legend',task + ' · Review by ' + target));
    at.type = 'time';
    material.maxLength = 160;
    for (const [title, field] of [['Practice day',day], ['Start time (optional)',at], ['Materials (optional)',material]]) {
      const label = node('label',title);
      label.append(field);
      row.append(label);
    }
    const hint = node('p');
    hint.setAttribute('role','status');
    row.append(hint);
    return {task, target, row, day, at, material, hint};
  }
  function currentMilestones(person) {
    const goals = (person?.goals || []).filter(goal => goal.stage !== 'Complete')
      .sort((a,b) => a.target.localeCompare(b.target));
    const option = get('current');
    if (get('template').value === 'milestones') {
      get('template').value = 'blank';
      setDates();
    }
    option.disabled = option.hidden = get('from-goals').hidden = !goals.length;
    option.textContent = goals.length ? 'Current milestones for ' + person.name : 'Current milestones';
    get('choices').replaceChildren();
    get('for').textContent = '';
    milestones = null;
    if (!goals.length) return;
    milestones = {name:person.name, slots:[]};
    get('for').textContent = 'Choose activities for ' + person.name;
    get('duration').value = '20';
    for (const goal of goals) {
      const label = node('label'), check = node('input');
      check.type = 'checkbox';
      label.className = 'check';
      label.append(check,node('span',[goal.target,goal.task,goal.stage].join(' · ')));
      get('choices').append(label);
      let slot;
      check.oninput = () => {
        if (check.checked) {
          slot = practiceSlot(goal);
          milestones.slots.push(slot);
        } else {
          milestones.slots = milestones.slots.filter(item => item !== slot);
        }
      };
    }
  }
  function scheduleDraft(saving) {
    if (milestones?.slots.length && saving !== milestones) return 'milestone schedule';
    if (practice?.edited && saving !== practice) return 'practice schedule';
    return '';
  }
  function showDays(event) {
    if (event && event.target !== get('template') && practice && schedule() === practice) practice.edited = true;
    preview = null;
    get('apply').hidden = true;
    get('preview').replaceChildren();
    if (event && get('slots').contains(event.target)) return;
    const valid = get('start').value && get('start').validity.valid;
    // On the saved week the day checkboxes choose slots for new activities.
    // Never change an existing teaching window, fixed event or review day.
    const selectedPlan = schedule();
    const current = get('template').value === 'milestones';
    const append = !!selectedPlan && plan.week?.start === get('start').value;
    get('milestones').hidden = get('milestones').disabled = !current;
    get('new-week').hidden = append;
    get('keep-week').hidden = !append;
    get('apply').textContent = append ? (current ? 'Add activities to saved week' : 'Add practice to saved week') :
      (selectedPlan && plan.week ? 'Replace family week' : 'Save this week');
    get('days').querySelectorAll('input').forEach((box,i) => {
      box.disabled = append && !plan.week.days.includes(i);
      if (box.disabled) box.checked = false;
      if (append) get('window-' + i).value = plan.week.windows?.[i] || '';
    });
    const dates = available();
    get('days').querySelectorAll('span').forEach((item, i) => {
      item.textContent = valid ? dayName(get('start').value, i) : 'Day ' + (i+1);
      const select = get('window-' + i);
      select.setAttribute('aria-label', 'Teaching time on ' + item.textContent);
      select.disabled = append || !dates.includes(i);
    });
    const draft = append ? plan.week : {start:get('start').value, windows:readWindows(dates)};
    const reviewDays = append ? plan.week.days : dates;
    options(get('review'), valid ? reviewDays.map(i => [i, teachingDay(draft,i)]) : [], dates.at(-1));
    get('review').disabled = append;
    if (append) get('review').value = plan.week.review;
    const slots = selectedPlan?.slots || [];
    get('practice').hidden = get('practice').disabled = !slots.length;
    get('schedule').textContent = current ? 'Schedule selected milestones' : 'Schedule new practice';
    get('slots').replaceChildren(...slots.map(slot => slot.row));
    slots.forEach(({day,target,hint}, i) => {
      const days = valid ? byReview(draft.start, dates, target) : [];
      options(day, days.map(d => [d,teachingDay(draft,d)]), suggestedDay(days,i));
      day.disabled = !days.length;
      hint.hidden = !!days.length;
      hint.textContent = days.length ? '' : 'Choose a day on or before ' + target + ', or change the week.';
    });
  }
  function readWindows(days) {
    return Object.fromEntries(days.map(i => [i,get('window-' + i).value]).filter(([,value]) => value));
  }
  function revealWeek() {
    const panel = el('week-panel');
    // Android WebView can keep the contents of an open details element hidden
    // after rotation. Reattach the same controls so drafts and listeners survive.
    if (panel.open && panel.checkVisibility?.() && !get('setup').checkVisibility()) {
      const active = document.activeElement;
      panel.replaceWith(panel);
      if (panel.contains(active)) active.focus();
    }
  }
  function focusStart() {
    revealWeek();
    get('start').focus();
  }
  function setDates(start) {
    const sheet = plan.week;
    get('start').value = start || sheet?.start || today();
    get('days').querySelectorAll('input').forEach((box,i) => {
      box.checked = (sheet?.days || defaultDays).includes(i);
      get('window-' + i).value = sheet?.windows?.[i] || '';
    });
    showDays();
    get('review').value = sheet?.review ?? defaultDays.at(-1);
  }
  function activity(name, task, minutes, day, material = '') {
    return {name, task, material, mode:'Adult help', minutes, day, optional:false, done:false};
  }
  function prepare() {
    const start = get('start').value, days = available(), review = +get('review').value;
    const choice = get('template').value, selectedPlan = schedule();
    const append = selectedPlan && plan.week?.start === start;
    const current = choice === 'milestones';
    if (!days.length) return note('Choose at least one teaching day.');
    const windows = readWindows(days);
    const tasks = [];
    if (choice === 'carry' || choice === 'repeat') {
      for (const previous of plan.week.tasks) {
        const t = {...previous};
        if (choice === 'repeat') delete t.evidenceId; // A fresh occurrence, unlike a moved task.
        delete t.supplies; // Check availability again in every new week.
        if (t.mode === 'Fixed') {
          const day = days.find(d => iso(start,d) === iso(plan.week.start,t.day));
          if (day !== undefined) tasks.push({...t, day});
        } else if (choice === 'repeat' || !t.done) {
          tasks.push({...t, day:days.find(d => d >= t.day) ?? days.at(-1), done:false});
        }
      }
    } else if (choice === 'practice' || current) {
      if (!selectedPlan || selectedPlan.name !== plan.people[selected]?.name || earlierPeriod)
        return note('Return to the learner’s current year to choose milestones.');
      if (!selectedPlan.slots.length) return note('Choose at least one milestone.');
      if (append && plan.week.tasks.length + selectedPlan.slots.length > 60)
        return note('This week can hold 60 activities. Your milestones are saved. Make room or schedule them later.');
      const minutes = current ? get('duration').valueAsNumber : selectedPlan.minutes;
      for (const {task, target, day, at, material} of selectedPlan.slots) {
        if (!day.value || !days.includes(+day.value) || iso(start,+day.value) > target)
          return note('Choose a teaching day on or before ' + target + ' for ' + task + '.');
        if (!validTime(at,minutes)) return;
        const entry = activity(selectedPlan.name,task,minutes,+day.value,material.value.trim());
        if (at.value) entry.at = at.value;
        tasks.push(entry);
      }
    } else if (choice !== 'blank') {
      const [label, , materials, activities] = templates[+choice];
      // Keep a lesson on each available day when possible. Put extra lessons on full days first.
      const slots = [...days], full = days.filter(d => !windows[d]);
      if (full.length && full.length < days.length) {
        for (let i=0; slots.length < activities.length; i++) slots.push(full[i % full.length]);
        slots.sort((a,b) => a-b);
      }
      activities.forEach((task,i) => tasks.push({
        name:'', task:label + ' · ' + task, material:materials,
        mode:'Together', minutes:25, day:slots[Math.floor(i * slots.length / activities.length)],
        optional:false, done:false
      }));
    }
    note('');
    preview = append ? {...plan.week, tasks:[...plan.week.tasks, ...tasks]} : {start, days, review, tasks};
    if (!append && Object.keys(windows).length) preview.windows = windows;
    const box = get('preview');
    describeWeek(box,preview,tasks,selectedPlan,append);
    get('apply').hidden = false;
    (selectedPlan ? box : get('apply')).focus();
  }
  function describeWeek(box, sheet, tasks, selectedPlan, append) {
    const {start,review} = sheet;
    const current = !!selectedPlan && selectedPlan === milestones;
    box.replaceChildren(node('p', 'Review on ' + teachingDay(sheet,review) + ' · ' +
      sheet.tasks.length + (sheet.tasks.length === 1 ? ' activity' : ' activities')));
    const learner = selectedPlan?.name || null;
    if (learner) {
      const heading = current ? 'Selected milestones for ' + learner :
        'Practice for ' + learner + ' · milestone review ' + selectedPlan.target;
      box.append(node('p', heading + ' · ' + start + ' to ' + iso(start,6)));
      if (append) box.append(node('p', 'All saved activities stay in place. Daily totals and warnings include other learners without showing their details.'));
      else if (plan.week) box.append(node('p', 'Saving replaces the whole working week for everyone, including ' +
        plan.week.tasks.length + (plan.week.tasks.length === 1 ? ' saved activity.' : ' saved activities.') +
        ' Keep a copy first.'));
    }
    if (plan.week && !append) {
      for (const t of plan.week.tasks.filter(t => t.mode === 'Fixed')) {
        const date = iso(plan.week.start,t.day);
        if (!tasks.some(a => a.mode === 'Fixed' && iso(start,a.day) === date && a.task === t.task)) {
          box.append(node('p', learner ? 'Check fixed events before replacing the family week.' :
            'Fixed event will leave this sheet · ' + date + ' · ' + t.task));
          if (learner) break;
        }
      }
    }
    // Practice can join an existing family week. Show the whole learner sheet,
    // even on days not chosen for practice. Other learners only affect warnings and totals.
    const shown = sheet.tasks.filter(t => !learner || !t.name || t.name === learner);
    for (const day of sheet.days) {
      const scheduled = sheet.tasks.filter(t => t.day === day);
      const entries = shown.filter(t => t.day === day);
      if (learner) entries.sort((a,b) => minute(a.at || '24:00') - minute(b.at || '24:00'));
      const minutes = scheduled.reduce((sum,t) => sum + t.minutes,0);
      box.append(node(learner ? 'h4' : 'b', teachingDay(sheet,day) + ' · ' + minutes + ' min across all activities'));
      for (const t of entries) {
        const added = current ? 'New activity' : 'New practice';
        const status = append ? (tasks.includes(t) ? added : t.done ? 'Done' : 'Saved') : '';
        box.append(node('p', [status, t.name || 'Shared', t.task, t.mode, timing(t),
          t.optional && 'Optional', !learner && guidance(t)].filter(Boolean).join(' · ')));
      }
      checkTimes(box, scheduled, sheet, day);
      if (sheet.windows?.[day] && entries.some(t => t.mode === 'Fixed'))
        box.append(node('div','Check fixed times separately. Only flexible work follows the teaching window.'));
      checkMaterials(box, scheduled, start, day, {all:true, learner});
    }
    const preparation = supplyGroups(shown.filter(t => !t.done));
    if (append && preparation.length) {
      box.append(node('h4','Check materials for unfinished activities'));
      const statuses = new Map(preparationOptions);
      for (const item of preparation) box.append(node('p', [item.name || 'Shared', item.label,
        statuses.get(item.state) || 'Different choices · check each day'].join(' · ')));
    } else if (preparation.length) box.append(node('div', 'Gather · ' +
      preparation.map(item => (item.name ? item.name + ' · ' : '') + item.label).join(' / ')));
  }
  // Show the same first suggestion before saving a goal, without changing
  // the editable week, its preview, its undo history or the active learner.
  function practiceSummary(box, start, goals, minutes) {
    const name = plan.people[selected].name, target = goals[0].target;
    const append = plan.week?.start === start;
    const days = plan.week?.days || defaultDays;
    const eligible = byReview(start,days,target);
    const blocked = append && plan.week.tasks.length + goals.length > 60 ? 'This week can hold 60 activities.' :
      !eligible.length ? 'No teaching day falls on or before ' + target + '.' : '';
    if (blocked) {
      box.textContent = blocked + ' You can save the milestones now and schedule them later.';
      return blocked;
    }
    const tasks = goals.map(({task},i) => activity(name,task,minutes,suggestedDay(eligible,i)));
    const sheet = append ? {...plan.week, tasks:[...plan.week.tasks,...tasks]} :
      {start, days, tasks, review:plan.week?.review ?? days.at(-1), windows:plan.week?.windows};
    describeWeek(box,sheet,tasks,{name,target},append);
    return '';
  }
  function replaceWeek(next, after) {
    const draft = scheduleDraft(next === preview ? schedule() : null);
    if (draft && !confirm('Discard the unsaved ' + draft + ' and change the saved week?')) return;
    savePlan(draft => {
      if (next) draft.week = next;
      else delete draft.week;
    }, saved => {
      // Keep the current learner's editors and their unsaved changes intact.
      if (saved.week) plan.week = saved.week;
      else delete plan.week;
      render();
      const person = plan.people[selected], period = learningPeriod(person);
      currentMilestones(earlierPeriod ? null : person);
      refreshWeekViews(person, period);
      resetPractice(period?.goals || []);
      after();
    });
  }
  function save(next, message, after = () => {}) {
    const previous = plan.week;
    replaceWeek(next, () => {
      undo = {week:previous};
      get('undo').hidden = false;
      note(message);
      after();
    });
  }
  function change(index, action, message) {
    const sheet = structuredClone(plan.week);
    action(sheet.tasks[index],sheet);
    save(sheet,message,()=> get('view').focus());
  }
  function goals() {
    const person = plan.people.find(p => p.name === get('who').value);
    get('adapt').hidden = get('adapt').disabled = !person;
    if (!person) get('support').value = get('alternative').value = '';
    const choices = (person?.goals || []).map(g => [g.task,g.task]);
    options(get('goal'), [['','Write an activity'], ...choices]);
    get('goal').disabled = !choices.length;
  }
  function visible(t) {
    return (!t.name || t.name === get('person').value) && (!get('short').checked || !t.optional);
  }
  function resume() {
    const sheet = plan.week;
    const task = sheet.days.map(d => sheet.tasks.find(t => t.day === d && visible(t) && !t.done)).find(Boolean);
    if (!task) return note('No unfinished activities on this sheet. Check Essentials only if you expected more.');
    get('view').value = task.day;
    draw();
    note('Next · ' + task.task);
    get('output').querySelector('[data-next]')?.focus();
  }
  function previewMove() {
    const sheet = plan.week, who = get('person').value, view = get('view').value;
    const target = get('target').value, box = get('changes');
    get('move-day').disabled = true;
    box.replaceChildren();
    const warn = text => { box.append(node('p',text)); return []; };
    if (!who || view === 'week') return warn('Choose one learner and one day above.');
    if (!target) return warn('Choose another available day.');
    const moved = sheet.tasks.filter(t => t.name === who && t.day === +view &&
      t.mode !== 'Fixed' && !t.done && visible(t));
    if (!moved.length) return warn('No unfinished flexible work for this learner on this day.');
    const tasks = sheet.tasks.filter(t => t.day === +target && (!t.name || t.name === who));
    const minutes = [...tasks, ...moved].reduce((sum,t) => sum + t.minutes, 0);
    box.append(node('p', who + ' · ' + teachingDay(sheet,+view) + ' → ' + teachingDay(sheet,+target)));
    for (const t of moved) box.append(node('p', [t.task,timing(t),guidance(t)].filter(Boolean).join(' · ')));
    box.append(node('p', 'New total for that day including shared and optional work · ' + minutes + ' min'));
    if (tasks.some(t => t.mode === 'Fixed')) box.append(node('p','A fixed event is already scheduled that day.'));
    checkTimes(box, [...sheet.tasks.filter(t => t.day === +target), ...moved], sheet, +target);
    checkMaterials(box, [...sheet.tasks.filter(t => t.day === +target), ...moved], sheet.start, +target);
    get('move-day').disabled = false;
    return moved;
  }
  const preparationOptions = [
    ['gather', 'To gather'], ['ready', 'Ready'],
    ['share', 'Missing · borrow or take turns'],
    ['paper', 'Missing · use paper instead'],
    ['oral', 'Missing · explain aloud'],
    ['sample', 'Missing · use a worked example'],
    ['later', 'Missing · check with an adult']
  ];
  function supplyGroups(tasks) {
    const groups = new Map();
    for (const task of tasks) {
      const items = task.material.split(',').map(item => item.trim()).filter(Boolean);
      items.forEach((label, i) => {
        // Keep quantities and punctuation intact. Never merge a learner's kit into shared work.
        const key = JSON.stringify([task.name, label.toLowerCase()]);
        const state = task.supplies?.[i] || 'gather';
        if (!groups.has(key)) groups.set(key, {label, name:task.name, state, uses:[]});
        const group = groups.get(key);
        if (state !== group.state) group.state = 'mixed';
        group.uses.push({task, i, count:items.length, state});
      });
    }
    return [...groups.values()];
  }
  const equipmentKey = label => label.toLowerCase().replace(/\s+/g,' ').replace(/\.$/,'');
  const usesEquipment = state => ['gather','ready','share','later'].includes(state);
  function equipmentCheck(tasks) {
    const choice = get('equipment'), units = get('units'), result = get('demand');
    const labels = new Map();
    const uses = group => group.uses.filter(use => usesEquipment(use.state));
    for (const group of supplyGroups(tasks.filter(t => !t.done))) {
      if (uses(group).length) labels.set(equipmentKey(group.label), group.label);
    }
    get('capacity').hidden = !labels.size;
    choice.replaceChildren(...Array.from(labels, ([key,label]) => new Option(label,key)));
    choice.onchange = () => { units.value = result.textContent = ''; };
    choice.onchange();
    units.oninput = () => {
      if (!units.validity.valid) return void (result.textContent = 'Use a whole number from 0 to 60.');
      if (!units.value || !labels.has(choice.value)) return void (result.textContent = '');
      const available = units.valueAsNumber;
      // Count a repeated label once per task. Only report dates where this
      // sheet uses the item. Never display a sibling's labels, tasks or times.
      const selected = list => new Set(supplyGroups(list)
        .filter(group => equipmentKey(group.label) === choice.value)
        .flatMap(group => uses(group).map(use => use.task)));
      const week = plan.week;
      const active = [...selected(week.tasks.filter(t => !t.done && (!get('short').checked || !t.optional)))];
      const days = new Set([...selected(tasks.filter(t => !t.done))].map(t => t.day));
      const messages = [];
      for (const day of week.days.filter(day => days.has(day))) {
        const entries = active.filter(t => t.day === day);
        const timed = entries.filter(t => t.at);
        const peak = Math.max(1, ...timed.map(a => timed.filter(b =>
          minute(b.at) <= minute(a.at) && minute(a.at) < minute(b.at) + b.minutes).length));
        const date = iso(week.start,day);
        if (peak > available)
          messages.push(date + ' · Short by at least ' + (peak - available) + '. Arrange turns or choose an alternative.');
        else if (peak + entries.length - timed.length > available && entries.length > available)
          messages.push(date + ' · Add start times to check whether everyone can take turns.');
      }
      result.textContent = messages.join(' ') || 'Enough for one per activity at the planned times.';
    };
  }
  // A repeated label is a reason to check quantities, not proof of a time clash.
  // Match across profiles for one day, showing only wording already on this sheet.
  function checkMaterials(box, tasks, start, day, {all=false, jump=false, learner=get('person').value} = {}) {
    const active = tasks.filter(t => !t.done && (all || !get('short').checked || !t.optional));
    const needs = new Map();
    for (const group of supplyGroups(active)) {
      const states = group.uses.map(use => use.state);
      if (!states.some(usesEquipment)) continue;
      const key = equipmentKey(group.label);
      if (!needs.has(key)) needs.set(key, {names:new Set(), unchecked:false});
      const item = needs.get(key);
      item.names.add(group.name);
      if (states.includes('gather')) item.unchecked = true;
      if (learner === null || !group.name || group.name === learner) {
        item.label = group.label;
        if (states.includes('later')) item.missing = true;
      }
    }
    const repeated = [], missing = [];
    for (const item of needs.values()) {
      if (!item.label) continue;
      if (item.missing) missing.push(item.label);
      else if (item.names.size > 1 && item.unchecked) repeated.push(item.label);
    }
    if (!repeated.length && !missing.length) return;
    const date = iso(start,day);
    const messages = [];
    if (repeated.length) messages.push('Used on separate sheets · ' + repeated.join(', ') +
      '. Use Sheet for to check each learner. Mark supplies ready or arrange turns.');
    if (missing.length) messages.push('Still missing · ' + missing.join(', ') +
      '. Choose an alternative or check with an adult before starting.');
    box.append(node('br'), node('b',date + ' · '), messages.join(' '));
    if (jump) box.append(' ', button('Check materials for ' + date, () => {
      get('view').value = day;
      draw();
      get('prep').open = true;
      get('prep').querySelector('summary').focus();
    }));
  }
  function prepareItems(tasks, output) {
    const groups = supplyGroups(tasks);
    const items = get('items');
    items.replaceChildren();
    const lines = new Map();
    const statuses = new Map(preparationOptions);
    let ready = 0, missing = 0;
    for (const group of groups) {
      const scope = group.name || 'Shared';
      const label = node('label', scope + ' · ' + group.label);
      const select = node('select');
      const choices = group.state === 'mixed' ?
        [['mixed', 'Different choices · change all shown'], ...preparationOptions] : preparationOptions;
      options(select, choices, group.state);
      if (group.state === 'mixed') select.options[0].disabled = true;
      label.append(select);
      items.append(label);
      select.onchange = () => {
        if (busy) { select.value = group.state; return; }
        const sheet = structuredClone(plan.week);
        for (const {task, i, count} of group.uses) {
          const entry = sheet.tasks[plan.week.tasks.indexOf(task)];
          entry.supplies ??= Array(count).fill('gather');
          entry.supplies[i] = select.value;
        }
        select.value = group.state; // The checklist and exports reflect saved choices only.
        const position = groups.indexOf(group);
        save(sheet, 'Materials updated.', () => {
          get('items').querySelectorAll('select')[position]?.focus();
        });
      };
      if (group.state === 'ready') ready++;
      const states = new Set(group.uses.map(use => use.state));
      if ([...states].some(state => !['ready', 'gather'].includes(state))) missing++;
      // A day can have a different fallback from the rest of the week.
      if (states.size > 1) {
        for (const {task, state} of group.uses) {
          const date = iso(plan.week.start, task.day);
          output.append(node('p', [scope, date, task.task, group.label, statuses.get(state)].join(' · ')));
        }
      } else {
        const mark = group.state === 'ready' ? '[x]' : '[ ]';
        const title = mark + ' ' + scope + ' · ' + statuses.get(group.state);
        if (!lines.has(title)) lines.set(title, []);
        lines.get(title).push(group.label);
      }
    }
    for (const [title, labels] of lines) output.append(node('p', title + ' · ' + labels.join(', ')));
    get('stock').textContent = groups.length
      ? 'Materials · ' + ready + ' of ' + groups.length + ' ready · ' + missing + ' missing'
      : 'No materials listed on this sheet.';
  }
  // A day copy is built only from the currently visible learner and date.
  function clearDay() {
    get('copy').open = false;
    get('pick').replaceChildren();
    freshField(get('assessment'));
    freshField(get('feedback'));
    get('copy-preview').textContent = get('copy-heading').textContent = '';
    get('copy-checked').checked = false;
    get('copy-save').disabled = true;
  }
  function prepareDay(who, view, tasks) {
    clearDay();
    const available = tasks.filter(t => !t.done);
    const ready = !!who && view !== 'week' && available.length > 0;
    get('copy-form').hidden = !ready;
    get('copy-help').hidden = ready;
    if (!ready) return;
    const day = iso(plan.week.start, +view);
    get('copy-heading').textContent = 'For ' + who + ' · ' + day + ' · unfinished activities only';
    if (plan.week.windows?.[view]) get('copy-heading').append(' · ' + plan.week.windows[view] +
      ' only. Add this to the reminder if the learner needs it on their copy.');
    const choices = available.map(task => {
      const label = node('label');
      label.className = 'check';
      const box = node('input');
      box.type = 'checkbox';
      label.append(box, node('span', (task.name ? '' : 'Shared · ') + task.task + ' · ' + task.minutes + ' min'));
      get('pick').append(label);
      return box;
    });
    const review = get('copy-checked'), save = get('copy-save'), preview = get('copy-preview');
    function copy() {
      const tasks = available.filter((t,i) => choices[i].checked)
        .map(t => ({title:t.task.trim(), minutes:t.minutes}));
      return {schema:'my-lamp-day-1', day, tasks, assessment:get('assessment').value.trim(),
        feedback:get('feedback').value.trim()};
    }
    function refresh() {
      review.checked = false;
      review.disabled = save.disabled = true;
      const {tasks,assessment,feedback} = copy();
      if (!tasks.length) {
        preview.textContent = 'Choose at least one activity.';
        return;
      }
      const unsafe = /[\p{Cc}\p{Cf}\p{Cs}\p{Zl}\p{Zp}<>@]|https?:\/\/|www\.|\p{Nd}(?:[ ().-]*\p{Nd}){7}/iu;
      if ([...tasks.map(t => t.title),assessment,feedback].some(t => unsafe.test(t))) {
        preview.textContent = 'Leave out links, contact details, long numbers, markup and hidden characters. Deselect an unsuitable title or change the wording.';
        return;
      }
      preview.textContent = [day, ...tasks.map(t => t.title + ' · ' + t.minutes + ' min'),
        assessment && 'Coming up · ' + assessment, feedback && 'Feedback · ' + feedback].filter(Boolean).join('\n');
      review.disabled = false;
    }
    get('pick').onchange = get('assessment').oninput = get('feedback').oninput = refresh;
    let reviewed;
    review.onchange = () => {
      save.disabled = !review.checked || review.disabled;
      reviewed = save.disabled ? null : JSON.stringify(copy());
    };
    save.onclick = () => {
      if (busy || review.disabled || !review.checked || reviewed !== JSON.stringify(copy())) return refresh();
      download('my-lamp-day.json', reviewed);
      refresh();
    };
    refresh();
  }
  function prepareSwap(who, view) {
    const week = plan.week;
    const choices = week.tasks.map((t,i) => [i,t]).filter(([,t]) =>
      who && t.name === who && visible(t) && !t.done && t.mode !== 'Fixed');
    const first = get('swap-first'), second = get('swap-second');
    function list(field, entries) {
      options(field, [['','Choose an activity'], ...entries.map(([i,t]) =>
        [i, teachingDay(week,t.day) + ' · ' + t.task + ' · ' + t.minutes + ' min'])]);
      field.value = '';
      field.disabled = !entries.length;
    }
    list(first, choices.filter(([,t]) => view === 'week' || t.day === +view));
    const box = get('swap-preview'), apply = get('swap-apply');
    let proposed;
    function previewSwap() {
      proposed = null;
      apply.disabled = true;
      box.replaceChildren();
      if (!first.value || !second.value) {
        box.textContent = !who ? 'Choose a learner under Sheet for.' :
          first.disabled || (first.value && second.disabled) ? 'Choose unfinished individual activities on two different days.' :
          'Select two activities to preview the new days.';
        return;
      }
      const next = structuredClone(week);
      const a = next.tasks[+first.value], b = next.tasks[+second.value];
      [a.day, b.day] = [b.day, a.day];
      for (const day of [a.day,b.day].sort((x,y) => x-y)) {
        const tasks = next.tasks.filter(t => t.day === day);
        const included = tasks.filter(t => !t.name || t.name === who);
        const minutes = included.reduce((sum,t) => sum+t.minutes,0);
        box.append(node('b',teachingDay(week,day) + ' · ' + minutes + ' min including shared and optional work'));
        for (const t of included) box.append(node('p', [t.task,t.mode,timing(t),t.done?'Done':'',guidance(t)].filter(Boolean).join(' · ')));
        checkTimes(box, tasks, week, day);
        checkMaterials(box, tasks, week.start, day);
      }
      proposed = next;
      apply.disabled = false;
    }
    first.onchange = () => {
      list(second, first.value ? choices.filter(([,t])=>t.day !== week.tasks[+first.value].day) : []);
      previewSwap();
    };
    second.onchange = previewSwap;
    first.onchange();
    apply.onclick = () => {
      if (!proposed || busy || plan.week !== week) return;
      save(proposed,'Activities swapped. Check materials for both days.',()=>first.focus());
    };
  }
  function preparePaperDay(view, tasks) {
    const panel = get('paper'), choices = get('paper-pick'), output = get('paper-preview');
    const print = get('paper-print'), checked = get('paper-checked');
    panel.open = false;
    panel.hidden = !!window.LampNative || view === 'week' || !tasks.length;
    choices.replaceChildren();
    output.textContent = '';
    checked.checked = false;
    print.disabled = checked.disabled = true;
    if (panel.hidden) return;
    const date = iso(plan.week.start,+view);
    const fields = tasks.map(t => {
      const label=node('label'), field=node('input');
      field.type='checkbox';
      label.className='check';
      label.append(field, node('span', t.task));
      choices.append(label);
      return field;
    });
    choices.onchange = () => {
      checked.checked = false;
      print.disabled = true;
      const selected = tasks.filter((_,i)=>fields[i].checked);
      checked.disabled = !selected.length || selected.length > 3;
      const lines = ['Learning day · '+date+windowLabel(plan.week,+view), 'Tick the activities you try. Keep a drawing, sample or spoken explanation.'];
      for (const t of selected) {
        lines.push('',(t.done ? '[x] ' : '[ ] ') + t.task, t.mode + ' · ' + timing(t) + (t.optional?' · Optional':''));
        if (t.material) lines.push('Gather · '+t.material);
      }
      lines.push('', 'What to bring back or explain  ______________________', '', 'My question  ____________________________________');
      output.textContent = checked.disabled ? 'Choose one to three activities for this page.' : lines.join('\n');
    };
    checked.onchange = () => {print.disabled = checked.disabled || !checked.checked;};
    print.onclick = () => {
      if (print.disabled || !checked.checked || panel.hidden) return;
      const copy = node('pre', output.textContent);
      copy.id = 'handover-print';
      document.body.append(copy);
      document.body.classList.add('print-handover');
      try { window.print(); }
      finally {
        copy.remove();
        document.body.classList.remove('print-handover');
        checked.checked = false;
        print.disabled = true;
      }
    };
    choices.onchange();
  }
  function draw() {
    const sheet = plan.week;
    if (!sheet) return;
    const view = get('view').value, who = get('person').value;
    const days = sheet.days.filter(d => view === 'week' || +view === d);
    const tasks = sheet.tasks.filter(t => days.includes(t.day) && visible(t));
    prepareDay(who, view, tasks);
    prepareSwap(who,view);
    preparePaperDay(view,tasks);
    const targets = sheet.days.filter(d => view !== 'week' && d !== +view);
    options(get('target'), [['','Choose a day'], ...targets.map(d=>[d,teachingDay(sheet,d)])]);
    get('target').value = '';
    get('target').disabled = !who || !targets.length;
    previewMove();
    const output = get('output');
    output.replaceChildren(node('h3', (who || 'Shared activities') + ' · ' + sheet.start),
      node('p', 'Review together on ' + teachingDay(sheet,sheet.review)));
    prepareItems(tasks, output);
    equipmentCheck(tasks);
    for (const day of days) {
      const entries = tasks.filter(t=>t.day===day);
      const minutes = entries.reduce((sum,t)=>sum+t.minutes,0);
      const date = iso(sheet.start,day);
      output.append(node('h4', (date === today() ? 'Today · ' : '') + teachingDay(sheet,day) + ' · ' + minutes + ' min'));
      if (!entries.length) output.append(node('p','No activities on this sheet.'));
      for (const task of entries) {
        const index = sheet.tasks.indexOf(task);
        const row = node('article');
        row.append(node('b', (task.done ? 'Done · ' : '') + task.task),
          node('p', [task.mode, timing(task),task.optional ? 'Optional' : 'Essential'].join(' · ')));
        if (!task.done && !output.querySelector('[data-next]')) {
          row.dataset.next = '';
          row.tabIndex = -1;
        }
        // Like the action controls, this adult-only div is excluded from print and text copies.
        if (guidance(task)) row.append(node('div', 'Private · ' + guidance(task)));
        const tools = node('div');
        tools.append(button(task.done ? 'Reopen' : 'Finish', () =>
          change(index,t=>{ t.done=!t.done; }, 'Activity updated. Record evidence separately in the learner’s profile.')));
        if (task.mode !== 'Fixed' && sheet.days.length > 1) {
          const move = node('select');
          move.setAttribute('aria-label','Move ' + task.task);
          options(move, sheet.days.map(d=>[d,teachingDay(sheet,d)]),day);
          tools.append(move,button('Move',()=>change(index,t=>{t.day=+move.value;},'Activity moved.')));
        }
        if (!task.done) {
          const clock = node('input');
          clock.type = 'time';
          clock.value = task.at || '';
          clock.setAttribute('aria-label', 'Start time for ' + task.task);
          const adjust = button('Save time', () => {
            if (!validTime(clock,task.minutes)) return;
            change(index, item => {
              if (clock.value) item.at = clock.value;
              else delete item.at;
            }, 'Time updated. Check the day for overlaps.');
          });
          adjust.setAttribute('aria-label', 'Save time for ' + task.task);
          tools.append(clock,adjust);
          if (task.at) {
            const clearTime = button('Clear time', () => change(index, item => {
              delete item.at;
            }, 'Start time removed.'));
            clearTime.setAttribute('aria-label', 'Clear time for ' + task.task);
            tools.append(clearTime);
          }
        }
        tools.append(button('Remove',()=>{
          if (confirm('Remove ' + task.task + ' from this working sheet?')) {
            change(index,(_,s)=>s.tasks.splice(index,1),'Activity removed.');
          }
        }));
        row.append(tools);
        output.append(row);
      }
    }
    get('conflict').replaceChildren();
    for (const day of days) {
      const scheduled = sheet.tasks.filter(t => t.day === day && (!t.optional || !get('short').checked));
      checkTimes(get('conflict'), scheduled, sheet, day);
      checkMaterials(get('conflict'), scheduled, sheet.start, day, {jump:true});
    }
  }
  function fillOffer() {
    if (!offered || !plan.week) return;
    get('name').value = offered.task;
    get('material').value = offered.material;
    get('who').value = '';
    goals();
    get('goal').value = '';
    get('done').checked = get('optional').checked = false;
    get('mode').value = 'Together';
    el('teach-add').open = true;
    get('name').focus();
    packDraft = offered;
    offered = null;
  }
  function init() {
    initialised = true;
    get('tip').append(' Use the same label on each sheet, such as “Laptop”, for a same-day sharing reminder.');
    for (let i=0;i<7;i++) {
      const label=node('label'), box=node('input');
      box.type='checkbox'; box.value=i; label.className='check';
      const group=node('div'), select=node('select');
      select.id='teach-window-' + i;
      options(select, [['','All day'], ['Morning','Morning only'], ['Afternoon','Afternoon only']]);
      label.append(box,node('span'));
      group.append(label,select);
      get('days').append(group);
    }
    templates.forEach(([label,title],i)=>get('template').add(new Option(label + ' · ' + title,String(i))));
    el('week-settings').oninput = showDays;
    submit('week-settings',prepare);
    get('from-goals').onclick = () => {
      if (!milestones) return;
      el('week-panel').open = get('setup').open = true;
      get('template').value = 'milestones';
      showDays();
      focusStart();
    };
    get('apply').onclick = () => {
      if (!preview) return;
      const sheet = schedule()?.name || '';
      const question = sheet && plan.week?.start === preview.start ? 'Add the selected activities and keep all saved activities?' :
        'Replace the working week with the preview? Check fixed events first.';
      if (plan.week && !confirm(question)) return;
      // Saving redraws the planner and discards the proposal. Remember which
      // learner's sheet to show so their new practice isn't hidden.
      save(preview,'Week saved.',()=>{
        get('person').value = sheet;
        get('short').checked = false;
        get('view').value = 'week';
        el('teach-setup').open = false;
        draw();
        get('view').focus();
        fillOffer();
      });
    };
    get('who').onchange = () => {
      goals();
      // Only unchanged, household-wide lesson details can follow a change of learner.
      get('goal').value = '';
      if (!packDraft || get('name').value !== packDraft.task || get('material').value !== packDraft.material) {
        get('name').value = get('material').value = '';
        packDraft = null;
      }
      get('support').value = get('alternative').value = get('at').value = '';
    };
    get('goal').onchange = () => { get('name').value = get('goal').value; };
    submit('teach-task',()=>{
      const sheet=structuredClone(plan.week), name=get('who').value;
      const task = {name, task:get('name').value.trim(), material:get('material').value.trim(),
        day:+get('day').value, minutes:+get('minutes').value, optional:get('optional').checked,
        mode:get('mode').value, done:get('done').checked};
      if (!validTime(get('at'), task.minutes)) return;
      if (get('at').value) task.at = get('at').value;
      if (name && get('support').value) task.support = get('support').value;
      if (name && get('alternative').value.trim()) task.alternative = get('alternative').value.trim();
      sheet.tasks.push(task);
      save(sheet,'Activity added.',()=>{
        get('person').value = name; get('view').value='week'; get('short').checked=false;
        packDraft = null;
        get('name').value=get('material').value=get('goal').value='';
        get('support').value = get('alternative').value = get('at').value = '';
        get('done').checked=get('optional').checked=false;
        draw(); get('name').focus();
      });
    });
    get('today').onclick = () => {
      const day = plan.week.days.find(d=>iso(plan.week.start,d) === today());
      if (day === undefined) return note('Today is outside the selected teaching days. Try Next unfinished activity.');
      get('view').value = day;
      note('');
      draw();
      get('view').focus();
    };
    get('next').onclick = resume;
    get('target').onchange = previewMove;
    get('move-day').onclick = () => {
      const selectedTasks = previewMove();
      if (!selectedTasks.length) return;
      const destination = +get('target').value;
      const next = structuredClone(plan.week);
      for (const task of selectedTasks) next.tasks[plan.week.tasks.indexOf(task)].day = destination;
      save(next, 'Day rescheduled. Shared and fixed work stayed in place.', () => {
        get('view').value = destination;
        el('teach-shift').open = false;
        draw();
        get('view').focus();
      });
    };
    // Next unfinished activity names the task in the live region. Keep that
    // announcement on the sheet where it was requested.
    for (const id of ['view','person','short']) get(id).onchange = () => {
      note('');
      draw();
    };
    el('week-panel').ontoggle = event => {
      if (event.target.open) revealWeek();
      if (event.target.isConnected && !event.target.open) note('');
    };
    get('save').onclick = () => download('family-week.txt',
      [...get('output').querySelectorAll('h3,h4,p,b')].map(n=>n.textContent).join('\n'));
    get('print').hidden = !!window.LampNative;
    get('print').onclick = () => {
      document.body.classList.add('print-week');
      try { window.print(); } finally { document.body.classList.remove('print-week'); }
    };
    get('undo').onclick = () => {
      if (undo) replaceWeek(undo.week, () => {
        undo = null;
        get('undo').hidden = true;
        note('Last change undone.');
      });
    };
  }
  function discardPractice() {
    if (!practice) return;
    practice = null;
    const active = get('template').value === 'practice';
    get('template').querySelector('option[value="practice"]')?.remove();
    if (active) setDates();
  }
  function render() {
    if (!initialised) init();
    note('');
    discardPractice();
    const names = plan.people.map(p=>p.name);
    get('week').hidden = !names.length;
    if (JSON.stringify(names) !== roster) {
      undo=null; offered=packDraft=null;
      roster=JSON.stringify(names);
      get('undo').hidden=true;
      get('task').reset();
      get('name').value=get('material').value='';
    }
    get('live').hidden = !plan.week;
    get('changes').replaceChildren();
    get('target').replaceChildren();
    get('move-day').disabled = true;
    el('teach-setup').open = !plan.week;
    get('template').options[1].disabled = get('template').options[2].disabled = !plan.week;
    if (!plan.week) get('template').value='blank';
    setDates();
    get('output').replaceChildren();
    get('items').replaceChildren();
    if (!plan.week) equipmentCheck([]);
    get('stock').textContent = '';
    get('conflict').replaceChildren();
    for (const id of ['who','person']) options(get(id),[['','Shared only'],...names.map(n=>[n,n])]);
    goals();
    if (!plan.week) {
      preparePaperDay('week',[]);
      for (const id of ['swap-preview','swap-first','swap-second']) get(id).replaceChildren();
      get('swap-apply').disabled=true;
      return clearDay();
    }
    const days=plan.week.days.map(i=>[i,teachingDay(plan.week,i)]);
    options(get('day'),days,days[0][0]);
    options(get('view'),[['week','Whole week'],...days],'week');
    draw();
  }
  function offer(task,material) {
    if (!plan.people.length) return warn(Error('Create a profile before scheduling an activity.'));
    offered={task:task.slice(0,120), material:material.slice(0,160)};
    el('week-panel').open=true;
    if (plan.week) fillOffer();
    else {
      el('teach-setup').open=true;
      note('Save a week first. Then check the activity and choose Add to week.');
      focusStart();
    }
  }
  function previewPractice(start, goals, minutes) {
    // Copy only the reviewed wording into the private planner. A change to
    // the learner or a save discards this suggestion with the other previews.
    const name = plan.people[selected].name;
    practice = {name, slots:goals.map(practiceSlot), target:goals[0].target, minutes};
    get('template').add(new Option('Selected practice for ' + name, 'practice'));
    get('template').value = 'practice';
    el('week-panel').open = get('setup').open = true;
    setDates(start);
    prepare();
    focusStart();
  }
  function clear() { clearDay(); undo=preview=roster=offered=packDraft=practice=milestones=null; }
  const goalsByTerm = new Map();
  for (const [, , , , title, objective] of templates) {
    if (!goalsByTerm.has(title)) goalsByTerm.set(title, []);
    goalsByTerm.get(title).push(objective);
  }
  return {render,offer,clear,goalsByTerm,practiceSummary,previewPractice,discardPractice,currentMilestones,scheduleDraft};
})();
