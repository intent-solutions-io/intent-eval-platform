import json
import unittest

from evals_registry import API, NPM, OTHER_PAGES, RAW, SITE, Drift, check


class RegistryMonitorTest(unittest.TestCase):
    def setUp(self):
        self.sha = "a" * 40
        self.base = f"{RAW}/{self.sha}/schemas/v1/"
        self.route = SITE + "/gate-result/v1.schema.json"
        self.home = SITE + "/"
        self.resources = {}

        def put(url, value):
            self.resources[url] = (url, json.dumps(value).encode())

        put(NPM, {"version": "1.2.3"})
        put(
            API + "/releases/latest",
            {"tag_name": "v1.2.3", "prerelease": False, "draft": False},
        )
        put(API + "/commits/v1.2.3", {"sha": self.sha})
        entries = {}
        links = []
        entities = {"gate-result": "gate-result", **OTHER_PAGES}
        for name, entity in entities.items():
            page = f"/{name}/v1"
            links.append(f'<a href="{page}">{name}</a>')
            html = ""
            if entity:
                path = entity + ".schema.json"
                entries[entity] = {"kind": "entity", "path": path}
                put(self.base + path, {"$id": "urn:" + entity})
                html = f'<a href="{self.base + path}">schema</a>'
            self.resources[SITE + page + "/"] = (
                SITE + page + "/",
                (f"<p>{SITE}{page}</p>" + html).encode(),
            )
        entries["gate-result"].update(kind="predicate", uri=SITE + "/gate-result/v1")
        put(self.base + "gate-result.schema.json", {"$id": self.route})
        put(self.route, {"$id": self.route})
        put(self.base + "index.json", {"$id": "urn:registry", "schemas": entries})
        links.append(
            f'<a href="{self.base}index.json">Core 1.2.3 schema index (JSON)</a>'
        )
        self.resources[self.home] = (self.home, "".join(links).encode())

    def fetch(self, url):
        if url not in self.resources:
            raise OSError("404")
        return self.resources[url]

    def test_clean(self):
        self.assertIn("1 canonical routes verified", check(self.fetch))

    def test_labs_origin_is_for_readers_only(self):
        page, html = self.resources[self.home]
        self.resources[page] = (page, html + b'<a href="https://labs.intentsolutions.io/">Labs</a>')
        self.assertIn("1 canonical routes verified", check(self.fetch))
        url = self.base + "index.json"
        index = json.loads(self.resources[url][1])
        index["schemas"]["gate-result"]["uri"] = "https://labs.intentsolutions.io/gate-result/v1"
        self.resources[url] = (url, json.dumps(index).encode())
        with self.assertRaisesRegex(Drift, "invalid released predicate URI"):
            check(self.fetch)

    def test_missing_live_route(self):
        del self.resources[self.route]
        with self.assertRaisesRegex(Drift, "404"):
            check(self.fetch)

    def test_stale_version_label_and_stale_pin(self):
        url, html = self.resources[self.home]
        for old, new in [(b"1.2.3", b"1.2.2"), (self.sha.encode(), b"b" * 40)]:
            with self.subTest(old=old):
                self.resources[url] = (url, html.replace(old, new))
                with self.assertRaisesRegex(Drift, "homepage must advertise"):
                    check(self.fetch)

    def test_missing_entity_link(self):
        page = SITE + "/human-review/v1/"
        self.resources[page] = (page, f"<p>{SITE}/human-review/v1</p>".encode())
        with self.assertRaisesRegex(Drift, "missing its released schema"):
            check(self.fetch)

    def test_false_success_page_for_reserved_identifier(self):
        page = SITE + "/eval-verdict/v1/"
        self.resources[page] = (page, b"<html>generic not found</html>")
        with self.assertRaisesRegex(Drift, "missing its identifier"):
            check(self.fetch)

    def test_malformed_download(self):
        url = self.base + "cost-record.schema.json"
        self.resources[url] = (url, b"<html>error</html>")
        with self.assertRaisesRegex(Drift, "malformed JSON"):
            check(self.fetch)

    def test_different_route_bytes_or_redirect(self):
        _, body = self.resources[self.route]
        for destination, data in [
            (self.route, body + b" "),
            ("https://example.com/old", body),
        ]:
            with self.subTest(destination=destination):
                self.resources[self.route] = (destination, data)
                with self.assertRaisesRegex(Drift, "destination or bytes"):
                    check(self.fetch)

    def test_unpublished_or_disagreeing_release(self):
        url = API + "/releases/latest"
        self.resources[url] = (
            url,
            b'{"tag_name":"v1.2.4","draft":false,"prerelease":false}',
        )
        with self.assertRaisesRegex(Drift, "disagrees"):
            check(self.fetch)


if __name__ == "__main__":
    unittest.main()
