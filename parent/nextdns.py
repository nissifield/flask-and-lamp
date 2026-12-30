"""Publish reviewed lists only to profiles created by this planner."""
from http.client import HTTPSConnection, HTTPException
import json
import re
import secrets
import time

from plans import require
from storage import save

KINDS = ("allowlist", "denylist")
LIMIT = 1024 * 1024


def encode(payload):
    body = json.dumps(payload, separators=(",", ":")).encode()
    require(len(body) <= LIMIT, "Reduce the list size. NextDNS accepts up to 1 MiB per request.")
    return body


class Client:
    def __init__(self, api_key):
        require(api_key and api_key.isascii() and api_key.isprintable() and " " not in api_key,
                "Check the NextDNS API key.")
        self._key = api_key

    def request(self, method, path, data=None):
        # Do not follow redirects or accept a user-supplied destination.
        conn = HTTPSConnection("api.nextdns.io", timeout=8)
        try:
            conn.request(method, path, None if data is None else encode(data),
                         {"X-Api-Key": self._key, "Content-Type": "application/json",
                          "User-Agent": "Flask-and-Lamp/1"})
            response = conn.getresponse()
            if response.status in (401, 403):
                raise ValueError("NextDNS declined access. Check your API key and account permissions.")
            if response.status == 429:
                raise ValueError("NextDNS rate limit reached. Wait before reviewing again.")
            if method == "PATCH" and response.status == 204:
                return None
            raw = response.read(4 * LIMIT + 1)
            require(response.status == 200 and len(raw) <= 4 * LIMIT,
                    "Unexpected NextDNS response. Check the profile before retrying.")
            result = json.loads(raw)
            require(isinstance(result, dict) and not result.get("errors") and
                    isinstance(result.get("data"), dict) and method != "PATCH",
                    "NextDNS did not confirm this request. Check the profile before retrying.")
            return result["data"]
        except (OSError, HTTPException, UnicodeError, json.JSONDecodeError) as exc:
            raise ValueError("NextDNS could not be reached or verified. Check the account before retrying.") from exc
        finally:
            conn.close()


def selected_lists(person, groups):
    from plans import groups_for
    groups = groups_for(person, groups)
    result = {}
    for key, kind in zip(KINDS, ("allow", "block")):
        result[key] = sorted({s for g in groups if g["kind"] == kind
                              for s in g["sites"]})
        require(len(result[key]) <= 5000, "NextDNS accepts 5,000 distinct domains per list.")
    return result


def payload(lists):
    return {kind: [{"id": name, "active": True} for name in lists[kind]] for kind in KINDS}


def overlaps(lists):
    """Report both shadowed blocks and narrower exceptions, on label boundaries."""
    def matches(sites, parents):
        known = set(parents)
        for site in sites:
            suffix = site
            while "." in suffix:
                if suffix in known:
                    yield site
                    break
                suffix = suffix.split(".", 1)[1]
    allow, deny = lists["allowlist"], lists["denylist"]
    return sorted(set(matches(deny, allow)) | set(matches(allow, deny)))


def path_for(link):
    require(isinstance(link.get("id"), str) and re.fullmatch(r"[a-z0-9]{6}", link["id"]),
            "NextDNS returned an invalid profile ID.")
    return "/profiles/" + link["id"]


def verify(remote, link, lists):
    changed = "The NextDNS profile differs from the saved version. Publishing stopped to protect outside edits."
    require(remote.get("name") == link["name"] and remote.get("id") == link["id"], changed)
    for kind in KINDS:
        entries = remote.get(kind)
        require(isinstance(entries, list) and all(isinstance(e, dict) and e.get("active") is True and
                isinstance(e.get("id"), str) for e in entries), changed)
        require(sorted(e["id"] for e in entries) == lists[kind], changed)


class Publisher:
    def __init__(self, directory, client=None):
        self.file = directory / "nextdns.json"
        self.client = client
        self.pending = None
        self.links = json.loads(self.file.read_text()) if self.file.exists() else {}

    def guard_edit(self, plan):
        require(set(self.links) <= {p["name"] for p in plan["people"]},
                "Unlink NextDNS before renaming or removing this profile.")
        self.pending = None

    def review(self, plan, index, undo=False):
        self.pending = None
        require(type(index) is int and 0 <= index < len(plan["people"]), "Select a profile.")
        person = plan["people"][index]
        owner = person["name"]
        link = self.links.get(owner)
        if undo:
            require(link and link.get("previous") is not None, "No previous publication is available.")
        before = link["lists"] if link else {kind: [] for kind in KINDS}
        after = link["previous"] if undo else selected_lists(person, plan["lists"])
        changes = {kind: {"add": sorted(set(after[kind]) - set(before[kind])),
                          "remove": sorted(set(before[kind]) - set(after[kind]))} for kind in KINDS}
        name = link["name"] if link else "Flask and Lamp " + secrets.token_hex(5)
        body = payload(after)
        if not link:
            body.update(name=name, settings={"logs": {"enabled": False}})
        encode(body)
        token = None
        if self.client and before != after:
            token = secrets.token_urlsafe(24)
            self.pending = (token, time.monotonic() + 180, owner, name, after, body)
        return dict(owner=owner, name=name, profile=link["id"] if link else None, changes=changes,
                    counts={kind: len(after[kind]) for kind in KINDS}, overlap=overlaps(after),
                    connected=bool(self.client), token=token, undo=undo,
                    canUndo=bool(link and link.get("previous") is not None),
                    changed=before != after, devices=[d["mac"] for d in person["devices"]])

    def publish(self, token):
        pending, self.pending = self.pending, None
        require(self.client and pending and pending[0] == token and time.monotonic() < pending[1],
                "This review expired. Review the lists again.")
        _, _, owner, name, after, body = pending
        old = self.links.get(owner)
        if old:
            path = path_for(old)
            verify(self.client.request("GET", path), old, old["lists"])
            self.client.request("PATCH", path, body)
            link = dict(old, previous=old["lists"], lists=after)
        else:
            created = self.client.request("POST", "/profiles", body)
            require(created.get("name") == name and created.get("role") == "owner",
                    "NextDNS did not confirm the new profile. Check your account.")
            link = dict(id=created.get("id"), name=name, lists=after, previous=None)
            path = path_for(link)
        # Record a confirmed write before the readback, so a lost response cannot
        # accidentally turn the next review into creation of another profile.
        save(self.file, {**self.links, owner: link})
        self.links[owner] = link
        verify(self.client.request("GET", path), link, after)
        return dict(profile=link["id"], name=name)

    def handle(self, action, args, plan):
        if action in ("review", "undo"):
            return self.review(plan, args["person"], action == "undo")
        if action == "publish":
            return self.publish(args["token"])
        if action == "verify":
            require(self.client, "Open a session with NextDNS enabled.")
            index = args["person"]
            require(type(index) is int and 0 <= index < len(plan["people"]), "Select a profile.")
            owner = plan["people"][index]["name"]
            require(owner in self.links, "No linked profile.")
            link = self.links[owner]
            verify(self.client.request("GET", path_for(link)), link, link["lists"])
            return dict(verified=True)
        if action == "unlink":
            self.pending = None
            owner = args["owner"]
            require(owner in self.links and args["profile"] == self.links[owner]["id"], "Check the profile.")
            remaining = {k: v for k, v in self.links.items() if k != owner}
            save(self.file, remaining)
            self.links = remaining
            return dict(unlinked=True)
        raise ValueError("Unknown NextDNS action.")
