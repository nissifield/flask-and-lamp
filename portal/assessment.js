'use strict';

const pack = document.getElementById('pack');
function preview() {
  const choices = {all: ['reading', 'questions', 'answers'], review: ['questions', 'answers']};
  const selected = choices[pack.value] || [pack.value];
  document.querySelectorAll('section').forEach(sheet => { sheet.hidden = !selected.includes(sheet.id); });
}
pack.onchange = preview;
preview();

for (const [index, activity] of document.querySelectorAll('article').entries()) {
  const task = activity.querySelector('.task');
  const original = task.textContent;
  const subject = activity.querySelector('h3').textContent;
  const controls = document.createElement('div');
  controls.className = 'online';
  const choice = document.createElement('select');
  choice.setAttribute('aria-label', 'Action for ' + subject);
  choice.add(new Option('Use alternative', 'keep'));
  choice.add(new Option('Write a replacement', 'custom'));
  choice.add(new Option('Defer', 'defer'));
  const label = document.createElement('label');
  const field = document.createElement('textarea');
  field.id = 'task-' + index;
  field.maxLength = 400;
  field.rows = 4;
  label.htmlFor = field.id;
  label.textContent = 'Replacement for ' + subject;
  const refresh = () => {
    const custom = choice.value === 'custom';
    field.hidden = label.hidden = !custom;
    field.required = custom;
    field.setCustomValidity(custom && !field.value.trim() ? 'Enter an activity or choose Defer.' : '');
    task.textContent = custom ? field.value.trim() || 'Deferred until an activity is supplied.' :
      choice.value === 'defer' ? 'Deferred. Revisit with an adult when the resource is available.' : original;
  };
  choice.onchange = field.oninput = refresh;
  refresh();
  controls.append(choice, label, field);
  activity.append(controls);
}
document.getElementById('print').onclick = () => {
  if (pack.value === 'alternatives') {
    for (const field of document.querySelectorAll('textarea')) {
      if (!field.hidden && !field.validity.valid) {
        field.focus();
        field.reportValidity();
        return;
      }
    }
  }
  window.print();
};
document.getElementById('controls').hidden = false;
