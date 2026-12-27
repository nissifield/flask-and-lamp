'use strict';
const edition = document.getElementById('pack');
const label = document.getElementById('edition');
const descriptions = {
  family: label.textContent,
  learner: 'Learner pack · Each week includes a sheet for field notes. Use extra paper for large drawings and charts.',
  parent: 'Teaching companion · Use with the Willow Bend learner pack. Each week includes worked examples and a space for a review note.'
};

function choosePack() {
  document.body.classList.toggle('learner', edition.value === 'learner');
  document.body.classList.toggle('parent', edition.value === 'parent');
  label.textContent = descriptions[edition.value];
}
edition.addEventListener('change', choosePack);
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
document.getElementById('print-pack').addEventListener('click', () => window.print());
document.getElementById('print-options').hidden = false;
