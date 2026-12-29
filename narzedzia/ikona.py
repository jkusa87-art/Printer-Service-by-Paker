# SPDX-License-Identifier: AGPL-3.0-or-later
"""Ikona Serwisu Drukarek: jasna drukarka czyszczona pędzlem. t = 0…1 to ruch pędzla; klatka 0 jest ikoną."""
import math, sys
def gwiazda(x,y,r,a):
    if a<=0.02: return ''
    k=r*.16
    return f'<path opacity="{a:.2f}" transform="translate({x} {y})" d="M0 {-r}Q{k} {-k} {r} 0Q{k} {k} 0 {r}Q{-k} {k} {-r} 0Q{-k} {-k} 0 {-r}Z" fill="#fff" stroke="#ff8a1f" stroke-width="5" stroke-linejoin="round"/>'
def svg(dx,czysto,bl,kat):
    # dx: przesunięcie pędzla; czysto: do jakiego x obudowa jest wyczyszczona; bl: jasność błysków
    plamy=[(116,262,19,'#12a5d8'),(152,300,13,'#12a5d8'),(196,256,20,'#e0338f'),(232,298,14,'#e0338f'),(276,258,19,'#f2b705'),(312,300,13,'#2b3340'),(352,262,18,'#2b3340')]
    P=''
    for x,y,r,c in plamy:
        a=max(0,min(1,(x-czysto+14)/28))
        if a>0: P+=f'<g fill="{c}" opacity="{a:.2f}"><circle cx="{x}" cy="{y}" r="{r}"/><circle cx="{x+r*.9}" cy="{y+r*.75}" r="{r*.42}"/><circle cx="{x-r}" cy="{y+r*.6}" r="{r*.3}"/><circle cx="{x+r*.1}" cy="{y+r*1.35}" r="{r*.26}"/></g>'
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512" width="512" height="512"><defs>
<linearGradient id="b" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fbfcfe"/><stop offset=".55" stop-color="#dfe5ee"/><stop offset="1" stop-color="#b3bdcc"/></linearGradient>
<linearGradient id="l" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffffff"/><stop offset="1" stop-color="#cfd7e3"/></linearGradient>
<linearGradient id="o" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#ffab4d"/><stop offset=".45" stop-color="#f97b16"/><stop offset="1" stop-color="#cf5200"/></linearGradient>
<linearGradient id="s" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#8d99aa"/><stop offset=".35" stop-color="#fff"/><stop offset=".7" stop-color="#aab4c3"/><stop offset="1" stop-color="#6d7888"/></linearGradient>
<linearGradient id="w" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#f3c98b"/><stop offset=".5" stop-color="#d9994c"/><stop offset="1" stop-color="#8f5418"/></linearGradient>
<linearGradient id="t" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#39424f"/><stop offset="1" stop-color="#1d232c"/></linearGradient>
<clipPath id="c"><rect x="40" y="206" width="432" height="194" rx="38"/></clipPath>
<filter id="f" x="-30%" y="-30%" width="160%" height="160%"><feDropShadow dx="0" dy="7" stdDeviation="7" flood-color="#1c2738" flood-opacity=".38"/></filter></defs>
<path d="M138 34h208l34 34v170H138z" fill="#fff" stroke="#8793a5" stroke-width="7" stroke-linejoin="round"/><path d="M346 34v34h34" fill="#dbe2ec" stroke="#8793a5" stroke-width="7" stroke-linejoin="round"/>
<g stroke-width="13" stroke-linecap="round"><path d="M170 80h108" stroke="#f97b16"/><path d="M170 112h172" stroke="#b9c3d1"/><path d="M170 142h140" stroke="#b9c3d1"/></g>
<path d="M104 160h304q18 0 26 18l22 52H56l22-52q8-18 26-18z" fill="url(#l)" stroke="#6f7b8d" stroke-width="7" stroke-linejoin="round"/><path d="M122 176h268" stroke="#2b3340" stroke-width="13" stroke-linecap="round"/>
<g filter="url(#f)"><rect x="40" y="206" width="432" height="194" rx="38" fill="url(#b)" stroke="#6f7b8d" stroke-width="7"/></g>
<g clip-path="url(#c)">{P}<path d="M44 236q0-26 34-26h356q34 0 34 26" fill="none" stroke="#fff" stroke-width="6" opacity=".9"/></g>
<circle cx="428" cy="250" r="13" fill="#f97b16" stroke="#b84a00" stroke-width="4"/>
<rect x="104" y="334" width="304" height="40" rx="18" fill="url(#t)"/>
<path d="M130 356h252l22 108q2 14-12 14H120q-14 0-12-14z" fill="#fff" stroke="#8793a5" stroke-width="7" stroke-linejoin="round"/>
<g stroke-width="17" stroke-linecap="round"><path d="M152 404h36" stroke="#12a5d8"/><path d="M210 404h36" stroke="#e0338f"/><path d="M268 404h36" stroke="#f2b705"/><path d="M326 404h36" stroke="#2b3340"/></g><path d="M150 442h214" stroke="#cbd3df" stroke-width="13" stroke-linecap="round"/>
{gwiazda(98,250,34,bl)}{gwiazda(150,302,19,bl*.9)}{gwiazda(66,150,20,bl*.8)}
<g transform="translate({dx} 0) rotate({kat} 236 300)" filter="url(#f)">
<path d="M218 -10q0-26 18-26t18 26l9 128q3 30-3 52h-48q-6-22-3-52z" transform="translate(0 38)" fill="url(#o)" stroke="#a84400" stroke-width="6"/><path d="M229 40l-6 110" stroke="#ffd5a3" stroke-width="7" stroke-linecap="round" opacity=".8"/>
<circle cx="236" cy="32" r="7" fill="#7a3000"/>
<rect x="194" y="198" width="84" height="46" rx="8" fill="url(#s)" stroke="#5d6878" stroke-width="6"/><path d="M196 214h80M196 228h80" stroke="#5d6878" stroke-width="4"/>
<path d="M196 246h80q12 34 4 62-10 22-44 22t-44-22q-8-28 4-62z" fill="url(#w)" stroke="#7b4713" stroke-width="6" stroke-linejoin="round"/><path d="M212 256q-6 34-2 58M228 256q-3 36 0 66M244 256q3 36 0 66M260 256q6 34 2 58" stroke="#7b4713" stroke-width="4" fill="none" opacity=".55" stroke-linecap="round"/>
</g></svg>'''
N=16
def klatka(i):
    # 0–9 pędzel jedzie w prawo, 10–15 wraca; ikona to klatka w połowie drogi
    if i<10:
        u=i/9; dx=-10+96*u; cz=236+dx-12+60*u; bl=min(1,.75+.25*u)
    else:
        u=(i-9)/6; dx=86-96*(u*u*(3-2*u)); cz=400 if i<13 else 400; bl=1-.25*u
    return svg(dx,cz if i<10 else 420,bl,28+6*math.sin(i*1.4))
from playwright.sync_api import sync_playwright
import io
from PIL import Image
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=sys.argv[1]); pg=b.new_page(viewport={'width':512,'height':512})
    for i in range(N):
        pg.set_content('<body style="margin:0;background:transparent">'+klatka(i)); pg.screenshot(path=f'k{i:02}.png',omit_background=True)
