import tempfile
from pathlib import Path

import app

tmp = Path(tempfile.mkdtemp())
app.STORE, app.PHOTOS = tmp / "recipes.json", tmp / "photos"  # never the real cookbook
app.data, app.undo = app.copy.deepcopy(app.EMPTY), None


def refused(change):
    before = app.json.dumps(app.data["recipes"])
    assert app.change_all([change]) == (0, 1), change
    assert app.json.dumps(app.data["recipes"]) == before, "a refused change must change nothing"


SOUP = {"op": "add", "title": " Bramboračka ", "minutes": 40, "protein": 8, "photo": "potato soup", "steps": ["Uvař {200 ml} vody."],
        "ingredients": [{"name": "brambory", "amount": 200, "unit": "g", "aisle": "Zelenina a ovoce"}, {"name": "sůl", "aisle": "Trvanlivé a pečivo"}]}
assert app.change_all([SOUP, {**SOUP, "title": "Kaše", "portions": 2, "ingredients": [{"name": "Brambory", "amount": 300, "unit": "g", "aisle": "Maso a ryby"}]}]) == (2, 0)
mash, soup = app.data["recipes"]
assert (soup["title"], soup["portions"], mash["portions"]) == ("Bramboračka", 0, 2), "the newest recipe comes first"
assert mash["ingredients"][0]["name"] == "brambory" and app.data["aisles"] == {"brambory": "Zelenina a ovoce", "sůl": "Trvanlivé a pečivo"}, "one name and one aisle for one thing"
assert soup["ingredients"][1] == {"name": "sůl"}

for bad in ({"op": "add", "title": "x"}, {**SOUP, "ingredients": []}, {**SOUP, "ingredients": [{"name": "x", "amount": 1, "unit": "hrst", "aisle": "Maso a ryby"}]},
            {**SOUP, "ingredients": [{"name": "x"}]}, {**SOUP, "minutes": "40"}, {"op": "portions", "id": soup["id"], "portions": -1}, {"op": "portions", "id": "nope", "portions": 1},
            {"op": "edit", "id": soup["id"], "title": ""}, {"op": "have", "name": "nic", "have": True}, {"op": "explode", "id": soup["id"]}, {}, "text", None):
    refused(bad)

app.change_all([{"op": "portions", "id": soup["id"], "portions": 3}, {"op": "have", "name": "brambory", "have": True}, {"op": "have", "name": "sůl", "have": False}, {"op": "edit", "id": soup["id"], "minutes": 35}])
assert (app.data["recipes"][1]["portions"], app.data["recipes"][1]["minutes"], app.data["have"]) == (3, 35, {"brambory": True})
app.change_all([{"op": "clear"}])
assert not any(r["portions"] for r in app.data["recipes"]) and not app.data["have"]
app.change_all([{"op": "delete", "id": soup["id"]}])
with app.lock:
    app.save(app.undo, None)
assert len(app.data["recipes"]) == 2, "undo brings back a deleted recipe"
assert app.json.loads(app.STORE.read_text()) == app.data, "the file holds what the server shows"

# photos: no source answers, then some do; Claude sees what they found and its choice is kept; a new photo is never the refused one
def busy(url):
    raise OSError("busy")


app.get = busy
assert app.fill_photos() and all(r["find"] and not r["photo"] for r in app.data["recipes"]), "asked again later"
ff = "https://pub-1.r2.dev/legacy/thumbnails/good-soup-" + "x" * 21 + ".webp"
meal = {"meals": [{"idMeal": "7", "strMealThumb": "https://meal/7.jpg"}]}
app.get = lambda url: busy(url) if "wikimedia" in url else ff.encode() if "/s/" in url else app.json.dumps(meal).encode() if "search.php" in url else b"RIFF" if url == ff else b"\xff\xd8\xff"
shown = []
app.claude = lambda system, schema, content, web=False: shown.append(sum(c["type"] == "image" for c in content)) or {"best": 1}
assert not app.fill_photos() and shown == [2, 2]
photo = app.data["recipes"][1]["photo"]
assert (photo["link"], photo["credit"]) == ("https://www.foodiesfeed.com/free-food-photo/good-soup", "Foodiesfeed, CC0") and (app.PHOTOS / photo["file"]).read_bytes() == b"RIFF"
app.change_all([{"op": "edit", "id": soup["id"], "photo": "potato soup"}])
app.fill_photos()
assert app.data["recipes"][1]["photo"]["link"] == "https://www.themealdb.com/meal/7" and shown[-1] == 1
app.claude = lambda *a, **k: {"best": 0}
app.change_all([{"op": "edit", "id": mash["id"], "photo": "mash"}])
assert app.fill_photos() and app.data["recipes"][0]["find"], "nothing good yet, but Commons did not answer: later"
for _ in range(5):
    app.fill_photos()
assert not app.data["recipes"][0]["find"], "but not for ever"
app.commons = lambda words: []
app.change_all([{"op": "edit", "id": mash["id"], "photo": "mash"}])
assert not app.fill_photos() and app.data["recipes"][0]["photo"]["link"] == photo["link"] and not app.data["recipes"][0]["find"], "nothing better: the old one stays"

# the shopping list: what still waits in the todo app gets the new amount, the rest is added
sent = []
waiting = [{"id": "1", "title": "brambory: 1 kg", "group": "Nákup", "done": None}, {"id": "2", "title": "Sůl", "group": "nákup", "done": None},
           {"id": "3", "title": "mrkev: 1 ks", "group": "Nákup", "done": "2027-01-01"}, {"id": "4", "title": "mouka žitná: 75 g", "group": "Nákup", "done": None}]
app.todo = lambda path, body=None: {"tasks": waiting} if path == "/tasks.json" else sent.extend(body["changes"]) or {"ok": True}
assert app.send_shopping([{"name": "brambory", "amount": "2 kg"}, {"name": "sůl", "amount": ""}, {"name": "mrkev", "amount": "1 ks"}, {"name": "mouka", "amount": "75 g"}])
assert sent == [{"op": "edit", "id": "1", "title": "brambory: 2 kg"}, {"op": "edit", "id": "2", "title": "sůl"},
                {"op": "add", "title": "mrkev: 1 ks", "group": "Nákup"}, {"op": "add", "title": "mouka: 75 g", "group": "Nákup"}], sent

app.run_claude = lambda prompt, web, images: ("Hotovo.", [{**SOUP, "title": "Web" if web else "Bez webu"}, {"op": "delete", "id": "nope"}])
out = app.ask("přidej https://example.com/polivka")
assert (out["ok"], out["made"]) == (True, 1) and "Nepovedlo" in out["reply"] and app.data["recipes"][0]["title"] == "Web"
app.run_claude = lambda prompt, web, images: None
assert not app.ask("x")["ok"]


def expired(*_, **__):
    raise app.claude_why.Unavailable("Vypršelo přihlášení.")


app.run_claude = expired
assert app.ask("x") == {"ok": False, "reply": "Vypršelo přihlášení. Nic se nezměnilo.", "made": 0}

# photos reach Claude, and only JPEGs do
good, png = (app.base64.b64encode(b).decode() for b in (b"\xff\xd8\xff photo", b"\x89PNG"))
assert app.jpegs([good]) == [good] and app.jpegs([]) == []
for bad in ([png], ["%%%"], [None], good, [good] * 5):
    try:
        app.jpegs(bad)
    except (ValueError, TypeError):
        continue
    raise AssertionError(bad)
seen = {}
app.run_claude = lambda prompt, web, images: seen.update(app.json.loads(prompt), images=images) or ("Hotovo.", [SOUP])
assert app.ask("", None, [good])["made"] == 1 and seen["images"] == [good] and seen["photos"] == 1 and seen["message"]
print("ok")
