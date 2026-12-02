"""Compare the deployed Evals registry with the stable, published Core release."""

import json
import os
import re
import sys
from functools import cache
from html.parser import HTMLParser
from urllib.request import Request, urlopen

SITE = "https://evals.intentsolutions.io"
REPO = "jeremylongshore/intent-eval-core"
API = f"https://api.github.com/repos/{REPO}"
NPM = "https://registry.npmjs.org/@intentsolutions%2fcore/latest"
RAW = f"https://raw.githubusercontent.com/{REPO}"
# These reference pages document entities or reserved identifiers rather than
# index entries with kind=predicate. None advertises a separate predicate body.
OTHER_PAGES = {
    "human-review": "human-review",
    "runtime-receipt": "runtime-receipt",
    "skill-snapshot": "skill-snapshot",
    "regression-pack": "regression-pack",
    "cost-attribution": "cost-record",
    "validation-result": None,
    "eval-verdict": None,
}


class Drift(ValueError):
    pass


class Links(HTMLParser):
    def __init__(self, page):
        super().__init__()
        self.anchors = {}
        self._href = None
        self.feed(page.decode("utf-8"))

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self._href = dict(attrs).get("href")
            if self._href:
                self.anchors[self._href] = ""

    def handle_data(self, data):
        if self._href:
            self.anchors[self._href] += data

    def handle_endtag(self, tag):
        if tag == "a":
            self._href = None


def fetch(url):
    request = Request(
        url, headers={"User-Agent": "intent-eval-platform-registry-check"}
    )
    token = os.environ.get("GITHUB_TOKEN")
    if token and url.startswith(API + "/"):
        request.add_unredirected_header("Authorization", f"Bearer {token}")
    with urlopen(request, timeout=20) as response:
        return response.geturl(), response.read()


def check(fetch_url):
    @cache
    def download(url):
        try:
            return fetch_url(url)
        except (OSError, ValueError) as error:
            raise Drift(f"{url}: {error}") from error

    def document(url):
        try:
            value = json.loads(download(url)[1])
        except (UnicodeError, json.JSONDecodeError) as error:
            raise Drift(f"{url}: malformed JSON: {error}") from error
        if not isinstance(value, dict):
            raise Drift(f"{url}: expected a JSON object")
        return value

    version = document(NPM).get("version", "")
    if not isinstance(version, str) or not re.fullmatch(r"\d+\.\d+\.\d+", version):
        raise Drift("npm latest does not identify a stable Core version")
    tag = "v" + version
    release = document(f"{API}/releases/latest")
    if (
        release.get("tag_name") != tag
        or release.get("prerelease") is not False
        or release.get("draft") is not False
    ):
        raise Drift(f"GitHub stable release disagrees with npm {tag}")
    sha = document(f"{API}/commits/{tag}").get("sha", "")
    if not isinstance(sha, str) or not re.fullmatch("[0-9a-f]{40}", sha):
        raise Drift(f"missing resolved commit for {tag}")
    base = f"{RAW}/{sha}/schemas/v1/"
    index_url = base + "index.json"
    home = Links(download(SITE + "/")[1]).anchors
    if (
        " ".join(home.get(index_url, "").split())
        != f"Core {version} schema index (JSON)"
    ):
        raise Drift(f"homepage must advertise Core {version} and its index at {sha}")
    schemas = document(index_url).get("schemas")
    if not isinstance(schemas, dict) or not schemas:
        raise Drift("released schema index has no schema entries")
    pages = {
        f"/{name}/v1": entity and f"{entity}.schema.json"
        for name, entity in OTHER_PAGES.items()
    }
    routes = {}
    paths = set()
    for item in schemas.values():
        if not isinstance(item, dict):
            raise Drift("invalid release schema entry")
        path = item.get("path", "")
        if not isinstance(path, str) or not re.fullmatch(
            r"[a-z0-9_-]+\.schema\.json", path
        ):
            raise Drift(f"invalid release schema path {path!r}")
        paths.add(path)
        if item.get("kind") == "predicate":
            uri = item.get("uri", "")
            if not isinstance(uri, str) or not re.fullmatch(
                re.escape(SITE) + r"/[a-z0-9-]+/v1", uri
            ):
                raise Drift(f"invalid released predicate URI {uri!r}")
            pages[uri.removeprefix(SITE)] = path
            if uri in routes:
                raise Drift(f"duplicate released predicate URI {uri}")
            routes[uri] = path
    if not routes:
        raise Drift("released schema index has no predicate entries")
    # Check newly advertised definition pages as well as those required today.
    for href in home:
        if re.fullmatch(r"/[a-z0-9-]+/v1/?", href):
            pages.setdefault(href.rstrip("/"), None)
    verified = set()
    for page, required in pages.items():
        if page not in home and page + "/" not in home:
            raise Drift(f"homepage is missing {page}")
        html = download(SITE + page + "/")[1]
        if (SITE + page).encode() not in html:
            raise Drift(f"{page}: reference page is missing its identifier")
        links = Links(html).anchors
        if required and base + required not in links:
            raise Drift(f"{page} is missing its released schema {required}")
        for href in links:
            if not href.endswith(".json"):
                continue
            filename = href.removeprefix(base)
            if not href.startswith(base) or (
                filename != "index.json" and filename not in paths
            ):
                raise Drift(f"{page} advertises a non-release schema {href}")
            if not document(href).get("$id"):
                raise Drift(f"{href}: missing schema identifier")
            verified.add(filename)
    for uri, path in routes.items():
        route = uri + ".schema.json"
        schema = document(base + path)
        if schema.get("$id") != route or document(route).get("$id") != route:
            raise Drift(f"{route}: schema identifier differs from released predicate")
        destination, body = download(route)
        allowed = (
            route,
            base + path,
            f"https://cdn.jsdelivr.net/npm/@intentsolutions/core@{version}/schemas/v1/{path}",
        )
        if destination not in allowed or body != download(base + path)[1]:
            raise Drift(f"{route}: destination or bytes differ from Core {version}")
    return f"Core {tag} ({sha}): {len(pages)} reference pages, {len(verified | {'index.json'})} schema downloads and {len(routes)} canonical routes verified"


if __name__ == "__main__":
    try:
        print(check(fetch))
    except (Drift, UnicodeError) as error:
        sys.exit(f"Evals registry freshness failed: {error}")
