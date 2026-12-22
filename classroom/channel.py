"""Build an offline channel in a fresh directory using Kolibri 0.19.5's schema.

Run inside the Kolibri image with python channel.py INPUT_DIR STAGE_DIR.
This only builds the disk import package. It does not open the classroom DB.
"""

import hashlib
import json
import sys
from pathlib import Path
from uuid import UUID, uuid5
from zipfile import ZipFile

from kolibri.core.content.contentschema.versions import content_schema_5 as schema
from kolibri.core.content.utils.paths import get_content_database_file_path
from kolibri.core.content.utils.paths import get_content_storage_file_path
from sqlalchemy import create_engine

CHANNEL = UUID("017d5ac6ddb758548e2ee08e36173b0e")
TITLE = "Flask and Lamp · Who is my neighbor?"
AUTHOR = "Flask and Lamp"
RESOURCES = [
    ("bible.zip", "The Good Samaritan"),
    ("reading.zip", "The empty seat"),
    ("math.zip", "Pack a lunch"),
    ("review.perseus", "Who is my neighbor? Review"),
]


def uid(name):
    return uuid5(CHANNEL, name).hex


def build(source, stage):
    items = json.loads((source / "ids.json").read_text(encoding="utf-8"))
    if not items or len(set(items)) != len(items) or any(UUID(i).hex != i for i in items):
        raise ValueError("Review questions need unique lowercase hex UUIDs")

    database = Path(get_content_database_file_path(CHANNEL.hex, datafolder=stage))
    if database.exists():
        raise FileExistsError(f"Please use a fresh stage directory. Found {database}")
    engine = create_engine("sqlite:///" + str(database.resolve()))
    schema.metadata.create_all(engine)
    with engine.begin() as conn:
        def insert(model, **fields):
            conn.execute(model.__table__.insert().values(**fields))

        insert(schema.ContentLanguage, id="en", lang_code="en",
               lang_name="English", lang_direction="ltr")
        common = dict(channel_id=CHANNEL.hex, author=AUTHOR, license_owner="",
                      coach_content=False, available=False, tree_id=1, lang_id="en",
                      options="{}", description="")
        # Kolibri's nested set tree uses one pair of bounds per node.
        insert(schema.ContentContentnode, **common, id=uid("root"), title=TITLE,
               content_id=uid("root-content"), kind="topic", level=0, sort_order=0,
               lft=1, rght=2 * len(RESOURCES) + 2)
        insert(schema.ContentChannelmetadata, id=CHANNEL.hex, name=TITLE,
               description="Christian learning, reading, math and a review quiz.",
               author=AUTHOR, root_id=uid("root"), thumbnail="", version=1,
               min_schema_version="5")

        for order, (filename, title) in enumerate(RESOURCES, start=1):
            path = source / filename
            exercise = path.suffix == ".perseus"
            with ZipFile(path) as archive:
                required = [f"{i}.json" for i in items] if exercise else ["index.html"]
                for member in required:
                    archive.getinfo(member)

            raw = path.read_bytes()
            # Kolibri addresses local files by the MD5 of the original bytes.
            checksum = hashlib.md5(raw, usedforsecurity=False).hexdigest()
            target = Path(get_content_storage_file_path(checksum + path.suffix, datafolder=stage))
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(raw)

            node = uid(filename)
            insert(schema.ContentContentnode, **common, id=node, title=title,
                   content_id=uid("content/" + filename), parent_id=uid("root"),
                   kind="exercise" if exercise else "html5", sort_order=order,
                   level=1, lft=order * 2, rght=order * 2 + 1)
            insert(schema.ContentLocalfile, id=checksum, extension=path.suffix[1:],
                   available=False, file_size=len(raw))
            insert(schema.ContentFile, id=uid("file/" + filename), contentnode_id=node,
                   local_file_id=checksum, lang_id="en", priority=1, thumbnail=False,
                   supplementary=False, preset="exercise" if exercise else "html5_zip")
            if exercise:
                insert(schema.ContentAssessmentmetadata, id=uid("assessment"),
                       contentnode_id=node, assessment_item_ids=json.dumps(items),
                       number_of_assessments=len(items), randomize=False,
                       mastery_model=json.dumps({"mastery_model": "do_all"}),
                       is_manipulable=True)
    engine.dispose()
    print(CHANNEL.hex)


if __name__ == "__main__":
    build(Path(sys.argv[1]), Path(sys.argv[2]))
