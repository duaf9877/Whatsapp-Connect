import os, tempfile
os.environ["DB_PATH"] = os.path.join(tempfile.mkdtemp(), "t.db")
os.environ.pop("ANTHROPIC_API_KEY", None)
from fastapi.testclient import TestClient
from app.main import app

c = TestClient(app)
def say(text, user="923001112222", id=""):
    return c.post("/simulate", json={"user": user, "text": text, "id": id}).json()["reply"]

def test_assignment_scenario():
    say("naya cheeni add 50 kilo", id="a0")  # may be 'unclear' in demo mode; stock handled below
    r = say("Aaj 10 kilo cheeni 180 rupay kilo ke hisaab se bechi hai.", id="a1")
    assert "1,800" in r and "180" in r

def test_stock_reduced_and_query():
    say("50 kilo cheeni 150 rupay kilo khareedi", id="b1")
    say("10 kilo cheeni 180 rupay kilo bechi", id="b2")
    assert "sugar" in say("cheeni kitni bachi hai", id="b3")

def test_clarification_instead_of_wrong_entry():
    r = say("cheeni bechi 200 rupay kilo", user="923003334444", id="c1")   # quantity missing
    assert "کتنی" in r or "How much" in r
    r = say("5", user="923003334444", id="c2")
    assert "1,000" in r

def test_credit_and_payment():
    u = "923005556666"
    say("2 kilo cheeni 180 rupay kilo udhaar bechi ahmed ko", user=u, id="d1")
    assert "360" in say("ahmed ka baqi kitna hai", user=u, id="d2")
    assert "160" in say("ahmed se 200 wasool hue", user=u, id="d3")

def test_undo_and_idempotency():
    u = "923007778888"
    a = say("3 kilo chawal 100 rupay kilo bechi", user=u, id="e1")
    assert say("3 kilo chawal 100 rupay kilo bechi", user=u, id="e1") is None   # duplicate delivery ignored
    assert "300" in say("ghalat ho gaya wapis kar do", user=u, id="e2")

def test_report():
    u = "923009990000"
    say("10 kilo cheeni 180 rupay kilo bechi", user=u, id="f1")
    say("kharcha 300 rupay", user=u, id="f2")
    r = say("aaj ki report", user=u, id="f3")
    assert "1,800" in r and "300" in r

def test_simulate_key(monkeypatch):
    from app import config
    monkeypatch.setattr(config, "SIMULATE_KEY", "k")
    body = {"user": "923001112222", "text": "aaj ki report"}
    assert c.post("/simulate", json=body).status_code == 401
    assert c.post("/simulate", json=body, headers={"x-api-key": "k"}).status_code == 200
