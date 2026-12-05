# kb-compliance-basics
Use when: reference for compliance basics (copied from our own verified knowledge note roles/knowledge/compliance-basics.md; where it says SKIP, REAL-but-paid or needs keys, that tool is NOT installed and only the idea applies).

# Compliance basics for what we build and send (not legal advice; check a lawyer before a big client)

Source: owner's reel "4 legal risks of vibe-coded apps", 2026-12-02. Each law checked against a primary or court source on 2026-12-02. Notes paraphrase and cite.

## 1. India: DPDP Act + DPDP Rules 2025 (children)
- A "child" is anyone under 18. Before processing a child's personal data you need verifiable consent of a parent or guardian and must check the parent is an identifiable adult (Rule 10): https://www.dpdpa.in/dpdpa_rules_2025/Rule_10.htm
- Rules were notified 14 Nov 2025 (PIB: https://static.pib.gov.in/WriteReadData/specificdocs/documents/2025/nov/doc20251117695301.pdf). A compliance site lists the children's-consent rule as effective 13 May 2027 (https://dpdp-compliance.in/dpdp-rules/rule-10-verifiable-consent-for-childrens-data). Date is from one secondary source; confirm in the Rules' commencement clause before quoting it to a client.
- The same source says children's-data failures can be penalised up to Rs 200 crore under the Act's schedule. Treat the figure as a ceiling, not a typical fine.
- For us: tutoring/coaching-institute clients (Aliganj) collect student data, often of under-18s. Collect the minimum, take a parent's consent, no tracking or targeted ads aimed at minors, a named contact for data requests.

## 2. EU/Germany: Google Fonts loaded from Google's servers
- LG Munich I, 20 Jan 2022, 3 O 17493/20: loading Google Fonts from Google's servers sent the visitor's IP to Google without consent; the operator was ordered to stop and pay EUR 100 (https://www.gesetze-bayern.de/Content/Document/Y-300-Z-GRURRS-B-2022-N-612, summary https://inth.com/enforcement/google-fonts-munich). First-instance ruling. The fix the court pointed at: fonts can be served locally.
- For us: self-host fonts on every site (download the font files, @font-face from our own domain). Also applies to other third-party embeds that leak the visitor's IP (CDNs for scripts, map and video embeds). Matters if a client has EU/German visitors.

## 3. California: CIPA and session-replay tools
- Plaintiffs sue websites under California's wiretap law (CIPA) for session-replay or tracking tools run without consent. Courts are split: a 2025 federal ruling held session replay does not violate it unless the tool interprets the communication (https://www.mlex.com/mlex/articles/2328351/us-judge-s-cipa-ruling-raises-bar-for-privacy-plaintiffs-targeting-session-replay); the Ninth Circuit revived part of another suit (https://www.reedsmith.com/our-insights/blogs/viewpoints/102ksuo/ninth-circuit-revives-session-replay-tracking-suit/). So the risk is real but unsettled.
- For us: no session replay or heatmap scripts on client sites without a consent banner. Our default stack has none.

## 4. USA: CAN-SPAM (commercial email)
- FTC rules: accurate headers and subject, identify the message as an ad, include a valid physical postal address, give a working opt-out, honour opt-outs within 10 business days, opt-out must work for at least 30 days after sending (https://www.govinfo.gov/content/pkg/GOVPUB-FT-PURL-LPS104106/pdf/GOVPUB-FT-PURL-LPS104106.pdf, https://www.ecfr.gov/current/title-16/chapter-I/subchapter-C/part-316).
- Applies to promotional email to US recipients. Indian recipients fall under DPDP and, for SMS/calls, TRAI rules (not researched here).

## Rules we apply to our own stack (his standing bar)
1. Self-host fonts and any asset that would leak visitor IPs.
2. No session replay, no tracking pixels without a consent banner.
3. Every outreach email carries an unsubscribe line and a real contact address. Outbound stays draft + approval card; opt-outs get honoured and logged.
4. Collect the least personal data; minors only with parent consent; say what we 