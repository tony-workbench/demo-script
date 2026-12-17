import unittest

import engine


class RegressionTests(unittest.TestCase):
    def test_exclude_nested_future(self):
        self.assertEqual(
            engine.features(
                "# Roadmap\n## Cloud\n- Sync data\n# Today\n- Export pages"
            ),
            {5: "Export pages"},
        )

    def test_comments_preserve_lines(self):
        self.assertEqual(
            engine.features(
                "<!--\nPublish secrets\n-->\n> False example\nSearch by title"
            ),
            {5: "Search by title"},
        )

    def test_badge_does_not_hide_project(self):
        source = "# App [![license](badge)](license)\nSearch your files\n## License\nPrivate license text"
        self.assertEqual(engine.features(source), {2: "Search your files"})
