"""Uruchamia GitHub. Przenosi z kolejka/ na strone paczki, ktorych godzina (czas polski) juz minela.
python3 .github/kolejka.py naloz   -> podmienia pliki w repo, zanim pojda na serwer
python3 .github/kolejka.py zglos   -> sprawdza strone na zywo i zglasza adresy do IndexNow"""
import datetime, hashlib, json, os, shutil, sys, time, urllib.request
from pathlib import Path
from zoneinfo import ZoneInfo

ADRES, KLUCZ = "https://optiwriting.com/", "c044558d1720a9f035ebf16ed86b8263"
LISTA = Path(os.environ.get("RUNNER_TEMP", "/tmp")) / "opublikowane.json"
def skrot(p):
    return hashlib.sha256(p.read_bytes().replace(b"\r\n", b"\n")).hexdigest() if p.exists() else None

if sys.argv[1] == "naloz":
    teraz = os.environ.get("OPTI_TERAZ") or datetime.datetime.now(ZoneInfo("Europe/Warsaw")).strftime("%Y-%m-%dT%H:%M")
    strony = []
    for kat in sorted(Path("kolejka").glob("*/")):
        o = json.loads((kat / "opis.json").read_text(encoding="utf-8"))
        if o["kiedy"] > teraz: continue
        for f, s in o["przed"].items():
            if skrot(Path(f)) != s: sys.exit(f"STOP {kat.name}: {f} zmienil sie od ulozenia kolejki. Uruchom python zrodla/kolejka.py i wyslij ponownie.")
        for f, s in o["po"].items():
            if skrot(kat / "pliki" / f) != s: sys.exit(f"STOP {kat.name}: plik {f} w paczce jest inny niz zatwierdzony.")
        for f in o["po"]:
            Path(f).parent.mkdir(parents=True, exist_ok=True); shutil.copyfile(kat / "pliki" / f, f)
        shutil.rmtree(kat); strony += o["strony"]
        print("Publikuje", kat.name, *o["strony"])
    LISTA.write_text(json.dumps(strony))
    if os.environ.get("GITHUB_OUTPUT"): open(os.environ["GITHUB_OUTPUT"], "a").write(f"nowe={'tak' if strony else 'nie'}\n")
    if not strony: print("Nic na teraz", teraz)
else:
    strony = json.loads(LISTA.read_text())
    UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/143.0.0.0 Safari/537.36"}
    for s in strony:
        with urllib.request.urlopen(urllib.request.Request(f"{ADRES}{s}?v={int(time.time())}", headers=UA), timeout=30) as o:
            if o.read().replace(b"\r\n", b"\n") != Path(s).read_bytes().replace(b"\r\n", b"\n"): sys.exit(f"{s}: na stronie jest inna tresc")
        print("Na zywo:", ADRES + s)
    dane = {"host": "optiwriting.com", "key": KLUCZ, "keyLocation": f"{ADRES}{KLUCZ}.txt", "urlList": [ADRES + s for s in strony + ["blog.html", "en/blog.html"]]}
    with urllib.request.urlopen(urllib.request.Request("https://api.indexnow.org/indexnow", json.dumps(dane).encode(), {"Content-Type": "application/json; charset=utf-8"}), timeout=30) as o: print("IndexNow", o.status)
