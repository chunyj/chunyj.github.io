"""Run with python3 scripts/resume/test_resume.py [resume.tex extracted.txt] from the repository root."""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from io import BytesIO
import yaml
import metrics
import resume

source, text = (Path(p).read_text() for p in sys.argv[1:]) if len(sys.argv) == 3 else (None, None)


class ResearchTests(unittest.TestCase):
    def test_google(self):
        table = [{k: {"all": n}} for k, n in
                 [("citations", 41), ("h_index", 3), ("i10_index", 2)]]
        result = metrics.metrics({"cited_by": {"table": table}}, True)
        self.assertEqual(result["i10_index"], 2)
        self.assertEqual(result["source"], "Google Scholar")

    def test_semantic(self):
        result = metrics.metrics({"authorId": "2350512621", "hIndex": 2, "citationCount": 12}, False)
        self.assertEqual(result["citations"], 12)
        self.assertNotIn("i10_index", result)

    def test_malformed(self):
        for author, count in [("wrong", 80), ("2350512621", None), ("2350512621", -1)]:
            with self.assertRaises(ValueError):
                metrics.metrics({"authorId": author, "citationCount": count, "hIndex": 1}, False)

    def test_cached(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {"SERPAPI_KEY": ""}):
            old = Path.cwd()
            try:
                os.chdir(tmp)
                Path("_data").mkdir()
                path = Path("_data/research_metrics.json")
                path.write_text(json.dumps({"citations": 12}))
                with patch("urllib.request.urlopen", return_value=BytesIO(b'{}')):
                    with self.assertRaises(KeyError):
                        metrics.main()
                self.assertEqual(json.loads(path.read_text()), {"citations": 12})
            finally:
                os.chdir(old)


@unittest.skipUnless(source and text, "Supply resume.tex and plain text from the PDF")
class ResumeTests(unittest.TestCase):
    def test_pdf(self):
        resume.check(text)
        for change in ["", text.replace("chunyj@uci.edu", "missing"),
                       text.replace("Google Scholar", "§ Google Scholar"),
                       text.replace("SKILLS", "missing")]:
            with self.assertRaises(ValueError):
                resume.check(change)

    def test_online(self):
        current = yaml.safe_load(Path("_data/cv.yml").read_text())
        new = resume.convert(source, current)
        self.assertEqual(resume.convert(source, new), new)
        for section in new:
            self.assertTrue(section["contents"])
        self.assertIn("Microsoft Research", str(new))
        with self.assertRaises(ValueError):
            resume.convert(source.replace("{Skills}", "{Unknown}"), current)


if __name__ == "__main__":
    unittest.main(argv=sys.argv[:1])
