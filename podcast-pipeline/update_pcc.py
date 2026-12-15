"""Usage: python update_pcc.py EP_DIR PCC_REPO_DIR
Copies report.html/.pdf/episode.mp3 to PCC repo root as <file_stem>.* and inserts ONE entry at the top of the reports array in index.html (idempotent)."""
import sys, json, shutil, os, re
ep, repo = sys.argv[1:3]; E = json.load(open(f"{ep}/episode.json")); st = E["file_stem"]
for src, ext in (("report.html", "html"), ("report.pdf", "pdf"), ("episode_web.mp3", "mp3")): shutil.copy(f"{ep}/{src}", f"{repo}/{st}.{ext}")
p = f"{repo}/index.html"; s = open(p).read()
if f"file:'{st}.html'" in s: print("entry exists; files refreshed"); sys.exit(0)
a = "const reports = [\n"; assert s.count(a) == 1
t = E["title_short"].replace("'", "\\'")
e = f"  {{date:'{E['date_iso']}', title:'{t}', type:'podcast', file:'{st}.html', pdf:'{st}.pdf', audio:'{st}.mp3'}},\n"
open(p, "w").write(s.replace(a, a + e)); print("entry added")

# prune: keep audio for the newest KEEP episodes; older ones lose the mp3 (html/pdf stay) to keep the site small
KEEP = int(os.environ.get("KEEP_AUDIO", "30"))
s = open(p).read(); stems = sorted(set(re.findall(r"Portfolio_Close_\d{4}-\d{2}-\d{2}", s)), reverse=True)
for old in stems[KEEP:]:
    m = f"{repo}/{old}.mp3"
    if os.path.exists(m):
        os.remove(m); h = f"{repo}/{old}.html"
        if os.path.exists(h):
            t = re.sub(r'<div class="player">.*?</div>', '<div class="player"><i>Audio archived; transcript below.</i></div>', open(h).read(), flags=re.S); open(h, "w").write(t)
        s = s.replace(f", audio:'{old}.mp3'", ""); print("pruned audio", old)
open(p, "w").write(s)
