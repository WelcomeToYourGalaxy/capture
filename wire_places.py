#!/usr/bin/env python3
"""Where a headline is about, for the pins on the live wire.

place(title, snippet, edition_iso) returns None or

    {"ll": [lat, lon], "place": "Lille, France", "level": "town", "iso": "FRA"}

level says how the point was arrived at, and the page draws and words each differently:

    town      a town or city the headline names
    region    a province or state it names
    country   a country it names, or whose people or institutions it names
    edition   nothing named: the country of the news edition that carried the story

A story is pinned to the place it says it is in before a place it merely mentions, so
"Dubai prince arraigned in Nigeria" goes to Nigeria. A town is accepted only when the
headline capitalises it and something backs it: its country is also named, the edition is
that country's own, or it is a big city. The table is built by wire-src/build_places.py.
"""
import gzip, json, os, re, unicodedata

_T = json.load(gzip.open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "wire_places.json.gz"), "rt", encoding="utf-8"))
LABEL, POINT, NAMES, DEM, STEM, REG, CITY = (_T[k] for k in ("label", "point", "names", "dem", "stem", "regions", "cities"))

def fold(s):
    s = s.lower().replace("\u2019", "'").replace("ı", "i")
    return "".join(c for c in unicodedata.normalize("NFD", s) if not ("\u0300" <= c <= "\u036f"))

# in, at: the story says it happened there
STRONG = set("in at near inside en em no na nos nas dans au aux im bei te di w we na v u i în la à в во у на في σε στη στην στο στον ב".split()) | {"a"}
WEAK = set("of from to de del do da dos das du des d von aus zu zum van uit dari ke z ze del della di degli з із из до من".split())
# in Italian "di" is of; elsewhere (Indonesian, Malay) it is in
MASK = re.compile(r"\b(us|s|hk|a|nz|r)(?=\$)|deutsche[ -]bank|boston river|virginia fonseca|بنك أوف أمريكا|bank of america|bank of china|bank of india|bank of baroda|dutch bangla|standard chartered|"
                  r"commerzbank|(south|latin|north|central|sud|sur|latino)[ -]?americ\w*|am[eé]rica (latina|del sur|do sul)|"
                  r"panama papers|manila bulletin|guinea pig\w*|new york times|washington post|crown prince|"
                  r"united bank limited|dallas buyers|state street|western union|british airways|"
                  r"la paz y|paz y|santa fe klan", re.I)
STOP = set("""bank banks banka casino police polis port porto man men war most split date same young bar nice reading mobile
of the and for from with law court case crime drug drugs judge mayor central nova san santa union victoria prime minister
kota bandar polda polri pantai pasar baru raya jaya utama kapolda kasus tim satu dua hakim jaksa bos raja sultan nusantara
justicia libertad paz corral barra casas colon salto mercedes marcos rocha pena rojas reyes ramos castro morales garcia lopez
martinez rodriguez gonzalez hernandez fernandez perez sanchez torres flores rivera gomez diaz cruz moreno romero ortega vargas
trujillo guzman medina aguilar soto delgado mendoza cabrera leon ochoa mina minas sierra campo la-union fiscal policia puerto
operacion operacao centro norte sul sur este oeste leste nacional federal general estado banco caso red lider jefe narco
colina alcatraz marset milicia pecunia novo nova nueva nuevo vila villa grande alto alta baixo bom bela barras
procura banca rete capo clan mafia roma-capitale boss sacaba lavado linea linda salta-la mar sol luna rosa blanca
affaire procureur juge trafic grand grande mans mer tours nancy angers lens sens bordeaux-metropole
bad-boy boy maboy eagle hawks beaver orange buffalo independence liberty freedom justice paradise hope power energy
major minor deal gold silver diamond star royal king kings queen prince princess duke lord palmer jackson washington
lincoln madison hamilton jefferson franklin clinton houston-chronicle austin-powers taylor allen tyler logan warren
harris wilson nelson anderson carson jordan-peterson trump epstein orban putin maduro shor carlos eduardo david santiago-
alexandria-ocasio salem harvey marion florence charlotte sydney-sweeney lance april may march june august
stern spiegel essen haus hof bad berg burg stadt land kreis minden rat ende ende. halle zug wil wohlen
vice santos bueno buenos campos fatima amparo gloria esperanza progreso porvenir constitucion libertador
sistema imperio corona triunfo victoria concordia
negara surat morena volla multan
""".split()) | {"el banco", "los sauces", "la union", "la paz y", "el paso de", "la reina", "el salto", "la linea de"}
_W = re.compile(r"[^\W_]+(?:['\u2019.-][^\W_]+)*(?:\.|(?<=s)['\u2019](?=\s))?", re.U)
_ARP = "بلوف"

# a country by its initials counts as the country itself; a leader's name counts for less
SHORT = set("uk u.k. us u.s. usa eua eeuu ee.uu. ee.uu uae u.a.e. rdc drc сша america".split())
LEADER = set("trump putin orban maduro petro sheinbaum vucic".split())

def _scan(text, edition):
    masked = MASK.sub(lambda m: "\u0001" * len(m.group(0)), text)
    toks = [(m.start(), m.end()) for m in _W.finditer(masked)]
    words = [fold(masked[a:b]) for a, b in toks]
    spans = []                                   # (i, j, kind, data)
    for i in range(len(toks)):
        hit = None
        for n in range(min(5, len(toks) - i), 0, -1):
            raw = masked[toks[i][0]:toks[i + n - 1][1]]
            if "\n" in raw or re.search(r"[:;|,]\s", raw): continue
            keys = [fold(raw)]
            keys += [keys[0].rstrip(".")] if keys[0].endswith(".") else []
            keys += [keys[0][:-2]] if keys[0].endswith("'s") else []
            if keys[0].endswith("s'"): keys.append(keys[0][:-1])
            m = re.match(r"^(.{4,})'[a-zı]{1,4}$", keys[0])          # Turkish: Alanya'da
            if m: keys.append(m.group(1))
            if n == 1:
                k0 = keys[-1]
                for ap in ("l'", "d'", "dell'", "all'", "nell'", "sull'"):
                    if k0.startswith(ap): keys.append(k0[len(ap):])
                if k0[:1] in _ARP and len(k0) > 4: keys.append(k0[1:])
                if "-" in k0: keys += [x for x in k0.split("-") if len(x) > 3]
            for k in keys:
                cap = masked[toks[i][0]].isupper() or not masked[toks[i][0]].islower() or "'" in raw[:6]
                if k in REG and (not REG[k][4] or cap): hit = (i, i + n, "region", k)
                elif k in NAMES and (cap or len(k) > 4): hit = (i, i + n, "country", NAMES[k])
                elif k in DEM and (cap or k not in ("us", "eua", "usa")): hit = (i, i + n, "short" if k in SHORT else "leader" if k in LEADER else "people", DEM[k])
                elif n > 1 and k in STEM: hit = (i, i + n, "people", STEM[k])       # Costa Rican, South African
                elif k in CITY and cap and k not in STOP: hit = (i, i + n, "town", k)
                if not hit and n == 1:
                    for cut in range(len(k), 3, -1):
                        if k[:cut] in STEM: hit = (i, i + 1, "people", STEM[k[:cut]]); break
                    # Slavic case endings on a town or country name
                    if not hit and re.match(r"[\u0400-\u04ff]", k) and len(k) > 5:
                        for cut in (1, 2):
                            for e in ("", "а", "я", "ь", "й"):
                                b = k[:-cut] + e
                                if b in NAMES: hit = (i, i + 1, "country", NAMES[b]); break
                                if b in CITY and cap and b not in STOP: hit = (i, i + 1, "town", b); break
                            if hit: break
                if hit: break
            if hit: break
        if hit: spans.append(hit)
    # a match inside a longer one is part of the longer name
    spans = [s for s in spans if not any(o is not s and o[0] <= s[0] and s[1] <= o[1] and o[1] - o[0] > s[1] - s[0] for o in spans)]
    return spans, words

def _best(text, edition, lang):
    spans, words = _scan(text, edition)
    shout = sum(ch.isupper() for ch in text) > .6 * max(1, sum(ch.isalpha() and (ch.isupper() or ch.islower()) for ch in text))
    named = []
    for s in spans:
        if s[2] in ("country", "people", "short", "leader") and s[3] not in named: named.append(s[3])
        if s[2] == "region" and not REG[s[3]][4] and REG[s[3]][3] not in named: named.append(REG[s[3]][3])
    out = []
    for i, j, kind, d in spans:
        prev = words[i - 1] if i else ""
        prev2 = words[i - 2] if i > 1 else ""
        strong = prev in STRONG and not (prev == "di" and lang == "it") and not (prev == "a" and lang == "en")
        weak = (prev in WEAK) or prev2 in STRONG and prev in ("the", "el", "la", "o", "os", "der", "den", "port", "puerto", "zona", "kota", "kabupaten")
        loc = 3 if strong else 1 if weak else 0
        if kind in ("country", "short"): out.append((2 + loc, -i, "country", LABEL.get(d, d), POINT.get(d), d))
        elif kind == "people": out.append((1.5, -i, "country", LABEL.get(d, d), POINT.get(d), d))
        elif kind == "leader": out.append((.5, -i, "country", LABEL.get(d, d), POINT.get(d), d))
        elif kind == "region":
            lab, la, lo, iso, need = REG[d]
            if need and iso != edition and iso not in named: continue
            out.append((4 + loc, -i, "region", "%s, %s" % (lab, LABEL.get(iso, iso)), [la, lo], iso))
        else:
            c = CITY[d]; own = [x for x in c if x[5]]; pick = None; adj = 0
            nations = {x[3] for x in own}
            inn = [x for x in c if x[3] in named]
            home = [x for x in c if x[3] == edition]
            if inn and (inn[0][4] >= 100000 or loc): pick, adj = inn[0], .5
            elif home and not (named and edition not in named) and ((home[0][4] >= 100000 and home[0][5]) or (loc and home[0][5] and home[0][4] * 8 > c[0][4]) or (loc and home[0][4] >= 50000 and (strong or prev2 in ("port", "puerto", "porto"))) ): pick, adj = home[0], 0
            else:
                big = sorted(c, key=lambda x: -x[4])[0]
                if big[4] >= (500000 if big[5] else 1500000): pick, adj = big, -1
                elif not named and own and own[0][4] >= 200000 and all(x[4] * 5 < own[0][4] for x in own[1:]): pick, adj = own[0], -1.5
                elif not named and loc and big[4] >= 200000: pick, adj = big, -1.5
                elif not named and strong and len(nations) == 1 and own[0][4] >= 10000 and len(d) >= 5: pick, adj = own[0], -1.5
                elif not named and " " in d and len(nations) == 1: pick, adj = own[0], -2
            if not pick or (shout and not strong): continue
            lab = pick[0] if pick[0] == LABEL.get(pick[3]) else "%s, %s" % (pick[0], LABEL.get(pick[3], pick[3]))
            out.append((4 + loc + adj, -i, "town", lab, [pick[1], pick[2]], pick[3]))
    out = [o for o in out if o[4]]
    if "COD" in named: out = [((o[0], o[1], o[2], LABEL["COD"], POINT["COD"], "COD") if o[5] == "COG" else o) for o in out]
    return max(out, key=lambda o: (o[0], o[1])) if out else None

def strip_source(title, source=""):
    """Google News ends every headline with its publisher, and publishers have place names."""
    t = title
    if source and t.rstrip().endswith(source): t = t.rstrip()[: -len(source)].rstrip(" -\u2013\u2014|")
    else: t = re.sub(r"\s+[-\u2013\u2014|]\s+[^-\u2013\u2014|]{2,60}$", "", t)
    return t

def place(title, snippet="", edition="", source="", lang="en"):
    t = strip_source(title, source)
    b = _best(t, edition, lang)
    if not b and snippet and fold(snippet)[:40] != fold(t)[:40]:
        b = _best(snippet, edition, lang)
    if b:
        return {"ll": [round(b[4][0], 3), round(b[4][1], 3)], "place": b[3], "level": b[2], "iso": b[5]}
    if edition and POINT.get(edition):
        return {"ll": POINT[edition], "place": LABEL.get(edition, edition), "level": "edition", "iso": edition}
    return None
