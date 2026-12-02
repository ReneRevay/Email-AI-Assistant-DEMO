"""Unit and contract tests of the monitoring and of the email assistant's status interface."""

import json
import socket
from datetime import datetime, timedelta, timezone
from pathlib import Path
from email import policy
from email.parser import BytesParser

import pytest

from inquiry_processing.status import StatusBoard, serve
from monitoring.application import Monitoring
from monitoring.contract import Contract
from monitoring.mailbox import Reply, build_message, new_message_id
from monitoring.network_client import NetworkClient, NoAnswer

REPO = Path(__file__).resolve().parents[2]
CONTRACT = Contract(REPO / "spec/contracts/approved")
CONFIG = json.loads((REPO / "config/monitoring.json").read_text(encoding="utf-8"))
T0 = datetime(2027, 4, 20, 8, 0, 0, tzinfo=timezone.utc)


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture
def status_server():
    board, port = StatusBoard(started_at=T0), free_port()
    server = serve(board, port, host="127.0.0.1")
    yield board, f"http://127.0.0.1:{port}/status"
    server.shutdown()


# --- status interface (API-InquiryProcessingStatus 0.1.0) ---

def test_status_right_after_start_matches_the_contract(status_server):  # D-2
    _, url = status_server
    status = NetworkClient(url, CONTRACT).status(10)
    assert status == {"startedAt": "2027-04-20T08:00:00Z", "lastCheckAt": None, "lastCheckOk": None,
                      "lastSuccessfulCheckAt": None, "lastError": None}


def test_status_after_checks_matches_the_contract(status_server):
    board, url = status_server
    board.record(True, at=T0 + timedelta(seconds=15))
    board.record(False, "IMAP: timed out", at=T0 + timedelta(seconds=30))
    status = NetworkClient(url, CONTRACT).status(10)
    assert CONTRACT.errors("Status", status) == []
    assert (status["lastSuccessfulCheckAt"], status["lastCheckOk"], status["lastError"]) == (
        "2027-04-20T08:00:15Z", False, "IMAP: timed out")


def test_no_server_means_no_answer():
    with pytest.raises(NoAnswer):
        NetworkClient(f"http://127.0.0.1:{free_port()}/status", CONTRACT).status(1)


def test_other_paths_are_not_served(status_server):
    _, url = status_server
    with pytest.raises(NoAnswer):
        NetworkClient(url.replace("/status", "/admin"), CONTRACT).status(5)


# --- configuration and emails (IFC-Monitoring 0.1.0) ---

def test_shipped_configuration_matches_the_contract_and_the_demo_values():
    assert CONTRACT.errors("MonitoringConfiguration", CONFIG) == []
    assert CONFIG["parameters"] == {"statusCheckIntervalSeconds": 30, "statusTimeoutSeconds": 10, "staleAfterSeconds": 60,
                                    "failedChecksBeforeFailure": 2, "testIntervalSeconds": 60, "replyTimeLimitSeconds": 45}


def test_message_id_and_messages_are_plain_utf8():
    message_id = new_message_id("monitoring@example.com")
    test = {"from": "monitoring@example.com", "to": "assistant@example.com", "subject": "Email Assistant Monitoring Test Email",
            "messageId": message_id, "body": CONFIG["testEmail"]["body"], "sentAt": "2027-04-20T08:00:00Z"}
    assert CONTRACT.errors("TestEmail", test) == []
    parsed = BytesParser(policy=policy.default).parsebytes(build_message(test).as_bytes())
    assert parsed["Message-ID"] == message_id and parsed.get_content_charset() == "utf-8"
    assert parsed.get_content().strip() == CONFIG["testEmail"]["body"]


# --- monitoring logic details ---

class Network:
    def __init__(self, status):
        self.answer = status

    def status(self, timeout):
        return self.answer


class Mailbox:
    def __init__(self):
        self.sent, self.reply = [], None

    def send(self, email):
        self.sent.append(email)

    def find_reply(self, message_id, since):
        return self.reply


def monitoring(tmp_path, status, clock):
    rules = tmp_path / "rules.json"
    rules.write_text(json.dumps({"system": {"monitoringTestReply": "Email Assistant\n Monitoring Test Email – OK"}}),
                     encoding="utf-8")
    mailbox = Mailbox()
    return Monitoring(CONFIG, Network(status), mailbox, CONTRACT, rules, "monitoring@example.com", "assistant@example.com",
                      "staff@example.com", clock=clock), mailbox


def test_freshly_started_assistant_is_measured_from_its_start(tmp_path):  # D-2
    now = [T0 + timedelta(seconds=50)]
    status = {"startedAt": "2027-04-20T08:00:00Z", "lastCheckAt": None, "lastCheckOk": None,
              "lastSuccessfulCheckAt": None, "lastError": None}
    m, _ = monitoring(tmp_path, status, lambda: now[0])
    m.status_check(now[0])
    assert m.failed_checks == 0
    now[0] = T0 + timedelta(seconds=70)
    m.status_check(now[0])
    assert m.failed_checks == 1


def test_reply_text_is_compared_with_collapsed_whitespace(tmp_path):  # D-5
    now = [T0]
    m, mailbox = monitoring(tmp_path, None, lambda: now[0])
    m.send_test(T0)
    mailbox.reply = Reply("Email Assistant Monitoring   Test Email – OK\n\n> quoted text", T0 + timedelta(seconds=12))
    now[0] = T0 + timedelta(seconds=15)
    m.evaluate_test(now[0])
    assert m.last_test_result == {"messageId": m.last_test_result["messageId"], "result": "passed", "repliedAfterSeconds": 12.0}


def test_late_reply_fails_the_test(tmp_path):  # BR-031
    now = [T0]
    m, mailbox = monitoring(tmp_path, None, lambda: now[0])
    m.send_test(T0)
    mailbox.reply = Reply("Email Assistant Monitoring Test Email – OK", T0 + timedelta(seconds=50))
    now[0] = T0 + timedelta(seconds=55)
    m.evaluate_test(now[0])
    assert m.last_test_result["result"] == "noReply" and m.response.active


def test_alert_texts_fill_the_placeholders(tmp_path):  # BR-034, D-6
    now = [T0]
    m, mailbox = monitoring(tmp_path, None, lambda: now[0])
    m._start_failure(m.response, "responseFailure", T0, "na testovací e-mail neprišla odpoveď do 45 sekúnd")
    now[0] = T0 + timedelta(minutes=5)
    m._end_failure(m.response, "responseRecovered", now[0])
    failure, recovered = mailbox.sent
    assert "od 20.04.2027 10:00:00" in failure["body"] and "neprišla odpoveď" in failure["body"]
    assert "od 20.04.2027 10:00:00 do 20.04.2027 10:05:00" in recovered["body"]
    assert all(CONTRACT.errors("AlertEmail", alert) == [] and "{" not in alert["body"] for alert in mailbox.sent)
