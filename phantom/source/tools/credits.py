"""Put the credits and license texts of other people's work into the take-apart page. Run it after every new build of the page:
python phantom/source/tools/credits.py    (from the project folder; running it twice changes nothing)"""
import pathlib
ROOT = pathlib.Path(__file__).resolve().parents[3]; PAGE = ROOT / "phantom/teardown/phantom-teardown.html"
t = PAGE.read_text("utf-8")
if "id=\"credits\"" not in t:
    texts = "\n\n".join(f"===== {f.stem} =====\n{f.read_text('utf-8').strip()}" for f in sorted((ROOT / "licenses").glob("*.txt")))
    esc = texts.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    link = lambda url, name: f'<a href="https://{url}" target="_blank" rel="noopener">{name}</a>'
    box = f"""<style>
#credits{{position:fixed;left:36px;bottom:34px;z-index:50;font:13px/1.5 Inter,sans-serif;color:#3d444d;max-width:300px}}
#credits a{{color:#0a6a93}}#credits summary{{cursor:pointer;text-decoration:underline;width:max-content}}
#credits pre{{position:fixed;inset:24px;margin:0;padding:24px;overflow:auto;background:#fff;color:#15181c;border-radius:8px;box-shadow:0 10px 50px #0006;white-space:pre-wrap;font:13px/1.5 'JetBrains Mono',monospace}}
#credits[open] summary{{position:fixed;top:36px;right:52px;z-index:51;background:#15181c;color:#fff;padding:6px 14px;border-radius:6px;text-decoration:none;font-size:0}}#credits[open] summary:after{{content:'Close';font-size:14px}}
@media(max-width:900px){{#credits{{left:12px;bottom:auto;top:10px;font-size:12px}}}}
</style>
<div id="credits-line"></div><details id="credits"><summary>Licenses</summary><pre>{esc}</pre></details>
<script>{{const d=document.getElementById('credits'),p=document.createElement('div');p.innerHTML=`Made with {link("github.com/elvarofficial/teardown", "Teardown")} by elvarofficial and whaleyxbt, and {link("threejs.org", "three.js")}`;
const w=document.createElement('div');w.id='credits-box';d.before(w);w.append(p,d);for(const e of ['pointerdown','pointerup','click','wheel','keydown'])w.addEventListener(e,v=>v.stopPropagation())}}</script>
"""
    box = box.replace("#credits{position", "#credits-box{position").replace("{#credits{left", "{#credits-box{left").replace("#credits a", "#credits-box a").replace('<div id="credits-line"></div>', "")
    i = t.rindex("</body>"); PAGE.write_text(t[:i] + box + t[i:], "utf-8", newline="\n"); print("credits added")
