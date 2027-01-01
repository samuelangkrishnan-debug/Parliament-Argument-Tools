"""The two reasoning tools with a scripted model, on a made-up speech. Run: python3 -m tests.test_reason"""
import json
import re
import tempfile
import threading
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

from premise_builder.app import handler, page
from premise_builder.engine import BY_ID, TYPES, Engine

SPEECH = ("Families in this country are struggling. Food prices are up twelve per cent this year, and wages have barely moved. "
          "The government could help them tomorrow by cutting the fuel levy. Everyone uses fuel, whether they drive or not, because it is "
          "in the price of everything we buy. The Minister says the levy pays for road repairs. But we all know how much money this "
          "government wastes. I was elected to stand up for working people, and I will.")
P = lambda text, status, frm, q: {"text": text, "status": status, "from": frm, "question": q}
BRIEF = {"arguments": [
    {"claim": "We should cut the fuel levy to help families who are struggling", "from": [1, 3], "type": "result", "premises": [
        P("Cutting the levy would help struggling families", "backed", [3, 4], "How much of the price of everyday goods comes from fuel?"),
        P("Helping struggling families is worth doing", "stated", [1], "Which families is this meant to help most?"),
        P("What is lost by cutting the levy does not outweigh the help", "stated", [6], "What would pay for road repairs if the levy were cut?"),
        P("Nothing else available would help these families more", "none", [], "What other ways of helping these families did you consider?")]},
    {"claim": "Families in this country are struggling", "from": [1], "type": "sign", "premises": [
        P("Food prices are up twelve per cent and wages have barely moved", "stated", [2], "Where do the figures on prices and wages come from?"),
        P("Those figures would be unlikely if families were not struggling", "none", [], "How do these figures show how families are coping?"),
        P("No stronger evidence points the other way", "none", [], "What do other measures of family finances show?")]}]}
DEEP = {"claim": "x", "from": [], "type": "cause", "premises": [
    P("The levy would be cut", "stated", [3], "When would the levy be cut?"),
    P("A lower levy leads to lower prices for families", "backed", [4], "How does a lower levy reach the price families pay?"),
    P("Nothing stops the lower levy reaching families", "none", [], "What makes sure families see the saving?"),
    P("Prices would not have fallen just the same without it", "none", [], "What is expected to happen to fuel prices anyway?")]}


def fake(system, prompt, sample):
    retry = "previous answer had these problems" in prompt
    if "compare a list" in system:
        ids = re.findall(r'^(P\d+)\. "(.*)"$', prompt, re.M)
        m = [{"id": i, "status": "stated", "from": [6]} if "road" in t.lower() else {"id": i, "status": "backed", "from": [3, 4]} if "levy" in t.lower()
             else {"id": i, "status": "none", "from": []} for i, t in ids]
        return json.dumps({"matches": m if retry else m[1:], "leftover": [{"n": 2, "offers": "figures on prices"}, {"n": 4, "offers": "already used"}]})
    if "prepare a member" in system:
        bad = json.loads(json.dumps(BRIEF))
        bad["arguments"][0]["premises"].pop()                  # leaves out "nothing else would be better"
        return json.dumps(BRIEF if retry else bad)
    return json.dumps(DEEP)


def main():
    assert len(TYPES) == 7 and all(len(t["ask"]) >= 3 and len(t["premises"]) >= 3 for t in TYPES) and "result" in BY_ID
    e = Engine(cache=tempfile.mkdtemp(), fake=fake)
    r = e.match(SPEECH, "We should cut the fuel levy", [{"id": "a", "text": "The levy matters"}, {"id": "b", "text": "Families can cope with worse roads"}, {"id": "c", "text": "It is fair"}])
    assert [r["matches"][k]["status"] for k in "abc"] == ["backed", "stated", "none"] and len(r["sentences"]) == 7
    assert [x["n"] for x in r["leftover"]] == [2], r["leftover"]     # a sentence already matched is not a leftover
    b = e.brief(SPEECH)
    assert [len(a["premises"]) for a in b["arguments"]] == [4, 3]    # the missing premise was sent back for
    assert e.deeper(SPEECH, "x", "y")["type"] == "cause"

    srv = ThreadingHTTPServer(("127.0.0.1", 0), None)
    port = srv.server_address[1]
    srv.RequestHandlerClass = handler(e, port)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    get = lambda path, **k: urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{port}{path}", **k))
    assert b"Nothing found" in get("/think").read() and "/*TYPES*/" not in page("brief.html")
    J = {"Content-Type": "application/json"}
    assert json.loads(get("/api/brief", data=json.dumps({"text": SPEECH}).encode(), headers=J).read())["arguments"]
    for path, head, code in (("/api/brief", {"Content-Type": "text/plain"}, 403), ("/api/ask", J, 403), ("/api/brief", {**J, "Host": "evil.example"}, 403)):
        try:
            get(path, data=b"{}", headers=head)
            raise AssertionError(path + " was let through")
        except urllib.error.HTTPError as err:
            assert err.code == code, (path, err.code)
    srv.shutdown()
    print("test_reason: all checks passed")


if __name__ == "__main__":
    main()
