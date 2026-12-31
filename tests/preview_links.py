"""Check the public entry pages at a Git ref against an explicit release tag."""
import argparse
import re
from subprocess import CalledProcessError
from urllib.parse import unquote

from review_inventory import git


PROJECT = "https://github.com/nissifield/flask-and-lamp"
RAW = "https://raw.githubusercontent.com/nissifield/flask-and-lamp"
PAGES = ("README.md", "docs/README.md", "docs/demo/README.md")


def valid_tag(tag):
    return re.fullmatch(r"family-preview-rc[1-9][0-9]*(?:\.[0-9]+){0,2}", tag) is not None


def check_page(page, text, tag, files):
    version = tag.removeprefix("family-preview-").upper()
    leading = text.split("\n## ", 1)[0]
    family_first = page == "README.md" and text.startswith("# Flask and Lamp\n")
    if family_first:
        sections = re.findall(r"^## (.+)$", text, flags=re.MULTILINE)
        heading = f"Flask and Lamp · Family Preview {version}"
        launcher = f"The {version} launcher"
        if sections[-3:] != [heading, launcher, "Licences"] or sections.count(heading) != 1 or sections.count(launcher) != 1:
            raise ValueError("Keep the preview and launcher together just before Licences")
        anchor = re.sub(r"[^a-z0-9 -]", "", heading.lower()).replace(" ", "-")
        if f"](#{anchor})" not in leading or "fictional records" not in leading:
            raise ValueError("Check the project introduction, preview link and fictional-records warning")
        leading = text.split("## " + heading + "\n", 1)[1].split("\n## ", 1)[0]
        for ext in (".deb", ".rpm"):
            if f"{ext})" not in leading:
                raise ValueError(f"Missing {ext} download in preview section")
    archive = f"{PROJECT}/archive/refs/tags/{tag}.zip"
    downloads = re.findall(r"\[([^\]]+)\]\(([^)]+)\)", leading)
    if not any(version in title.split() and url == archive for title, url in downloads):
        raise ValueError(f"{page}: missing prominent {version} ZIP link or incorrect label")
    if not family_first and page != "docs/README.md" and not leading.splitlines()[0].endswith(f" {version}"):
        raise ValueError(f"{page}: check the preview heading")
    if page == "README.md" and f"]({PROJECT}/releases/tag/{tag})" not in leading:
        raise ValueError(f"{page}: check the release notes link")

    # Check inline links, leaving historical prose and rollback anchors alone.
    count = 0
    for url in re.findall(r"\]\((https://[^)]+)\)", text):
        target = url.split("#", 1)[0]
        if target in (archive, f"{PROJECT}/releases/tag/{tag}"):
            count += 1
        elif target.startswith(f"{PROJECT}/releases/download/") and target.endswith(".rpm"):
            expected = f"{PROJECT}/releases/download/{tag}/flask-and-lamp-{version.lower()}-fedora45-x86_64.rpm"
            if target != expected:
                raise ValueError(f"{page}: expected {expected} for Fedora")
            count += 1
        elif target.startswith(f"{PROJECT}/releases/download/") and target.endswith(".deb"):
            expected = f"{PROJECT}/releases/download/{tag}/flask-and-lamp-{version.lower()}-ubuntu24.04-amd64.deb"
            if target != expected:
                raise ValueError(f"{page}: expected {expected} for the desktop installer")
            count += 1
        elif target.startswith((f"{PROJECT}/blob/{tag}/", f"{RAW}/{tag}/")):
            if unquote(target.split(f"/{tag}/", 1)[1]) not in files:
                raise ValueError(f"{page}: file absent from {tag}: {target}")
            count += 1
        elif target.startswith((f"{PROJECT}/archive/refs/tags/", f"{PROJECT}/releases/tag/",
                                f"{PROJECT}/blob/family-preview-", f"{RAW}/family-preview-")):
            raise ValueError(f"{page}: expected {tag} in {target}")
    return count


def commit(ref):
    return git("rev-parse", "--verify", "--end-of-options", ref + "^{commit}").decode().strip()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tag", help="published tag, e.g. family-preview-rc9.1.1")
    parser.add_argument("--homepage", default="origin/main", help="homepage branch or commit")
    args = parser.parse_args()
    if not valid_tag(args.tag):
        parser.error("Provide the exact family preview tag")
    try:
        source = commit("refs/tags/" + args.tag)
        home = commit(args.homepage)
        files = set(git("ls-tree", "-rz", "--name-only", source).decode().split("\0")[:-1])
        total = sum(check_page(page, git("show", f"{home}:{page}").decode(), args.tag, files)
                    for page in PAGES)
    except (ValueError, CalledProcessError) as exc:
        parser.error(str(exc))
    print(f"{total} preview links on {home} match {args.tag} ({source}).")
