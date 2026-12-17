from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from survey import compare_skeleton, discover, state_issues


class SurveyTests(unittest.TestCase):
    def setUp(self):
        workspace = TemporaryDirectory()
        self.addCleanup(workspace.cleanup)
        self.root = Path(workspace.name)
        self.home = self.root / "home"
        self.base = self.root / "skel"
        self.home.mkdir()
        self.base.mkdir()

    def test_content_and_missing(self):
        for name in ["a", "b", "c"]:
            (self.base / name).write_text("x")
        (self.home / "a").write_text("x")
        (self.home / "b").write_text("y")
        (self.base / "d").symlink_to("a")
        (self.home / "d").symlink_to("b")
        counts, changes = compare_skeleton(self.base, self.home)
        self.assertEqual(counts, {"一致": 1, "内容差異": 1, "未配置": 1, "リンク差異": 1})
        self.assertEqual(len(changes), 3)

    def test_new_files_without_following_links(self):
        folder = self.home / ".local/bin"
        folder.mkdir(parents=True)
        (folder / "helper").touch()
        (folder / "old.bak").touch()
        (folder / "external").symlink_to(self.base)
        (self.base / "ignored").touch()
        self.assertEqual(list(discover(self.home, self.base, self.root / "parts")),
                         [".local/bin/external", ".local/bin/helper"])

    def test_profile_and_workspace(self):
        (self.home / "powerprofiles").mkdir()
        (self.home / "powerprofiles/ac").write_text("power-saver\n")
        (self.home / "powerprofiles/battery").write_text("balanced")
        (self.home / "workspace-layouts").mkdir()
        (self.home / "workspace-layouts/7.lua").touch()
        issues = list(state_issues(self.home))
        self.assertNotIn("powerprofiles/ac", issues)
        self.assertIn("powerprofiles/battery", issues)
        self.assertIn("追加レイアウト 7.lua", issues)
        self.assertIn("workspace-layouts/4.lua", issues)


if __name__ == "__main__":
    unittest.main()
