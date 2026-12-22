"""Draw the contribution graph for the profile README.

Runs daily in GitHub Actions and writes activity-dark.svg and activity-light.svg.
Only the Python standard library is needed.
"""
import datetime as dt
import json
import os
import sys
import urllib.request
from xml.sax.saxutils import escape as E

USER = os.environ.get("PROFILE_USER", "AbirDas-5151")
OUT = sys.argv[1] if len(sys.argv) > 1 else "out"
W = 840
MONO="ui-monospace,SFMono-Regular,'SF Mono',Menlo,Consolas,'Liberation Mono','DejaVu Sans Mono',monospace"
T={'dark':dict(bg='#0d1117',line='#21262d',empty='#161b22',g=['#0e4429','#006d32','#26a641','#39d353','#9be9a8'],tx='#e6edf3',mu='#8b949e',ac='#39d353',card='#0f151c'),
   'light':dict(bg='#ffffff',line='#d1d9e0',empty='#ebedf0',g=['#9be9a8','#40c463','#30a14e','#216e39','#0f4d24'],tx='#1f2328',mu='#59636e',ac='#1a7f37',card='#f6f8fa')}
CSS="""@keyframes in{from{opacity:0}to{opacity:1}}@keyframes up{from{opacity:0;transform:translateY(8px)}to{opacity:1;transform:none}}
@keyframes tw{0%,92%,100%{opacity:1}96%{opacity:.45}}@keyframes bl{0%,49%{opacity:1}50%,100%{opacity:0}}
.i{animation:in .5s both}.u{animation:up .5s both}.c{animation:bl 1.1s infinite}
@media (prefers-reduced-motion:reduce){*{animation:none!important}}"""

def svg(name,th,h,body,css='',w=W,label=''):
    t=T[th]
    s=f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{E(label)}"><style>text{{font-family:{MONO}}}{CSS}{css}</style>{body}</svg>'
    open(os.path.join(OUT, f'{name}-{th}.svg'),'w').write(s)
def txt(x,y,s,f,size=15,w=400,extra=''): return f'<text x="{x}" y="{y}" fill="{f}" font-size="{size}" font-weight="{w}" {extra}>{E(s)}</text>'
def sq(x,y,s,f,extra=''): return f'<rect x="{x:g}" y="{y:g}" width="{s:g}" height="{s:g}" rx="{s*.18:.1f}" fill="{f}" {extra}/>'
def head(t,cmd,y=24,name=''):
    return sq(2,y-12,12,t['ac'])+txt(24,y,name,t['tx'],17,700)+txt(24+len(name)*10.3+14,y,'$ '+cmd,t['mu'],15)

def contrib(th,levels,start,total,weeks=18):
    t=T[th]; days=[(start+dt.timedelta(i),int(ch)) for i,ch in enumerate(levels)]
    pad=(days[0][0].weekday()+1)%7; days=[None]*pad+days
    wk=[days[i:i+7] for i in range(0,len(days),7)][-weeks:]
    x0,y0=52,78; p=(W-x0-4)/weeks; p=min(p,43); rh=26; s=22; cyc=14
    h=y0+7*rh+66; b=f'<rect width="{W}" height="{h}" fill="{t["bg"]}"/>'+head(t,'./drive.sh --map contributions',name='activity')
    lastm=None
    for q,w in enumerate(wk):
        f=[d for d in w if d][0][0]
        if f.month!=lastm and f.day<=7 or q==0: b+=txt(f'{x0+q*p:.0f}',y0-12,f.strftime('%b'),t['mu'],14); lastm=f.month
        g=''
        for r,d in enumerate(w):
            if d: g+=f'<rect x="{x0+q*p:.1f}" y="{y0+r*rh}" width="{p-5:.1f}" height="{s}" rx="4" fill="{t["empty"] if d[1]==0 else t["g"][d[1]-1]}"/>'
        b+=f'<g class="i" style="animation-delay:{q*.05:.2f}s">{g}</g>'
        b+=f'<rect class="s" x="{x0+q*p-2:.1f}" y="{y0-3}" width="{p-1:.1f}" height="{7*rh+2}" rx="5" fill="none" stroke="{t["ac"]}" stroke-width="1.5" style="animation-delay:{1.5+cyc*.92*(q+.5)/weeks:.2f}s"/>'
    for r,n in ((1,'Mon'),(3,'Wed'),(5,'Fri')): b+=txt(4,y0+r*rh+16,n,t['mu'],14)
    ry=y0+7*rh+10; R=["000010000","000111000","111111111","101111101","111111111","011000110","011000110"]
    rob=''.join(sq(q*4.6,r*4.6,4,t['ac']) for r,row in enumerate(R) for q,ch in enumerate(row) if ch=='1')
    b+=f'<path d="M{x0} {ry+33}H{W-4}" stroke="{t["line"]}" stroke-width="2"/><g class="r">{rob}</g>'
    b+=txt(x0,ry+53,f'{total} contributions in the last year · showing the last {weeks} weeks',t['mu'],14)
    svg('activity',th,h,b,f'.s{{opacity:0;animation:sc {cyc}s infinite}}@keyframes sc{{0%{{opacity:0}}1.5%{{opacity:.9}}8%,100%{{opacity:0}}}}.r{{transform:translate({W-46}px,{ry}px);animation:rv {cyc}s linear 1.5s infinite both}}@keyframes rv{{0%{{transform:translate({x0}px,{ry}px)}}92%,100%{{transform:translate({W-40}px,{ry}px)}}}}',label=f'{total} GitHub contributions in the last year')


QUERY = """query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{
totalContributions weeks{contributionDays{date contributionLevel}}}}}}"""
LEVELS = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2, "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}


def fetch():
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"u": USER}}).encode(),
        headers={"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}", "User-Agent": USER},
    )
    data = json.load(urllib.request.urlopen(req, timeout=30))
    if data.get("errors"):
        sys.exit(f"GitHub API error: {data['errors']}")
    cal = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    days = [d for w in cal["weeks"] for d in w["contributionDays"]]
    levels = "".join(str(LEVELS[d["contributionLevel"]]) for d in days)
    return levels, dt.date.fromisoformat(days[0]["date"]), cal["totalContributions"]


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    levels, start, total = fetch()
    for theme in T:
        contrib(theme, levels, start, total)
