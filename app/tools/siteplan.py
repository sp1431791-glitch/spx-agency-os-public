#!/usr/bin/env python3
"""Plan-first helper: turns a brief into plan.md (sitemap, sections, copy checklist, theme/layout choice, open questions) in ms. Rule-based, no LLM, no network.
Usage: python3 siteplan.py "Name | Tagline | Service A; Service B | contact | industry" > plan.md   (industry: food, health, edu, tech, shop, other)"""
import sys, time
PICK = {"food": ("coffee", "split"), "health": ("mint", "center"), "edu": ("paper", "minimal"), "tech": ("neon", "bold"), "shop": ("sunset", "center"), "other": ("indigo", "center")}
def plan(name, tagline, services, contact, industry="other"):
    th, ly = PICK.get(industry, PICK["other"])
    q = [x for x, v in (("tagline", tagline), ("contact", contact)) if not v or v.startswith("[")]
    return "# Site plan: %s\n\n## Choice\nTheme **%s**, layout **%s** (rule for industry '%s'; change with the 5th and 6th fields of the SITE: spec).\n\n## Sitemap\n1. Home: hero (name, tagline, one button)\n2. Services: %d cards (%s)\n3. Contact block: %s\n\n## Copy checklist (owner must supply or approve)\n- Real service descriptions (builder prints neutral filler)\n- Real photos/logo (none are generated; no stock images used)\n- Prices, hours, address, legal pages if you collect data\n\n## Open questions\n%s\n\n## Build command\n`SITE: %s | %s | %s | %s | %s | %s`\n" % (name, th, ly, industry, len(services), "; ".join(services), contact or "missing", "\n".join("- missing: " + x for x in q) or "- none from the brief", name, tagline, "; ".join(services), contact, th, ly)
def parse(spec):
    p = [x.strip() for x in spec.split("|")]
    while len(p) < 5: p.append("")
    return dict(name=p[0] or "Your Business", tagline=p[1], services=[x.strip() for x in p[2].split(";") if x.strip()] or ["Service One"], contact=p[3], industry=p[4] or "other")
if __name__ == "__main__":
    t = time.time(); sys.stdout.write(plan(**parse(sys.argv[1]))); sys.stderr.write("planned in %.2f ms\n" % ((time.time() - t) * 1000))
