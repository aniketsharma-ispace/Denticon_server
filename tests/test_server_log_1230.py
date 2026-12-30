"""
Server log (12/30): logs/server.log records every API request, each scrape
saved or refused, and the traceback of every crash, so an extension "Scrape
finished but was NOT sent to the server" (12/29) can be traced afterwards.
  * one line per API request: machine, method, path, answer, time taken;
    /api/health and non-API pages left out;
  * never a query string (member IDs and DOBs ride on /api/prefill);
  * a crash (here: the database locked) logged with its traceback, and the
    extension still gets the 500 it got before;
  * scrapes saved (id, client, carrier) and refused (the reason) logged,
    without the member ID or DOB;
  * the start line names the process and the commit;
  * tests that import main write no log.
Synthetic data only; the client's reader is faked.

Run:  python tests/test_server_log_1230.py
"""

import logging
import os
import sqlite3
import sys
import tempfile
import warnings

warnings.filterwarnings("ignore")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
TMP = tempfile.mkdtemp()
os.environ.setdefault("SCRAPE_DB", os.path.join(TMP, "scrapes.db"))

import main                                       # noqa: E402
from fastapi.testclient import TestClient         # noqa: E402

_failed = 0


def check(label, got, want):
    global _failed
    ok = got == want
    print(f"  [{'ok' if ok else 'FAIL'}] {label}")
    if not ok:
        _failed += 1
        print(f"         got  {got!r}\n         want {want!r}")


MEMBER, DOB = "W000111222", "02/03/1990"


class FakeReader:
    """A client's prefill module: reads any export as an Aetna one."""
    refuse = None

    def portal_values(self, data, network):
        if self.refuse:
            raise ValueError(self.refuse)
        return "aetna", {}, []

    def member_key(self, data):
        return data.get("member"), data.get("dob")


reader = FakeReader()
real_prefill_module, real_save = main._prefill_module, main.scrape_store.save
main._prefill_module = lambda client: ("smile_partners", reader)

print("── nothing written unless the server sets the log up ──")
api = TestClient(main.app, raise_server_exceptions=False)
api.get("/api/health")
check("importing main adds no file handler", [h for h in main.log.handlers if isinstance(h, logging.FileHandler)], [])
check("no logs/ file from a test", os.path.exists(os.path.join(TMP, "logs")), False)

print("── the server's log ──")
LOG = os.path.join(TMP, "logs", "server.log")
handler = main.setup_server_log(LOG)
main.log.info("server starting: pid %d, code %s", os.getpid(), main._code_version())

ok = api.post("/api/scrapes", json={"client": "smile_partners", "portal_data": {"member": MEMBER, "dob": DOB}})
check("scrape saved as before", (ok.status_code, ok.json().get("carrier")), (200, "aetna"))

reader.refuse = "No Sabrina rules for this portal export."
refused = api.post("/api/scrapes", json={"client": "smile_partners", "portal_data": {"member": MEMBER}})
reader.refuse = None
check("refusal as before (422 with its reason)", (refused.status_code, refused.json().get("detail")),
      (422, "No Sabrina rules for this portal export."))
nokey = api.post("/api/scrapes", json={"client": "smile_partners", "portal_data": {}})
check("no member ID or DOB: 422 as before", nokey.status_code, 422)


def locked(*args, **kwargs):
    raise sqlite3.OperationalError("database is locked")


main.scrape_store.save = locked
crash = api.post("/api/scrapes", json={"client": "smile_partners", "portal_data": {"member": MEMBER, "dob": DOB}})
main.scrape_store.save = real_save
check("a crash still answers 500 without a JSON detail (the extension's 'Server answered 500')",
      (crash.status_code, crash.headers.get("content-type", "").startswith("application/json")), (500, False))

api.get("/api/prefill", params=dict(member_id=MEMBER, dob=DOB, network="In", client="smile_partners", only_own="true"))
api.get("/api/health")
api.get("/")

handler.flush()
text = open(LOG, encoding="utf-8").read()
lines = text.splitlines()
check("start line: process and commit",
      any(f"server starting: pid {os.getpid()}, code " in l and not l.endswith("code ") for l in lines), True)
check("saved scrape: request line with machine, size, answer and time",
      any("testclient POST /api/scrapes 200 in " in l and l.endswith(" ms") for l in lines), True)
check("saved scrape: id, client and carrier",
      any(f"scrape {ok.json()['id']} saved (client smile_partners, aetna)" in l for l in lines), True)
check("refused scrape: reason logged",
      any("WARNING scrape refused (client smile_partners): No Sabrina rules for this portal export." in l
          for l in lines), True)
check("refused scrape without member ID or DOB: logged",
      any("scrape refused (client smile_partners, aetna): no member ID or DOB" in l for l in lines), True)
check("refusals: request lines say 422", sum("POST /api/scrapes 422 in " in l for l in lines), 2)
check("crash: CRASHED line with the error type",
      any("ERROR   testclient POST /api/scrapes CRASHED after " in l and l.endswith("(OperationalError)") for l in lines), True)
check("crash: traceback down to the database error",
      "Traceback (most recent call last)" in text and "sqlite3.OperationalError: database is locked" in text, True)
check("prefill request logged by path only", any("GET /api/prefill " in l for l in lines), True)
check("no member ID, DOB or query string anywhere in the log",
      (MEMBER in text, DOB in text, "1990" in text, "member_id=" in text, "?" in text), (False,) * 5)
check("/api/health and pages left out", ("/api/health" in text, "GET / " in text), (False, False))

print("── the log file ──")
check("a new file each midnight, the last 14 kept", (handler.when, handler.backupCount), ("MIDNIGHT", 14))
check("the server's own log is logs/server.log, which git ignores",
      os.path.relpath(main.SERVER_LOG, main.BASE_DIR).replace("\\", "/"), "logs/server.log")

main.log.removeHandler(handler)
handler.close()
main._prefill_module = real_prefill_module

print("all passed" if not _failed else f"{_failed} failed")
sys.exit(1 if _failed else 0)
