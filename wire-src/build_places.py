#!/usr/bin/env python3
"""Build wire_places.json.gz, the place table harvest_wire.py pins stories with.

    pip install geonamescache Babel pycountry shapely
    python wire-src/build_places.py path/to/countries-50m.json

Towns and cities: GeoNames, every place of 5,000 people or more (CC BY 4.0).
Country names: Unicode CLDR, in the languages the wire reads.
Country points: a point inside the country's largest landmass, from Natural Earth.
Demonyms, provinces and short forms the two sets lack are written out below.
"""
import gzip, json, os, re, sys, unicodedata
import geonamescache, pycountry
from babel import Locale
from shapely.geometry import shape, Polygon
from shapely.ops import polylabel

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "wire_places.json.gz")
LANGS = "en es fr pt de it nl ru uk ar tr id sw el pl ro sr sr_Latn sv th vi he ms ca".split()
A3 = {c.alpha_2: c.alpha_3 for c in pycountry.countries}; A3["XK"] = "XKX"
NUM = {c.numeric: c.alpha_3 for c in pycountry.countries}

def fold(s):
    s = s.lower().replace("\u2019", "'").replace("ı", "i")
    return "".join(c for c in unicodedata.normalize("NFD", s) if not ("\u0300" <= c <= "\u036f"))

# ---- countries: a point well inside each
topo = json.load(open(sys.argv[1]))
sc, tr = topo["transform"]["scale"], topo["transform"]["translate"]
arcs = []
for a in topo["arcs"]:
    x = y = 0; r = []
    for dx, dy in a:
        x += dx; y += dy; r.append((x*sc[0]+tr[0], y*sc[1]+tr[1]))
    arcs.append(r)
def ring(ix):
    out = []
    for i in ix:
        r = arcs[i] if i >= 0 else arcs[~i][::-1]
        out += r if not out else r[1:]
    return out
countries = {}
for g in topo["objects"]["countries"]["geometries"]:
    iso = NUM.get(str(g.get("id", "")).zfill(3)) or ("XKX" if g["properties"]["name"] == "Kosovo" else None)
    if not iso or iso in countries: continue
    polys = g["arcs"] if g["type"] == "MultiPolygon" else [g["arcs"]]
    ps = [Polygon(ring(p[0])).buffer(0) for p in polys if p]
    big = max(ps, key=lambda p: p.area)
    if big.geom_type == "MultiPolygon": big = max(big.geoms, key=lambda p: p.area)
    pt = polylabel(big, 0.3) if big.area > .5 else big.representative_point()
    countries[iso] = [round(pt.y, 3), round(pt.x, 3)]

names = {}          # folded name -> iso3
SKIP = {"salvador", "man", "oman?", "un", "ue", "eu", "mali?", "is", "to"}
en = Locale("en").territories
label = {}
for a2, a3 in A3.items():
    label[a3] = en.get(a2, a3)
label.update({"TUR": "Turkey", "CIV": "Côte d'Ivoire", "MMR": "Myanmar", "COD": "DR Congo", "COG": "Congo", "HKG": "Hong Kong", "MAC": "Macau", "PSE": "Palestine"})
for lg in LANGS:
    for a2, n in Locale.parse(lg).territories.items():
        if a2 not in A3: continue
        n = re.sub(r"\s*\(.*?\)", "", n)
        f = fold(n)
        if len(f) >= 4 and f not in SKIP: names.setdefault(f, A3[a2])
# demonyms, adjectives and short forms; "*" allows any ending
DEM = """
USA|american americans u.s. us eeuu ee.uu. ee.uu eua usa stati-uniti estadounidense* norteamericano* etats-unis américain* americain* amerikan* statunitens* trump washington pentagon сша американск* أمريكا الأمريكي* الولايات amerika amerikaanse fincen
GBR|uk u.k. britain british britanico* britannique* britisch* britse inggris בריטניה лондон* британск* британськ* بريطانيا البريطاني* england scotland wales nca reino-unido
MEX|mexican* mexicain* messican* mexikan* мексик* sheinbaum
COL|colombian* colombien* kolumbian* колумби* petro
BRA|brazilian* brasileir* brasilen* bresilien* brasilian* бразил* pcc
ECU|ecuadorian* ecuatorian* equatorien* ecuadorean*
PER|peruvian* peruan* peruvien*
BOL|bolivian* bolivien*
VEN|venezuelan* venezolan* venezuelien* maduro
PRY|paraguayan* paraguay* 
ARG|argentin* аргентин*
CHL|chilean* chilen* chilien*
URY|uruguayan* uruguay*
HND|honduran* hondurien* hondureñ* honduren*
GTM|guatemalan* guatemaltec*
SLV|salvadoran* salvadoren*
PAN|panamanian* panamen*
CRI|costa-rican* costarricens*
NIC|nicaraguan* nicaraguens*
HTI|haitian* haitien* 
JAM|jamaican* jamaiquin*
DOM|dominican* dominicain*
CUB|cuban* cubain*
TTO|trinidad trinidadian*
SUR|surinamese surinaam*
GUY|guyanese
BEL|belgian* belga belgas belge belges belgisch* belgische
NLD|dutch holland neerlandes* holandes* neerlandais* niederlandisch* olandes* nederlands*
ESP|spanish espanol* espagnol* spagnol* spanisch* spaans* испан*
FRA|french frances francesa franceses francais* francese francesi franzosisch* frans* французск*
DEU|german germans aleman alemana alemanes allemand* tedesc* deutsch* duits* немецк* німецьк* bafin
ITA|italian* italien* italiaans* итальянск* італійськ* ndrangheta 'ndrangheta camorra
ALB|albanian* albanes* albanais* albanisch*
SRB|serbian* serbi* serbe serbes vucic vučić сербск* сербськ* србиј* српск*
MNE|montenegrin* montenegrin* црногорск*
BGR|bulgarian* bulgar*
ROU|romanian* rumano* rumana* roumain* rumanisch* romanesc* romaneasc*
GRC|greek greeks grieg* grec grecque griechisch* ελλαδ* ελλην*
TUR|turkish turkey turc turque turques turco turca turkisch* turk* турецк*
SWE|swedish sueco* sueca* suedois* schwedisch* svensk* 
DNK|danish danes* danois* danisch* dansk*
NOR|norwegian* noruego* norvegien* norwegisch* norsk*
FIN|finnish finlandes* finlandais* finnisch*
IRL|irish irlandes* irlandais* gardai garda
PRT|portuguese portugues portuguesa portugueses portugais* portoghes* portugiesisch*
CHE|swiss suizo* suiza* suisse* svizzer* schweizer* швейцарск*
AUT|austrian* austriac* autrichien* osterreich* австрийск*
POL|polish polaco* polaca* polonais* polacc* polnisch* polsk* польск*
CZE|czech checo* checa* tcheque* tschechisch*
HUN|hungarian* hungar* hungara* hongrois* ungheres* ungarisch* hongaars* венгер* венгри* угорськ* угорщин* орбан* orban
RUS|russian* rusa rusas ruso rusos russe russes russisch* russo russa russi russo-* russische russia's росси* російськ* rusya* putin kreml* kremlin
UKR|ukrainian* ucranian* ukrainien* ucrain* ukrainisch* oekraïens* украин* україн* сбу
MAR|moroccan* marroqui* marocain* marocchin* marokkan* المغرب المغربي* وفاس
DZA|algerian* argelin* algerien*
TUN|tunisian* tunecin* tunisien*
LBY|libyan* libi*
EGY|egyptian* egipci* egyptien* مصر المصري*
IRQ|iraqi* irakien* العراق العراقي* بغداد
LBN|lebanese liban* hezbollah لبنان اللبناني*
SYR|syrian* sirio* siria* syrien* سوريا السوري*
SAU|saudi* السعودي*
ARE|emirati* uae u.a.e. الإمارات الإماراتي*
KWT|kuwaiti* الكويت
JOR|jordanian* الأردن
IRN|iranian* irani* iranien* إيران
YEM|yemeni* اليمن
QAT|qatari*
ISR|israeli* israelien*
NGA|nigerian* nigérian* efcc ndlea
GHA|ghanaian*
SEN|senegalese senegalais*
MLI|malian* malien*
CIV|ivorian* ivoirien*
GIN|guinean* guineen*
GNB|bissau
CMR|cameroonian* camerounais*
COD|congolese rdc drc rd-congo congolais*
KEN|kenyan*
TZA|tanzanian*
UGA|ugandan*
ETH|ethiopian* ethiopien*
SOM|somali somalis
ZAF|south-african* sudafrican* sud-africain* 
MOZ|mozambican* mocambican*
ZWE|zimbabwean*
ZMB|zambian*
AFG|afghan* taliban taliban*
PAK|pakistani*
IND|indian indians
BGD|bangladeshi*
LKA|sri-lankan*
NPL|nepali nepalese nepalais*
MMR|burmese birman* 
THA|thai tailandes* thailandais*
LAO|laotian*
KHM|cambodian* camboyan* cambodgien* kamboja
VNM|vietnamese vietnamit* vietnamien* вьетнам*
MYS|malaysian* malais*
SGP|singaporean* singapura
IDN|indonesian* indonesien* kapolri polri ppatk
PHL|filipino* filipina philippine
CHN|chinese chino china's chinois* chines* cinese cinesi chinesisch* китайск*
JPN|japanese japones* japonais* yakuza
KOR|south-korean*
PRK|north-korean*
AUS|australian*
NZL|new-zealander*
CAN|canadian* canadiense* canadien* b.c. rcmp icbc
TJK|tajik*
KGZ|kyrgyz*
KAZ|kazakh*
UZB|uzbek*
AZE|azeri* azerbaijani* azerbaidjanais*
CYP|cypriot*
LVA|latvian*
LTU|lithuanian*
EST|estonian*
MLT|maltese maltes*
MDA|moldovan* moldav*
GEO|georgia's
"""
dem_exact, dem_stem = {}, {}
for line in DEM.strip().splitlines():
    iso, ws = line.split("|")
    for w in ws.split():
        w = fold(w.replace("-", " "))
        if w.endswith("*"): dem_stem[w[:-1].strip()] = iso
        else: dem_exact[w] = iso

# ---- provinces, states and short forms: name | label | lat | lon | iso | 1 = only when the story is already about that country
REG = """
sumut|North Sumatra|2.19|99.06|IDN|1
sumatera utara|North Sumatra|2.19|99.06|IDN|0
sumbar|West Sumatra|-0.74|100.21|IDN|1
sumsel|South Sumatra|-3.32|104.03|IDN|1
kepri|Riau Islands|0.92|104.45|IDN|1
riau|Riau|0.51|101.45|IDN|0
ntb|West Nusa Tenggara|-8.65|117.36|IDN|1
ntt|East Nusa Tenggara|-8.66|121.08|IDN|1
sabu raijua|Sabu Raijua|-10.51|121.84|IDN|0
sulsel|South Sulawesi|-3.67|119.97|IDN|1
sulteng|Central Sulawesi|-1.43|121.45|IDN|1
sultra|Southeast Sulawesi|-4.14|122.17|IDN|1
sulut|North Sulawesi|0.62|123.98|IDN|1
kalbar|West Kalimantan|-0.28|111.48|IDN|1
kalsel|South Kalimantan|-3.09|115.28|IDN|1
kalteng|Central Kalimantan|-1.68|113.38|IDN|1
kaltim|East Kalimantan|0.54|116.42|IDN|1
kaltara|North Kalimantan|3.07|116.04|IDN|1
jabar|West Java|-7.09|107.67|IDN|1
jateng|Central Java|-7.15|110.14|IDN|1
jatim|East Java|-7.54|112.24|IDN|1
diy|Yogyakarta|-7.8|110.36|IDN|1
aceh|Aceh|4.7|96.75|IDN|0
bali|Bali|-8.41|115.19|IDN|0
lampung|Lampung|-4.56|105.41|IDN|0
papua|Papua|-4.27|138.08|IDN|1
maluku|Maluku|-3.24|130.15|IDN|0
bengkulu|Bengkulu|-3.79|102.26|IDN|0
sp|São Paulo state|-22.19|-48.79|BRA|1
rj|Rio de Janeiro state|-22.25|-42.66|BRA|1
mg|Minas Gerais|-18.51|-44.55|BRA|1
ba|Bahia|-12.58|-41.7|BRA|1
pr|Paraná|-24.89|-51.55|BRA|1
sc|Santa Catarina|-27.24|-50.22|BRA|1
rs|Rio Grande do Sul|-30.03|-53.2|BRA|1
df|Federal District|-15.79|-47.88|BRA|1
go|Goiás|-15.83|-49.84|BRA|1
ms|Mato Grosso do Sul|-20.77|-54.79|BRA|1
mt|Mato Grosso|-12.68|-56.92|BRA|1
ce|Ceará|-5.5|-39.32|BRA|1
pe|Pernambuco|-8.81|-36.95|BRA|1
es|Espírito Santo|-19.18|-40.31|BRA|1
mprj|Rio de Janeiro state|-22.25|-42.66|BRA|1
mpmg|Minas Gerais|-18.51|-44.55|BRA|1
espirito santo|Espírito Santo|-19.18|-40.31|BRA|0
no para|Pará|-3.98|-53.06|BRA|1
do para|Pará|-3.98|-53.06|BRA|1
no parana|Paraná|-24.89|-51.55|BRA|0
minas gerais|Minas Gerais|-18.51|-44.55|BRA|0
bahia|Bahia|-12.58|-41.7|BRA|1
ceara|Ceará|-5.5|-39.32|BRA|0
pernambuco|Pernambuco|-8.81|-36.95|BRA|0
mato grosso|Mato Grosso|-12.68|-56.92|BRA|0
mato grosso do sul|Mato Grosso do Sul|-20.77|-54.79|BRA|0
rio grande do sul|Rio Grande do Sul|-30.03|-53.2|BRA|0
santa catarina|Santa Catarina|-27.24|-50.22|BRA|0
goias|Goiás|-15.83|-49.84|BRA|0
parana|Paraná|-24.89|-51.55|BRA|1
do rio|Rio de Janeiro|-22.91|-43.2|BRA|1
no rio|Rio de Janeiro|-22.91|-43.2|BRA|1
sinaloa|Sinaloa|25.17|-107.48|MEX|0
jalisco|Jalisco|20.66|-103.35|MEX|0
michoacan|Michoacán|19.57|-101.71|MEX|0
tamaulipas|Tamaulipas|24.27|-98.84|MEX|0
sonora|Sonora|29.3|-110.33|MEX|0
guerrero|Guerrero|17.44|-99.55|MEX|1
chiapas|Chiapas|16.76|-93.13|MEX|0
baja california|Baja California|30.84|-115.28|MEX|0
edomex|State of Mexico|19.35|-99.63|MEX|0
nuevo leon|Nuevo León|25.59|-99.99|MEX|0
tabasco|Tabasco|17.84|-92.62|MEX|1
guanajuato|Guanajuato|21.02|-101.26|MEX|0
canarias|Canary Islands|28.29|-16.63|ESP|0
canary islands|Canary Islands|28.29|-16.63|ESP|0
puerto de valencia|Port of Valencia|39.44|-0.32|ESP|0
port de valencia|Port of Valencia|39.44|-0.32|ESP|0
port of valencia|Port of Valencia|39.44|-0.32|ESP|0
galicia|Galicia|42.58|-8.13|ESP|0
andalucia|Andalusia|37.54|-4.73|ESP|0
cataluna|Catalonia|41.59|1.52|ESP|0
catalunya|Catalonia|41.59|1.52|ESP|0
campo de gibraltar|Campo de Gibraltar|36.13|-5.45|ESP|0
corse|Corsica|42.04|9.01|FRA|0
guyane|French Guiana|3.93|-53.13|GUF|0
martinique|Martinique|14.64|-61.02|MTQ|0
guadeloupe|Guadeloupe|16.27|-61.55|GLP|0
calabria|Calabria|38.91|16.59|ITA|0
sicilia|Sicily|37.6|14.02|ITA|0
sicily|Sicily|37.6|14.02|ITA|0
campania|Campania|40.83|14.25|ITA|0
puglia|Apulia|40.98|16.62|ITA|0
lombardia|Lombardy|45.48|9.85|ITA|0
bayern|Bavaria|48.79|11.5|DEU|0
bavaria|Bavaria|48.79|11.5|DEU|0
hessen|Hesse|50.65|9.16|DEU|0
nrw|North Rhine-Westphalia|51.43|7.66|DEU|1
punjab|Punjab|31.15|75.34|IND|1
kerala|Kerala|10.85|76.27|IND|0
gujarat|Gujarat|22.26|71.19|IND|0
manipur|Manipur|24.66|93.91|IND|0
mizoram|Mizoram|23.16|92.94|IND|0
goa|Goa|15.3|74.12|IND|1
assam|Assam|26.2|92.94|IND|0
jammu and kashmir|Jammu and Kashmir|33.78|76.58|IND|0
sindh|Sindh|25.89|68.52|PAK|0
balochistan|Balochistan|28.49|65.1|PAK|0
kwazulu-natal|KwaZulu-Natal|-28.53|30.9|ZAF|0
gauteng|Gauteng|-26.27|28.11|ZAF|0
limpopo|Limpopo|-23.4|29.42|ZAF|0
mpumalanga|Mpumalanga|-25.57|30.53|ZAF|0
western cape|Western Cape|-33.23|21.86|ZAF|0
eastern cape|Eastern Cape|-32.3|26.42|ZAF|0
queensland|Queensland|-22.58|144.09|AUS|0
nsw|New South Wales|-32.17|147.02|AUS|0
new south wales|New South Wales|-32.17|147.02|AUS|0
northern territory|Northern Territory|-19.49|132.55|AUS|1
british columbia|British Columbia|53.73|-127.65|CAN|0
b.c.|British Columbia|53.73|-127.65|CAN|0
ontario|Ontario|50|-86|CAN|0
quebec|Quebec|52|-72|CAN|0
alberta|Alberta|53.93|-116.58|CAN|0
manitoba|Manitoba|53.76|-98.81|CAN|0
saskatchewan|Saskatchewan|52.94|-106.45|CAN|0
nova scotia|Nova Scotia|44.68|-63.74|CAN|0
shan state|Shan State|21.35|98|MMR|0
wa state|Wa State|22.33|99.08|MMR|0
kosovo|Kosovo|42.56|20.9|XKX|0
"""
regions = {}
for l in REG.strip().splitlines():
    k, lab, la, lo, iso, need = l.split("|")
    regions[k] = [lab, float(la), float(lo), iso, int(need)]
STATES = {"Alabama":(32.8,-86.8),"Alaska":(64.2,-152.5),"Arizona":(34.2,-111.7),"Arkansas":(34.8,-92.4),"California":(37.2,-119.3),"Colorado":(39,-105.5),"Connecticut":(41.6,-72.7),"Delaware":(39,-75.5),"Florida":(28.6,-82.4),"Hawaii":(20.8,-156.3),"Idaho":(44.4,-114.6),"Illinois":(40,-89.2),"Indiana":(39.9,-86.3),"Iowa":(42.1,-93.5),"Kansas":(38.5,-98.4),"Kentucky":(37.5,-85.3),"Louisiana":(31.1,-92),"Maine":(45.4,-69.2),"Maryland":(39,-76.8),"Massachusetts":(42.3,-71.8),"Michigan":(44.3,-85.4),"Minnesota":(46.3,-94.3),"Mississippi":(32.7,-89.7),"Missouri":(38.4,-92.5),"Montana":(47,-109.6),"Nebraska":(41.5,-99.8),"Nevada":(39.3,-116.6),"New Hampshire":(43.7,-71.6),"New Jersey":(40.2,-74.7),"New Mexico":(34.4,-106.1),"New York State":(42.9,-75.6),"North Carolina":(35.6,-79.4),"North Dakota":(47.5,-100.5),"Ohio":(40.3,-82.8),"Oklahoma":(35.6,-97.5),"Oregon":(43.9,-120.6),"Pennsylvania":(40.9,-77.8),"Rhode Island":(41.7,-71.6),"South Carolina":(33.9,-80.9),"South Dakota":(44.4,-100.2),"Tennessee":(35.9,-86.4),"Texas":(31.5,-99.3),"Utah":(39.3,-111.7),"Vermont":(44.1,-72.7),"Virginia":(37.5,-78.9),"Washington State":(47.4,-120.4),"West Virginia":(38.6,-80.6),"Wisconsin":(44.6,-90),"Wyoming":(43,-107.6),"Puerto Rico":(18.2,-66.4)}
for n, (la, lo) in STATES.items():
    regions[n.lower()] = [n, la, lo, "USA", 0]

# ---- towns, in the alphabets the wire reads
READS = re.compile(r"^[a-z\u00df-\u024f\u0370-\u03ff\u0400-\u04ff\u0590-\u05ff\u0600-\u06ff\u0e00-\u0e7f0-9 .,'\u2018\u02bc()/-]+$")
gc = geonamescache.GeonamesCache(min_city_population=5000)
cities = {}
for c in gc.get_cities().values():
    iso = A3.get(c["countrycode"]); pop = c["population"]
    if not iso: continue
    alts = {c["name"]}
    if pop >= 40000:
        alts |= {a for a in c["alternatenames"] if len(a) >= 4 and not (a.isupper() and len(a) <= 4)}
    for a in alts:
        f = fold(a)
        if len(f) < 3 or f in regions or not READS.match(f): continue
        # an alternate spelling counts for less than a place's own name
        rec = [c["name"], round(c["latitude"], 3), round(c["longitude"], 3), iso, pop, 1 if fold(c["name"]) == f else 0]
        L = cities.setdefault(f, [])
        if not any(r[:4] == rec[:4] for r in L): L.append(rec)
for f in cities: cities[f] = sorted(cities[f], key=lambda r: (-r[5], -r[4]))[:8]

json_out = {"_source": "GeoNames (CC BY 4.0); Unicode CLDR; Natural Earth. Built by wire-src/build_places.py.",
            "label": {k: v for k, v in label.items()}, "point": countries, "names": names,
            "dem": dem_exact, "stem": dem_stem, "regions": regions, "cities": cities}
with open(OUT, "wb") as raw, gzip.GzipFile(filename="", fileobj=raw, mode="wb", mtime=0) as fh:
    fh.write(json.dumps(json_out, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))
print(len(cities), "town names,", len(names), "country names,", len(countries), "country points,", os.path.getsize(OUT), "bytes")
