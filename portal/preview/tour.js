const slides = [
  ['Start','home','A week of family learning','Follow one learner through a Bible story, reading, math and science. Then see what the parent and administrator can do. Choose any chapter above or move through the tour with the arrow keys.'],
  ['Learner','learner','Choose a lesson','The Family class has four lessons and one quiz. The learner can pick up an assignment from Home.'],
  ['Learner','lesson0','Who is my neighbor?','Start with Jesus’ parable, then see how neighbors help one another in a picture book about a flood. The coach’s note connects the two stories.'],
  ['Learner','page0','Read together','Read the retelling of Luke 10:25–37. Name two ways the Samaritan showed mercy, share a prayer and choose one kind action to try.'],
  ['Learner','complete0','Save progress','After the discussion, choose “I finished this activity.” The learner can move directly to the book or stay to practice.'],
  ['Learner','page1','Find a clue','Sam takes a step forward and a step back. What does that tell us about how he feels? The story invites a conversation about welcoming someone.'],
  ['Learner','page2','Share a lunch','Divide twelve orange slices among friends. Draw equal groups, then open the answer panels to check the work.'],
  ['Learner','lesson3','Watch a seed grow','A biography of Wangari Maathai introduces a week of observation. Plant a seed with an adult and draw what changes.'],
  ['Learner','quiz','Take a short quiz','Six questions check the Bible story, reading and math. The learner can revisit earlier questions before submitting.'],
  ['Learner','score','See the result','Our sample learner answered five of six questions correctly. Kolibri rounds the result to 83%.'],
  ['Parent','coach','Review the week','The parent sees a single class. Choose Lessons to check progress or Quizzes to see where a learner might need help.'],
  ['Parent','report','Plan a follow-up','The score and completion status are visible together. Difficult questions help the parent choose what to revisit.'],
  ['Parent','assign','Choose what to share','The coach can manage resources, assign a lesson and control when learners see it.'],
  ['Admin','admin','Manage the library','The administrator can import more books and exercises, manage users and classes, and set device permissions. Imported materials stay on the server.'],
  ['Admin','classes','Organize the class','The Family class has one parent coach and one sample learner. An administrator can add classes, enroll learners and assign a coach to each class.'],
  ['Admin','settings','Set boundaries','This classroom requires sign-in and shows learners assigned materials. Use the parent account for everyday coaching and keep the administrator account private.']
];
const get = selector => document.querySelector(selector);
let current = 0;
function show(i) {
  current = Math.min(Math.max(i,0),slides.length-1);
  const [chapter, file, title, description] = slides[current];
  get('strong').textContent = chapter+'  ·  '+(current+1)+' / '+slides.length;
  get('h1').textContent = title;
  get('p').textContent = description;
  get('#frame img').src = get('#frame').href = file+'.png';
  get('#frame img').alt = chapter+' view of Flask and lamp. '+title;
  get('#prev').disabled = current===0;
  get('#next').textContent = current===slides.length-1 ? 'Restart tour' : 'Next →';
  document.querySelectorAll('[data-chapter]').forEach(button=>{
    if(button.dataset.chapter===chapter) button.setAttribute('aria-current','step');
    else button.removeAttribute('aria-current');
  });
}
get('#prev').onclick = ()=>show(current-1);
get('#next').onclick = ()=>show((current+1)%slides.length);
document.querySelectorAll('[data-chapter]').forEach(button=>{
  button.onclick = ()=>show(slides.findIndex(s=>s[0]===button.dataset.chapter));
});
document.addEventListener('keydown', event=>{
  if(event.target instanceof HTMLSelectElement || event.altKey || event.ctrlKey || event.metaKey) return;
  if(event.key==='ArrowRight') show(current+1);
  if(event.key==='ArrowLeft') show(current-1);
});
show(0);
