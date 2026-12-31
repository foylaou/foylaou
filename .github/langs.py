"""畫「常用語言」卡片,深淺色各一張,放進 dist/。只讀公開、不是 fork 的專案。"""
import json, os, pathlib, urllib.request

USER = "foylaou"
SKIP = {"HTML", "CSS", "SCSS", "TeX", "Jupyter Notebook"}  # 樣板和筆記檔很大,會把真正在寫的語言擠掉
QUERY = """query($u:String!,$after:String){user(login:$u){
  contributionsCollection{contributionCalendar{totalContributions}}
  repositories(first:100,after:$after,ownerAffiliations:OWNER,isFork:false,privacy:PUBLIC){
    totalCount pageInfo{hasNextPage endCursor}
    nodes{languages(first:20,orderBy:{field:SIZE,direction:DESC}){edges{size node{name color}}}}}}}"""

def ask(after):
    req = urllib.request.Request("https://api.github.com/graphql",
        json.dumps({"query": QUERY, "variables": {"u": USER, "after": after}}).encode(),
        {"Authorization": "Bearer " + os.environ["GITHUB_TOKEN"]})
    out = json.load(urllib.request.urlopen(req, timeout=30))
    if out.get("errors"): raise SystemExit(out["errors"])
    return out["data"]["user"]

size, color, after = {}, {}, None
while True:
    user = ask(after); repos = user["repositories"]
    for repo in repos["nodes"]:
        for e in repo["languages"]["edges"]:
            name = e["node"]["name"]
            if name in SKIP: continue
            size[name] = size.get(name, 0) + e["size"]; color[name] = e["node"]["color"] or "#8b949e"
    if not repos["pageInfo"]["hasNextPage"]: break
    after = repos["pageInfo"]["endCursor"]
top = sorted(size, key=size.get, reverse=True)[:8]
total = sum(size[n] for n in top)
if not total: raise SystemExit("沒有語言資料,不覆蓋舊的卡片")
year = user["contributionsCollection"]["contributionCalendar"]["totalContributions"]

def card(ink, soft, back):
    W, x, bar, names = 480, 24.0, "", ""
    for i, n in enumerate(top):
        w = size[n] / total * (W - 48)
        bar += f'<rect x="{x:.1f}" y="86" width="{w + .5:.1f}" height="12" fill="{color[n]}"/>'; x += w
        cx, cy = 30 + i % 2 * 222, 128 + i // 2 * 26
        names += f'<circle cx="{cx}" cy="{cy - 5}" r="6" fill="{color[n]}"/><text x="{cx + 14}" y="{cy}" fill="{ink}">{n}</text><text x="{cx + 190}" y="{cy}" fill="{soft}" text-anchor="end">{size[n] / total:.1%}</text>'
    H = 128 + (len(top) + 1) // 2 * 26
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="常用語言">
<style>text{{font:14px -apple-system,"Segoe UI","PingFang TC","Microsoft JhengHei","Noto Sans CJK TC",sans-serif}}.t{{font-size:18px;font-weight:700}}</style>
<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="12" fill="{back}" stroke="{soft}" stroke-opacity=".35"/>
<text class="t" x="24" y="38" fill="{ink}">常用語言</text>
<text x="24" y="64" fill="{soft}">過去一年 {year:,} 次貢獻・{repos["totalCount"]} 個公開專案</text>
<clipPath id="c"><rect x="24" y="86" width="{W - 48}" height="12" rx="6"/></clipPath><g clip-path="url(#c)">{bar}</g>{names}</svg>'''

out = pathlib.Path("dist"); out.mkdir(exist_ok=True)
(out / "langs.svg").write_text(card("#1f2328", "#59636e", "#ffffff"), encoding="utf-8")
(out / "langs-dark.svg").write_text(card("#f0f6fc", "#9198a1", "#0d1117"), encoding="utf-8")
print(top, year, repos["totalCount"])
