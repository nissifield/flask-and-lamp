'use strict';
// Blank, editable planning prompts. No profile lookup or storage on public pages.
const sheets = {
  family: ['Start with a shared goal. Keep individual feedback in a separate folder.',
    'What would we like to find out?', 'Available days and time to keep free', 'Together · activity and materials',
    'Independent practice and adult support', 'What will we collect or hear?', 'Review day and next step'],
  sg: ['Adapt this primary learning outline to the family’s arrangements. Only add assessment dates that have been confirmed for the individual learner.',
    'Subject or language and learning objective', 'Materials, curriculum and teaching arrangements',
    'Weekly rhythm and community activities', 'Evidence to review together', 'Confirmed assessment or appointment, if applicable',
    'Practice before the review and questions to check'],
  ph: ['Choose a week, month or quarter to match the school’s plan. Agree with the adviser which tasks are for practice and which assessments the school will arrange.',
    'Period and learning area · Larangan ng pagkatuto', 'Competency and learning goal', 'Task · Gawain, materials and adult help',
    'Written work or performance · portfolio reference', 'School assessment arrangements and review date',
    'Adviser feedback, revision and next step'],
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
  ab: ['Use the final prompt for an outside educator only if that is part of your arrangement.',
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
const model = document.getElementById('model');
const heading = document.getElementById('sheet-name');
function displaySheet() {
  const [context, ...prompts] = sheets[model.value];
  document.getElementById('context').textContent = context;
  document.getElementById('sheet-kind').textContent = model.selectedOptions[0].textContent;
  document.getElementById('paper-name').textContent = heading.value.trim() || (model.value === 'tutor' ? 'Tutoring enquiry' : 'Our plan');
  document.getElementById('blanks').replaceChildren(...prompts.map(prompt => {
    const line = document.createElement('p');
    line.textContent = prompt;
    return line;
  }));
}
heading.oninput = model.onchange = displaySheet;
document.getElementById('planning-print').onclick = () => window.print();
if (location.hash === '#tutor') model.value = 'tutor';
window.addEventListener('pagehide', () => { heading.value = ''; displaySheet(); });
displaySheet();
