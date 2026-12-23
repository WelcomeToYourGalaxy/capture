"""Refresh the story inside index.html after the story map (maps/drug-trade-src) is rebuilt.

The build in maps/drug-trade-src writes capture_story.json. This puts it into
index.html between the STORY-DATA markers, with the few wordings written for a
stand-alone page changed to fit this map. Nothing else in the page is touched.

    python3 story-src/refresh_story.py path/to/capture_story.json index.html
"""
import json, sys

FIX = [
    ("in the bands shown in the key", "in the bands shown in the legend on this slide"),
    ("in the classes shown in the key", "in the classes shown in the legend on this slide"),
    ("both can be switched off in the key", "both can be switched off in the map key once the story is closed"),
]
METHOD_FIX = [
    ("<p>The map has five layers: the story, the directory of organisations, the documented records, the named criminal groups and the trafficking routes.",
     "<p>The story draws on five layers: the story itself, the directory of organisations, the documented records, the named criminal groups and the trafficking routes."),
    ("it is the same dataset that underlies the Drug Underworld Map on this site.", "it is the same dataset this map shows in its own layers."),
    ("The map was built on ", "Its data was compiled on "),
    ("<h2>What the Map Shows</h2>", "<h2>What the Story Draws On</h2>"),
]

def prepare(st):
    for f in st["flows"]:
        for s in f["steps"]:
            for a, b in FIX:
                s["m"] = s["m"].replace(a, b); s["t"] = s["t"].replace(a, b)
    for a, b in METHOD_FIX:
        st["method"] = st["method"].replace(a, b)
    for r in st["srec"]:
        r["lat"] = float(r["lat"]); r["lng"] = float(r["lng"]); r["y"] = int(r["y"])
    return st

if __name__ == "__main__":
    js, page = sys.argv[1:3]
    st = prepare(json.load(open(js, encoding="utf-8")))
    s = open(page, encoding="utf-8").read()
    a = s.index("/* STORY-DATA:BEGIN */"); b = s.index("/* STORY-DATA:END */")
    payload = json.dumps(st, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    s = s[:a] + "/* STORY-DATA:BEGIN */\nwindow.STORY_DATA = " + payload + ";\n" + s[b:]
    open(page, "w", encoding="utf-8").write(s)
    print("story refreshed:", st["counts"])
