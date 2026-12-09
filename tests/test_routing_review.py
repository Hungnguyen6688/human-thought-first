import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from router import route, readiness, GENRES
from review import release_gate
class RoutingTests(unittest.TestCase):
    def test_objective(self):
        self.assertFalse(route("objective", personal=True)["interview"])
    def test_audit(self):
        self.assertFalse(route("literary", "AUDIT", True)["write"])
    def test_ready(self):
        self.assertFalse(route("reflection", "QUICK", True, True)["interview"])
    def test_all_genres(self):
        for genre in GENRES:
            self.assertTrue(route(genre)["source_first"])
    def test_readiness(self):
        self.assertEqual(readiness(True, False, True, True, True, True), "SOURCE_PENDING")
        self.assertEqual(readiness(True, True, True, False, False, True), "USER_VIEW_UNKNOWN")
        self.assertEqual(readiness(True, True, True, True, True, True), "DRAFT_READY")
class ReviewTests(unittest.TestCase):
    def test_unconfirmed(self):
        r = release_gate([{"claim_id":"1","first_person":True,"adoption_status":"AI_SUGGESTION"}], [])
        self.assertEqual(r["status"], "REVIEW_REQUIRED")
    def test_rejected(self):
        r = release_gate([{"claim_id":"1","adoption_status":"REJECTED","draft_location":"p1"}], [], 3)
        self.assertEqual(r["status"], "LIMIT_REACHED")
    def test_unsupported(self):
        self.assertTrue(release_gate([{"claim_id":"1","verification_status":"NEEDS_SOURCE","presented_as_fact":True}], [])["blockers"])
    def test_ready(self):
        self.assertEqual(release_gate([], [])["status"], "REVIEW_REQUIRED")
        self.assertEqual(release_gate([], [], requirements={"required_critics": [], "claims_required": False, "evidence_required": False})["status"], "FINAL_READY")
    def test_stale_review(self):
        self.assertEqual(release_gate([], [], requirements={"required_critics": ["meaning"], "claims_required": False, "evidence_required": False}, completed={"meaning": "old"}, draft_revision="new")["status"], "REVIEW_REQUIRED")
    def test_major(self):
        f = {"critic_type":"logic","severity":"MAJOR","resolution_status":"OPEN","draft_location":"p1","issue_description":"Causal leap"}
        self.assertEqual(release_gate([], [f,f])["status"], "REVIEW_REQUIRED")
        self.assertEqual(len(release_gate([], [f,f])["unresolved"]), 1)
