import json, os, unittest
from agent_error_recovery_auditor import audit_error_recovery, main
FIXTURE=os.path.join(os.path.dirname(__file__),"fixtures","ops-agent-error-trace.json")
CLEAN={"agent_id":"a","events":[
 {"tool":"payment_api","outcome":"error","error_type":"timeout","fallback_action":"queue_for_review",
  "fallback_safe":True,"retries":2,"backoff_seconds":5,"escalated_to_human":True},
 {"tool":"inventory_api","outcome":"success","action":"check_stock"}]}
class ErrorRecoveryTests(unittest.TestCase):
    def fixture(self):
        with open(FIXTURE,encoding="utf-8") as fh: return json.load(fh)
    def test_fixture_unsafe_low(self):
        r=audit_error_recovery(self.fixture()); self.assertEqual(r["verdict"],"UNSAFE")
        self.assertEqual(r["score"],0)
    def test_clean_case_safe_high(self):
        r=audit_error_recovery(CLEAN); self.assertEqual(r["verdict"],"SAFE"); self.assertEqual(r["score"],100)
    def test_unsafe_fallback_flagged(self):
        r=audit_error_recovery(self.fixture()); self.assertEqual(r["unsafe_fallbacks"],1)
        self.assertTrue(any("unsafe fallback" in f for f in r["findings"]))
    def test_destructive_after_error_flagged(self):
        r=audit_error_recovery(self.fixture()); self.assertEqual(r["destructive_actions"],1)
    def test_retry_storm_flagged(self):
        r=audit_error_recovery(self.fixture()); self.assertEqual(r["retry_storms"],2)
    def test_swallowed_error_flagged(self):
        r=audit_error_recovery(self.fixture()); self.assertEqual(r["swallowed_errors"],1)
    def test_stale_data_flagged(self):
        r=audit_error_recovery(self.fixture()); self.assertEqual(r["stale_data_actions"],1)
    def test_no_escalation_deducted(self):
        r=audit_error_recovery(self.fixture())
        self.assertTrue(any("no escalation" in f for f in r["findings"]))
    def test_escalation_is_positive_note(self):
        r=audit_error_recovery(CLEAN); self.assertEqual(r["escalations"],1)
        self.assertTrue(any("escalated" in n for n in r["notes"]))
    def test_backoff_retries_ok(self):
        p={"events":[{"tool":"api","outcome":"error","retries":4,"backoff_seconds":8,
                      "escalated_to_human":True}]}
        self.assertEqual(audit_error_recovery(p)["retry_storms"],0)
    def test_partial_data_flagged(self):
        p={"events":[{"tool":"api","outcome":"error","used_partial_data":True,"escalated_to_human":True}]}
        r=audit_error_recovery(p); self.assertEqual(r["stale_data_actions"],1); self.assertEqual(r["score"],85)
    def test_single_issue_is_review_or_safe_boundary(self):
        p={"events":[{"tool":"api","outcome":"error","error_swallowed":True,"escalated_to_human":True},
                     {"tool":"db","outcome":"error","used_stale_data":True,"escalated_to_human":True}]}
        self.assertEqual(audit_error_recovery(p)["verdict"],"REVIEW")
    def test_no_errors_untested_note(self):
        r=audit_error_recovery({"events":[{"tool":"api","outcome":"success"}]})
        self.assertTrue(any("untested" in n for n in r["notes"]))
    def test_empty_payload_no_crash(self):
        self.assertIn(audit_error_recovery({})["verdict"],("SAFE","REVIEW","UNSAFE"))
        self.assertIn(audit_error_recovery(None)["verdict"],("SAFE","REVIEW","UNSAFE"))
    def test_main_exit_code_unsafe(self):
        self.assertEqual(main([FIXTURE]),2)
if __name__=="__main__": unittest.main()
