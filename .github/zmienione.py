"""Uruchamia GitHub. Kopiuje do osobnego folderu tylko pliki zmienione od ostatniego udanego wgrania.
python3 .github/zmienione.py COMMIT FOLDER   (COMMIT pusty albo nieznany = wszystkie pliki strony)"""
import re, shutil, subprocess, sys
from pathlib import Path

def git(*a):
    return subprocess.run(["git", *a], capture_output=True)
ostatni, cel = sys.argv[1].strip(), Path(sys.argv[2])
znany = re.fullmatch(r"[0-9a-f]{40}", ostatni) and git("cat-file", "-e", ostatni + "^{commit}").returncode == 0
# porownanie z plikami na dysku, wiec obejmuje tez wpis wlasnie przeniesiony z kolejki; drugie polecenie = pliki nowe, jeszcze bez commita
zrodla = [("diff", "--name-only", "--no-renames", "--diff-filter=d", "-z", ostatni)] if znany else [("ls-files", "-z")]
pliki = set()
for z in zrodla + [("ls-files", "-o", "--exclude-standard", "-z")]:
    w = git(*z)
    if w.returncode: sys.exit(w.stderr.decode())
    pliki |= {f for f in w.stdout.decode("utf-8").split("\0") if f}
pliki = sorted(f for f in pliki if not f.startswith((".git", "kolejka/")) and f != "README.md" and Path(f).is_file())
cel.mkdir(parents=True, exist_ok=True)
for f in pliki:
    (cel / f).parent.mkdir(parents=True, exist_ok=True); shutil.copyfile(f, cel / f)
print("Tylko zmienione" if znany else "Wszystkie pliki (brak znacznika)", len(pliki), *pliki[:20])
