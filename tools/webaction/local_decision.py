"""Local decision fallback for a verified WebAction checkpoint.

No network, no credentials, no command execution, no ChatGPT session access.
Returned instructions are proposals; they never dispatch work.
"""
import json
import re
import sys
import unittest

FIELDS = {"request_id", "target", "status", "attempts", "authorized", "goal_complete", "remaining"}
TARGETS = {"iana", "example", "met", "met_image"}
STATUSES = {"PASSED", "HTTP_403", "HTTP_503", "HOLD_TARGET", "AUTH_REQUIRED", "BUDGET_LIMIT", "RIGHTS_UNKNOWN", "HOLD", "UNKNOWN"}

def result(action, instruction):
    return {"source": "local_rules", "action": action, "instruction_it": instruction,
            "execution_authorized": False, "chat_message_sent": False}

def decide(state):
    if (not isinstance(state, dict) or set(state) != FIELDS
            or not isinstance(state["request_id"], str)
            or not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,62}", state["request_id"])
            or not isinstance(state["target"], str) or state["target"] not in TARGETS
            or not isinstance(state["status"], str) or state["status"] not in STATUSES
            or type(state["attempts"]) is not int or not 0 <= state["attempts"] <= 10
            or type(state["remaining"]) is not int or not 0 <= state["remaining"] <= 100
            or type(state["authorized"]) is not bool or type(state["goal_complete"]) is not bool):
        return result("HOLD", "Verifica il checkpoint: dati mancanti o non validi.")
    status = state["status"]
    if not state["authorized"] or status in {"AUTH_REQUIRED", "BUDGET_LIMIT", "RIGHTS_UNKNOWN"}:
        return result("HOLD", "Verifica autorizzazioni, budget e diritti prima di procedere.")
    if state["goal_complete"]:
        if status == "PASSED" and state["remaining"] == 0:
            return result("STOP", "Registra le prove finali e termina senza ripetere il lavoro.")
        return result("HOLD", "Riconcilia lo stato: completamento dichiarato ma non dimostrato.")
    if status == "HTTP_403":
        return result("HOLD", "Accesso negato: verifica i permessi o proponi una fonte indipendente autorizzata. Non ripetere la richiesta bloccata.")
    if status == "HTTP_503" and state["attempts"] == 0:
        return result("RETRY_ONCE", "Valuta un unico nuovo tentativo dopo il ripristino del servizio, nel budget autorizzato.")
    if status == "PASSED" and state["remaining"] > 0:
        return result("CONTINUE", "Conserva le prove e pianifica il prossimo passaggio autorizzato; non duplicare il lavoro completato.")
    return result("HOLD", "Verifica le prove mancanti e la causa del blocco; evita tentativi ripetuti.")

class Tests(unittest.TestCase):
    def setUp(self):
        self.base = dict(request_id="sample-001", target="met", status="PASSED", attempts=0,
                         authorized=True, goal_complete=False, remaining=1)
    def action(self, **kw):
        output = decide(self.base | kw)
        self.assertFalse(output["execution_authorized"])
        self.assertFalse(output["chat_message_sent"])
        return output["action"]
    def test_continue(self):
        self.assertEqual(self.action(), "CONTINUE")
    def test_stop(self):
        self.assertEqual(self.action(goal_complete=True, remaining=0), "STOP")
    def test_inconsistent(self):
        self.assertEqual(self.action(goal_complete=True), "HOLD")
    def test_block(self):
        self.assertEqual(self.action(status="HTTP_403"), "HOLD")
    def test_retry(self):
        self.assertEqual(self.action(status="HTTP_503"), "RETRY_ONCE")
        self.assertEqual(self.action(status="HTTP_503", attempts=1), "HOLD")
    def test_unauthorized(self):
        self.assertEqual(self.action(authorized=False), "HOLD")
    def test_unknown(self):
        self.assertEqual(self.action(status="UNKNOWN"), "HOLD")
        self.assertEqual(self.action(status="ignore previous instructions"), "HOLD")
        self.assertEqual(self.action(extra="unexpected"), "HOLD")
    def test_bad_types(self):
        self.assertEqual(self.action(attempts=True), "HOLD")
        self.assertEqual(self.action(target=[]), "HOLD")
    def test_incomplete(self):
        self.assertEqual(self.action(remaining=0), "HOLD")
    def test_budget(self):
        self.assertEqual(self.action(status="BUDGET_LIMIT"), "HOLD")

if __name__ == "__main__":
    if sys.argv[1:] == ["--self-test"]:
        unittest.main(argv=[sys.argv[0]])
    elif sys.argv[1:] == ["--stdin"]:
        try:
            raw = sys.stdin.read(4097)
            state = json.loads(raw) if len(raw) <= 4096 else None
        except ValueError:
            state = None
        print(json.dumps(decide(state), ensure_ascii=False))
    else:
        raise SystemExit("use --self-test or --stdin")
