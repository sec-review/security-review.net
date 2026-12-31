"""Contract of the published site: complete in both languages, self-contained."""

import json
import tempfile
import unittest
from pathlib import Path

import build


class BuildTest(unittest.TestCase):
    """Build the real site, and check that the build refuses a broken one."""

    def test_every_page_exists_in_both_languages(self) -> None:
        """Each template gives an English and a French page, whose checks pass."""
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / "dist"
            build.build(output)
            self.assertIn("Contact: https://", (output / ".well-known" / "security.txt").read_text(encoding="utf-8"))
            english = {p.relative_to(output) for p in output.rglob("*.html") if "fr" not in p.relative_to(output).parts}
            french = {p.relative_to(output / "fr") for p in (output / "fr").rglob("*.html")}
            self.assertEqual(english, french)
            self.assertEqual(len(english), len(list((build.SOURCE / "pages").glob("*.html"))))

    def test_every_news_has_its_version(self) -> None:
        """News still waiting for their release ("next") are never published."""
        site = json.loads((build.SOURCE / "site.json").read_text(encoding="utf-8"))
        self.assertNotIn("next", [item["version"] for item in site["news"]])

    def test_check_refuses_a_broken_page(self) -> None:
        """A broken link, an untranslated marker or a third-party resource stops the build."""
        pages = {
            "broken link": '<a href="/missing/">x</a>',
            "leftover": "[[only English]]",
            "unknown anchor": '<a href="#missing">x</a>',
            "email address": '<a href="mailto:someone@example.com">x</a>',
            "another site": '<script src="https://cdn.example.com/a.js"></script>',
        }
        for problem, page in pages.items():
            with self.subTest(problem), tempfile.TemporaryDirectory() as folder:
                (Path(folder) / "index.html").write_text(page, encoding="utf-8")
                with self.assertRaisesRegex(build.BuildError, problem):
                    build.check(Path(folder))


if __name__ == "__main__":
    unittest.main()
