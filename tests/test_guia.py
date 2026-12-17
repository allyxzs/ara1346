import json
import os
import sys
import threading
import unittest
import urllib.request
import urllib.error

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from guia_teatro.core import GuideError, chart_svg, demo, era_of, guide, guide_input, score_stop
from guia_teatro.server import make_server
from guia_teatro.web import PAGE

ROOT = os.path.join(os.path.dirname(__file__), "..")


def stop(sid, **over):
    base = {"id": sid, "name": f"Stop {sid}", "year": 1960, "minutes": 30,
            "interest": 50, "themes": [], "accessible": True}
    base.update(over)
    return base


class CoreTests(unittest.TestCase):
    def test_score_theme_bonus_capped(self):
        s = stop("A", interest=90, themes=["tragedy", "backstage"])
        score, matches = score_stop(s, ["Tragedy", "backstage"])
        self.assertEqual(matches, 2)
        self.assertEqual(score, 100)
        score, matches = score_stop(s, [])
        self.assertEqual((score, matches), (90, 0))

    def test_era_bands(self):
        self.assertEqual(era_of(1911), "classic")
        self.assertEqual(era_of(1968), "modern")
        self.assertEqual(era_of(2016), "contemporary")

    def test_budget_greedy_by_efficiency(self):
        stops = [stop("LONG", minutes=120, interest=100),
                 stop("S1", minutes=30, interest=80),
                 stop("S2", minutes=30, interest=79)]
        r = guide(stops, budget_minutes=60)
        self.assertEqual(sorted(r["summary"]["route"]), ["S1", "S2"])
        self.assertEqual(r["summary"]["usedMinutes"], 60)
        self.assertEqual(r["summary"]["remainingMinutes"], 0)

    def test_route_chronological_waitlist_after(self):
        stops = [stop("NEW", year=2010), stop("OLD", year=1920),
                 stop("MID", year=1970), stop("OUT", year=1930, minutes=240, interest=10)]
        r = guide(stops, budget_minutes=90)
        self.assertEqual(r["summary"]["route"], ["OLD", "MID", "NEW"])
        self.assertEqual(r["items"][-1]["label"], "waitlist")

    def test_validation(self):
        with self.assertRaises(GuideError):
            guide([stop("A"), stop("A")])
        with self.assertRaises(GuideError):
            guide([stop("A", minutes=2)])
        with self.assertRaises(GuideError):
            guide([stop("A", interest=101)])
        with self.assertRaises(GuideError):
            guide([stop("A")], budget_minutes=5)
        with self.assertRaises(GuideError):
            guide([])
        with self.assertRaises(GuideError):
            guide_input(42)

    def test_bare_array_defaults(self):
        r = guide_input([stop("A")])
        self.assertEqual(r["summary"]["budgetMinutes"], 180)

    def test_demo_deterministic(self):
        a, b = demo(), demo()
        self.assertEqual(a, b)
        self.assertEqual(a["summary"]["count"], 8)
        self.assertLessEqual(a["summary"]["usedMinutes"], 180)
        self.assertEqual(a["referenceDate"], "2026-12-17")

    def test_chart_deterministic(self):
        svg = chart_svg()
        self.assertEqual(svg, chart_svg())
        self.assertTrue(svg.startswith("<svg"))
        self.assertIn("Theatre Guide", svg)


class I18nTests(unittest.TestCase):
    def dictionaries(self):
        start = PAGE.index('<script id="i18n-data" type="application/json">') + len(
            '<script id="i18n-data" type="application/json">')
        end = PAGE.index("</script>", start)
        return json.loads(PAGE[start:end])

    def test_dictionaries_same_keys(self):
        d = self.dictionaries()
        self.assertEqual(sorted(d), ["en", "es", "pt"])
        self.assertEqual(sorted(d["pt"]), sorted(d["en"]))
        self.assertEqual(sorted(d["es"]), sorted(d["en"]))
        for lang in d:
            for key, value in d[lang].items():
                self.assertTrue(value.strip(), f"{lang}.{key} empty")

    def test_selector_default_localstorage_no_cdn(self):
        for lang in ("en", "pt", "es"):
            self.assertIn(f'data-lang="{lang}"', PAGE)
        self.assertIn('localStorage.getItem("ara1346-lang") || "en"', PAGE)
        self.assertIn('localStorage.setItem("ara1346-lang"', PAGE)
        self.assertIn('<html lang="en">', PAGE)
        self.assertNotIn("https://", PAGE)
        self.assertNotIn("http://", PAGE.replace("http://127.0.0.1", ""))

    def test_readmes_link_each_other(self):
        files = ["README.md", "README.pt-BR.md", "README.es.md"]
        for name in files:
            with open(os.path.join(ROOT, name), encoding="utf-8") as fh:
                text = fh.read()
            for other in files:
                if other != name:
                    self.assertIn(other, text[:1200], f"{name} must link {other}")
            self.assertIn("assets/demo.gif", text)
            self.assertIn("127.0.0.1:13460", text)


class ServerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = make_server(0)
        cls.port = cls.server.server_address[1]
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()

    def get(self, path):
        with urllib.request.urlopen(f"http://127.0.0.1:{self.port}{path}") as r:
            return r.status, r.read().decode("utf-8")

    def test_health(self):
        status, body = self.get("/api/health")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body), {"ok": True, "agente": "ara1346", "porta": 13460})

    def test_demo_and_page(self):
        _, body = self.get("/api/demo")
        self.assertEqual(json.loads(body)["summary"]["count"], 8)
        _, page = self.get("/")
        self.assertIn("ARA 1346", page)

    def test_post_guide_and_errors(self):
        payload = json.dumps({"budgetMinutes": 60, "stops": [stop("A")]}).encode()
        req = urllib.request.Request(f"http://127.0.0.1:{self.port}/api/guide",
                                     data=payload, headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req) as r:
            self.assertEqual(json.loads(r.read())["summary"]["included"], 1)
        bad = urllib.request.Request(f"http://127.0.0.1:{self.port}/api/guide",
                                     data=b"{nope", headers={"Content-Type": "application/json"})
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            urllib.request.urlopen(bad)
        self.assertEqual(ctx.exception.code, 400)


if __name__ == "__main__":
    unittest.main()
