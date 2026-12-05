#!/usr/bin/env python3
"""Local template-driven one-page site generator v2. No network, no LLM, no external fonts/files/images (inline SVG + CSS only).
Usage: python3 sitegen.py "Name | Tagline | Service A; Service B | contact | theme | layout" > site.html
Themes (12): indigo emerald sunset slate rose ocean gold neon paper mint forest coffee (paper mint forest coffee are light). Layouts (4): center, split, minimal, bold.
Text is escaped. Content is exactly what you pass in: nothing is invented except neutral filler under each service."""
import html, sys, time
# name: (accent1, accent2, background, text, card-bg, border, muted)
D = ("#eef", "#ffffff0a", "#ffffff18", "#b9bddb"); L = ("#14161f", "#0000000a", "#00000018", "#4b5068")
THEMES = {"indigo": ("#4f46e5", "#7c3aed", "#0b1020") + D, "emerald": ("#059669", "#0d9488", "#07130f") + D, "sunset": ("#f97316", "#db2777", "#160b0f") + D,
 "slate": ("#334155", "#0ea5e9", "#0b0f14") + D, "rose": ("#e11d48", "#9333ea", "#150a12") + D, "ocean": ("#0284c7", "#06b6d4", "#06121c") + D,
 "gold": ("#d4a017", "#f59e0b", "#120e05") + D, "neon": ("#22d3ee", "#a3e635", "#05080f") + D, "forest": ("#166534", "#65a30d", "#f3f7f1") + L, "coffee": ("#92400e", "#b45309", "#faf5ef") + L,
 "graphite": ("#64748b", "#94a3b8", "#0f1115") + D,
 "lavender": ("#7c3aed", "#c026d3", "#f6f2fc") + L,
 "crimson": ("#dc2626", "#f97316", "#140a0a") + D,
 "sand": ("#b45309", "#d97706", "#fbf7ee") + L,
 "teal-dark": ("#0d9488", "#2dd4bf", "#061312") + D,
 "study-docs": ("#008000", "#ba2121", "#0c0f14") + D,
 "ember": ("#ea580c", "#facc15", "#120c07") + D,
 "iris": ("#6366f1", "#22d3ee", "#0a0b18") + D,
 "moss": ("#4d7c0f", "#a3e635", "#f4f8ee") + L,
 "berry": ("#be185d", "#7c3aed", "#fbf1f7") + L,
 "steel": ("#475569", "#38bdf8", "#0b1118") + D,
 "peach": ("#fb7185", "#fdba74", "#fff5f2") + L,
 "jade": ("#047857", "#34d399", "#06120d") + D,
 "cobalt": ("#1d4ed8", "#60a5fa", "#f2f6ff") + L,
 "plum": ("#86198f", "#e879f9", "#150816") + D,
 "amber": ("#b45309", "#fbbf24", "#fdf8ec") + L,
 "paper": ("#2563eb", "#7c3aed", "#f7f7fb") + L, "mint": ("#10b981", "#84cc16", "#f1fbf6") + L}
LAYOUTS = ("center", "split", "minimal", "bold")
ICON = '<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="#fff" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12l5 5L20 7"/></svg>'
def build(name, tagline, services, contact, theme="indigo", lang="en", layout="center"):
    a, b, bg, fg, cbg, bd, mu = THEMES.get(theme, THEMES["indigo"]); e = html.escape
    layout = layout if layout in LAYOUTS else "center"
    cards = "".join('<div class="card"><div class="ic">%s</div><h3>%s</h3><p>Ask us how %s can help your business.</p></div>' % (ICON, e(s), e(name)) for s in services)
    rows = "".join('<li><span class="ic">%s</span><div><h3>%s</h3><p>Ask us how %s can help your business.</p></div></li>' % (ICON, e(s), e(name)) for s in services)
    css = f"""*{{box-sizing:border-box}}body{{margin:0;font-family:system-ui,-apple-system,"Segoe UI","Noto Sans Devanagari",sans-serif;background:{bg};color:{fg};line-height:1.6}}
.wrap{{max-width:1040px;margin:auto;padding:0 20px}}nav{{display:flex;justify-content:space-between;align-items:center;padding:22px 0}}.logo{{font-weight:800;font-style:normal;background:linear-gradient(135deg,{a},{b});-webkit-background-clip:text;color:transparent;font-size:20px}}
.btn{{display:inline-block;padding:12px 22px;border-radius:12px;background:linear-gradient(135deg,{a},{b});color:#fff;text-decoration:none;font-weight:600;box-shadow:0 8px 24px {a}55}}
h1{{font-size:clamp(34px,7vw,64px);line-height:1.05;margin:0 0 14px}}.hero p{{color:{mu};font-size:18px;margin:0 0 24px}}h3{{margin:10px 0 4px}}.card p,li p{{color:{mu};margin:0}}
.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:18px;padding:30px 0}}.card,li{{background:{cbg};border:1px solid {bd};border-radius:18px;padding:22px}}
.ic{{display:inline-grid;place-items:center;width:44px;height:44px;border-radius:12px;background:linear-gradient(135deg,{a},{b});flex:none}}
.cta{{margin:30px 0 50px;padding:36px;border-radius:22px;text-align:center;background:linear-gradient(135deg,{a}44,{b}44);border:1px solid {bd}}}footer{{padding:24px 0;text-align:center;color:{mu}}}
.hero{{padding:70px 0 50px;text-align:center;background:radial-gradient(600px 300px at 50% 0,{a}33,transparent)}}
ul{{list-style:none;padding:0;margin:0;display:grid;gap:12px}}li{{display:flex;gap:16px;align-items:flex-start}}li h3{{margin-top:0}}"""
    if layout == "split": css += f".hero{{display:grid;grid-template-columns:1.2fr 1fr;gap:30px;text-align:left;align-items:center;background:none}}.art{{aspect-ratio:1;border-radius:28px;background:linear-gradient(135deg,{a},{b});box-shadow:0 20px 60px {a}55}}@media(max-width:700px){{.hero{{grid-template-columns:1fr}}.art{{aspect-ratio:2}}}}"
    if layout == "minimal": css += f".hero{{text-align:left;padding:50px 0 20px;background:none}}h1{{font-size:clamp(30px,6vw,52px)}}nav{{border-bottom:1px solid {bd}}}.cta{{background:none;text-align:left}}"
    if layout == "bold": css += f".hero{{background:linear-gradient(135deg,{a},{b});color:#fff;border-radius:0 0 40px 40px;padding:90px 20px 70px;margin:0 -20px}}.hero p{{color:#ffffffd9}}.hero .btn{{background:#fff;color:{a};box-shadow:none}}nav .logo{{-webkit-text-fill-color:initial;background:none;color:{fg}}}"
    hero = {"center": f'<section class="hero"><h1>{e(name)}</h1><p>{e(tagline)}</p><a class="btn" href="#contact">Get in touch</a></section>',
            "split": f'<section class="hero"><div><h1>{e(name)}</h1><p>{e(tagline)}</p><a class="btn" href="#contact">Get in touch</a></div><div class="art"></div></section>',
            "minimal": f'<section class="hero"><h1>{e(name)}</h1><p>{e(tagline)}</p><a class="btn" href="#contact">Get in touch</a></section>',
            "bold": f'<section class="hero"><h1>{e(name)}</h1><p>{e(tagline)}</p><a class="btn" href="#contact">Get in touch</a></section>'}[layout]
    body = f"<ul>{rows}</ul>" if layout == "minimal" else f'<section class="grid">{cards}</section>'
    return f"""<!doctype html><html lang="{e(lang)}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{e(name)}</title>
<style>{css}</style></head><body><div class="wrap">
<nav><div class="logo"><i>{e(name)}</i></div><a class="btn" href="#contact">Contact</a></nav>
{hero}
{body}
<section class="cta" id="contact"><h2>Let's talk</h2><p>{e(contact)}</p></section><footer>&copy; {e(name)}</footer></div></body></html>"""
def parse(spec):
    p = [x.strip() for x in spec.split("|")]
    while len(p) < 6: p.append("")
    return dict(name=p[0] or "Your Business", tagline=p[1], services=[s.strip() for s in p[2].split(";") if s.strip()][:6] or ["Service One"], contact=p[3] or "[contact details]", theme=p[4] or "indigo", layout=p[5] or "center")
if __name__ == "__main__":
    t = time.time(); out = build(**parse(sys.argv[1] if len(sys.argv) > 1 else sys.stdin.read())); sys.stdout.write(out)
    sys.stderr.write("built %d bytes in %.1f ms\n" % (len(out), (time.time() - t) * 1000))
