"""Build one standalone Kolibri resource per portal lesson and a Perseus quiz."""
import json
import sys
import uuid
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

questions = [
    ("In Jesus’ story, who stopped to care for the wounded traveler?",
     ["The priest", "The Samaritan", "The Levite"], 1),
    ("How did the Samaritan make sure the man would have help after he left?",
     ["He paid the innkeeper to care for him.", "He took the man back to the road.",
      "He asked the man to travel alone."], 0),
    ("Which clue in The empty seat suggests Sam felt unsure?",
     ["He carried a lunch tray.", "The bell rang.", "He stepped forward, then back."], 2),
    ("How did Mina welcome Sam before she spoke?",
     ["She rang the bell.", "She cleared the chair and waved.", "She peeled his orange."], 1),
    ("Three friends share 12 slices equally. How many slices does each friend get?",
     ["4", "6", "9"], 0),
    ("Five friends each need 3 slices. You have 12 slices. How many more do you need?",
     ["1", "2", "3"], 2),
]


def add(archive, name, text):
    archive.writestr(ZipInfo(name), text.encode(), compress_type=ZIP_DEFLATED)


def item(prompt, answers, correct):
    choices = [dict(content=text, correct=i == correct) for i, text in enumerate(answers)]
    radio = dict(type="radio", graded=True, version=dict(major=1, minor=0),
                 options=dict(choices=choices, multipleSelect=False, randomize=False,
                              onePerLine=True, displayCount=None, hasNoneOfTheAbove=False))
    return dict(question=dict(content=prompt + "\n\n[[☃ radio 1]]", images={},
                              widgets={"radio 1": radio}), hints=[], answerArea={"type": "multiple"})


def build(portal, output):
    output.mkdir(parents=True, exist_ok=True)
    html = (portal / "lessons.html").read_text()
    css = "\n".join((portal / path).read_text() for path in ("home.css", "lessons.css"))
    for topic in ("bible", "reading", "math"):
        start = html.index(f'<section id="{topic}"')
        section = html[start:html.index("</section>", start) + len("</section>")]
        page = f"""<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Who is my neighbor?</title><style>{css}
button {{ font: inherit; border: none; cursor: pointer; margin-bottom: 2rem }}
</style><main>{section}
<button class="button" type="button">I finished this activity</button>
<p role="status"></p></main>
<script>
const button = document.querySelector('button');
button.onclick = () => {{
  const status = document.querySelector('[role=status]');
  const api = window.parent.API;
  if (!api || api.LMSInitialize('') !== 'true' ||
      api.LMSSetValue('cmi.core.lesson_status', 'passed') !== 'true' ||
      api.LMSCommit('') !== 'true') {{
    status.textContent = 'Open this activity in your classroom to record progress.';
    return;
  }}
  button.disabled = true;
  status.textContent = 'All done! Return to the lesson to see your progress.';
}};
</script></html>"""
        with ZipFile(output / (topic + ".zip"), "w") as archive:
            add(archive, "index.html", page)
    ids = []
    with ZipFile(output / "review.perseus", "w") as archive:
        for question in questions:
            key = uuid.uuid5(uuid.NAMESPACE_URL, "flask-and-lamp/" + question[0]).hex
            ids.append(key)
            add(archive, key + ".json", json.dumps(item(*question)))
        add(archive, "exercise.json", json.dumps(dict(assessment_item_ids=ids,
            mastery_model="do_all", randomize=False)))
    (output / "ids.json").write_text(json.dumps(ids))


if __name__ == "__main__":
    build(Path(sys.argv[1]), Path(sys.argv[2]))
