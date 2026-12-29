import importlib.util
import pathlib
import unittest

path = pathlib.Path(__file__).parents[1] / "skills/instabox-efficiency/scripts/audit.py"
spec = importlib.util.spec_from_file_location("audit", path)
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


def box(**changes):
    base = {"name": "a", "state": "running", "free": False, "autoSuspendAfterSeconds": 300, "deleteAt": "2027-01-01T00:00:00Z",
            "spec": {"vcpus": 4, "persistentDiskGiB": 20}}
    return {**base, **changes}


class Findings(unittest.TestCase):
    def test_a_well_set_up_box_has_none(self):
        self.assertEqual(audit.findings(box()), [])

    def test_each_kind_of_waste_is_named(self):
        notes = " ".join(audit.findings(box(state="suspended", autoSuspendAfterSeconds=1800, deleteAt=None)))
        for part in ("30 idle minutes", "holds 20 GiB", "no delete deadline"):
            self.assertIn(part, notes)
        self.assertIn("never pauses", " ".join(audit.findings(box(autoSuspendAfterSeconds=0))))
        self.assertIn("16 cores", " ".join(audit.findings(box(spec={"vcpus": 16}))))

    def test_spend_is_grouped_by_size_and_name(self):
        def used(name, cores, usd):
            return {"name": name, "runningSeconds": 10, "vcpuSeconds": 10 * cores, "computeUSD": usd}
        sizes, names = audit.by_box([used("ci-1", 16, 2.0), used("ci-2", 16, 1.0), used("docs", 2, 0.5), {"name": "x", "runningSeconds": 0}])
        self.assertEqual(sizes[16], [2, 3.0])
        self.assertEqual(names["ci"], [2, 3.0])
        self.assertNotIn("x", names)


if __name__ == "__main__":
    unittest.main()
