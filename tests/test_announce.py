"""Contract of the announcement of a release."""

import unittest

import announce

SITE = {
    "version": "1.9.0",
    "repository": "https://example.com",
    "news": [
        {"version": "next", "text": "a"},
        {"version": "1.9.0", "text": "b"},
        {"version": "1.8.0", "text": "c"},
    ],
}


class AnnounceTest(unittest.TestCase):
    """Give its number to the next version, once."""

    def test_the_news_get_the_version(self) -> None:
        """The prepared news take the version, the oldest ones leave, the rest is kept."""
        site = announce.announce(SITE, "1.10.0")
        self.assertEqual(site["version"], "1.10.0")
        self.assertEqual(site["news"], [{"version": "1.10.0", "text": "a"}, {"version": "1.9.0", "text": "b"}])
        self.assertEqual(site["repository"], SITE["repository"])
        self.assertEqual(announce.announce(site, "1.10.0"), site)

    def test_refuses_another_version(self) -> None:
        """An older version, a pre-release or any other text changes nothing."""
        for version in ("1.8.9", "1.10.0rc1", "v1.10.0", "1.10.0\n", ""):
            with self.subTest(version), self.assertRaises(ValueError):
                announce.announce(SITE, version)


if __name__ == "__main__":
    unittest.main()
