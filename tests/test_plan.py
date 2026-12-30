import importlib.machinery
import importlib.util
import os
import unittest

path = os.path.join(os.path.dirname(__file__), "..", "bin", "brew-intel-upgrade")
loader = importlib.machinery.SourceFileLoader("biu", path)
spec = importlib.util.spec_from_loader("biu", loader)
biu = importlib.util.module_from_spec(spec)
loader.exec_module(biu)
TAGS = ["sonoma", "sequoia", "all"]


def f(name, new, have=None, deps=(), req=False, tags=(), pinned=False, rev=0):
    return {"name": name, "versions": {"stable": new}, "revision": rev, "pinned": pinned,
            "dependencies": list(deps), "bottle": {"stable": {"files": {t: {} for t in tags}}},
            "installed": [{"version": have, "installed_on_request": req}] if have else []}


def plan(formulae, index=None, new=()):
    ix = {n: {"version": v} for n, v in (index or {}).items()}
    return biu.make_plan(formulae, {x["name"]: x for x in new}.__getitem__, ix, TAGS)


class Plan(unittest.TestCase):
    def test_sources_and_order(self):
        s, b, e = plan([f("eza", "1", "1", ["git2"], True, rev=1), f("git2", "2", "1", ["ssl"]),
                        f("fnm", "2", "1", req=True, tags=["sonoma"])],
                       {"eza": "1_1", "git2": "2", "ssl": "4"}, [f("ssl", "4")])
        self.assertEqual(s, [("ssl", "4", "ours"), ("git2", "2", "ours"), ("eza", "1_1", "ours"),
                             ("fnm", "2", "official")])
        self.assertEqual((b, e), ({}, []))

    def test_arm_bottle_or_old_index_is_not_enough(self):
        s, b, _ = plan([f("gh", "3", "2", req=True, tags=["arm64_sequoia"])], {"gh": "2"})
        self.assertEqual(s, [])
        self.assertIn("gh", b)

    def test_shared_dependency_waits(self):
        s, b, _ = plan([f("a", "2", "1", ["lib"], True), f("c", "2", "1", ["lib"], True),
                        f("lib", "2", "1"), f("z", "2", "1", req=True)],
                       {"c": "2", "lib": "2", "z": "2"})
        self.assertEqual(s, [("z", "2", "ours")])
        self.assertEqual(set(b), {"a", "c"})

    def test_pinned_current_and_extra(self):
        s, b, e = plan([f("p", "2", "1", req=True, pinned=True), f("ok", "1", "1", req=True),
                        f("ghc", "9", "8")], {"p": "2"})
        self.assertEqual((s, set(b), e), ([], {"p"}, ["ghc"]))


unittest.main()
