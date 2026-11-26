import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import audit  # noqa: E402


def row(rid, route, automated, review="", final=None):
    return {"record_id": rid, "route": route, "automated": automated, "review": review,
            "final": final or ("exclude" if automated == "exclude" else "include")}


class Frames(unittest.TestCase):
    def test_automated_exclusions_only(self):
        rows = [row("PM1", "all_exclude", "exclude"), row("PM2", "all_exclude", "exclude", review="exclude"),
                row("PM3", "adjudicated", "exclude"), row("PM4", "third_kept", "exclude"),
                row("PM5", "third_kept", "PI", review="exclude"), row("PM6", "adjudicated", "include"),
                row("PM7", "agree_include", "include"), row("PM8", "both_exclude", "exclude")]
        self.assertEqual(audit.frames(rows), {"all_three_excluded": ["PM1"], "adjudicator_excluded": ["PM3", "PM4"]})


class Draw(unittest.TestCase):
    def test_logged_method(self):
        ids = ["PM%03d" % i for i in range(300)]
        self.assertEqual(audit.draw(list(reversed(ids)), 200), random.Random(20261005).sample(sorted(ids), 200))
        self.assertEqual(sorted(audit.draw(ids[:30], 50)), ids[:30])  # all of them when the frame is smaller


if __name__ == "__main__":
    unittest.main()
