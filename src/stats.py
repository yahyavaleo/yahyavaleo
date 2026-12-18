import hashlib
import json
import os
import subprocess
import time
import urllib.error
import urllib.request
from pathlib import Path

API = "https://api.github.com/graphql"
CACHE = Path(__file__).parent.parent / "cache" / "cache.json"


def token():
    if os.environ.get("GITHUB_TOKEN"):
        return os.environ["GITHUB_TOKEN"]
    try:
        return subprocess.run(["gh", "auth", "token"], capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        raise SystemExit("No token: set GITHUB_TOKEN or log in with gh")


def query(auth, text, **variables):
    body = json.dumps({"query": text, "variables": variables}).encode()
    request = urllib.request.Request(API, body, {"authorization": f"bearer {auth}", "content-type": "application/json"})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                result = json.load(response)
            break
        except urllib.error.HTTPError as error:
            if error.code not in (403, 429, 502, 503, 504) or attempt == 3:
                raise
            time.sleep(int(error.headers.get("retry-after") or 2 ** attempt * 5))
    if result.get("errors"):
        raise RuntimeError(result["errors"])
    return result["data"]


USER = """
query($login: String!) {
  user(login: $login) {
    id
    followers { totalCount }
  }
}"""

OWNED = """
query($login: String!, $cursor: String) {
  user(login: $login) {
    repositories(ownerAffiliations: OWNER, first: 100, after: $cursor) {
      pageInfo { hasNextPage endCursor }
      nodes { stargazerCount }
    }
  }
}"""

REPOS = """
query($login: String!, $cursor: String) {
  user(login: $login) {
    repositories(ownerAffiliations: [OWNER, COLLABORATOR, ORGANIZATION_MEMBER], first: 50, after: $cursor) {
      pageInfo { hasNextPage endCursor }
      nodes { nameWithOwner defaultBranchRef { target { ... on Commit { history { totalCount } } } } }
    }
  }
}"""

HISTORY = """
query($owner: String!, $name: String!, $cursor: String) {
  repository(owner: $owner, name: $name) {
    defaultBranchRef { target { ... on Commit {
      history(first: 100, after: $cursor) {
        pageInfo { hasNextPage endCursor }
        nodes { additions deletions author { user { id } } }
      }
    } } }
  }
}"""


def pages(auth, text, **variables):
    cursor = None
    while True:
        page = query(auth, text, cursor=cursor, **variables)["user"]["repositories"]
        yield from page["nodes"]
        if not page["pageInfo"]["hasNextPage"]:
            return
        cursor = page["pageInfo"]["endCursor"]


def repos(auth, login):
    found = []
    for node in pages(auth, REPOS, login=login):
        branch = node["defaultBranchRef"]
        found.append((node["nameWithOwner"], branch["target"]["history"]["totalCount"] if branch else 0))
    return found


def lines(auth, full, me):
    owner, name = full.split("/")
    cursor, mine, added, deleted = None, 0, 0, 0
    while True:
        branch = query(auth, HISTORY, owner=owner, name=name, cursor=cursor)["repository"]["defaultBranchRef"]
        if not branch:
            break
        history = branch["target"]["history"]
        for commit in history["nodes"]:
            user = commit["author"]["user"]
            if user and user["id"] == me:
                mine += 1
                added += commit["additions"]
                deleted += commit["deletions"]
        if not history["pageInfo"]["hasNextPage"]:
            break
        cursor = history["pageInfo"]["endCursor"]
    return {"mine": mine, "added": added, "deleted": deleted}


def fetch(login):
    auth = token()
    user = query(auth, USER, login=login)["user"]
    owned = list(pages(auth, OWNED, login=login))
    cache = json.loads(CACHE.read_text()) if CACHE.exists() else {}
    fresh = {}
    found = repos(auth, login)
    for full, count in found:
        key = hashlib.sha256(full.encode()).hexdigest()
        entry = cache.get(key)
        if not entry or entry["count"] != count:
            entry = {"count": count, **(lines(auth, full, user["id"]) if count else {"mine": 0, "added": 0, "deleted": 0})}
        fresh[key] = entry
    CACHE.write_text(json.dumps(fresh, indent=1, sort_keys=True) + "\n")
    return {
        "repos": len(owned),
        "contributed": len(found),
        "stars": sum(node["stargazerCount"] for node in owned),
        "followers": user["followers"]["totalCount"],
        "commits": sum(entry["mine"] for entry in fresh.values()),
        "added": sum(entry["added"] for entry in fresh.values()),
        "deleted": sum(entry["deleted"] for entry in fresh.values()),
    }
