# Auto-quotation (lead-catch kit feature, v0)
Approved by owner 2026-12-02 (relayed via main). Proposal: ../sales/feature-proposal-auto-quotation.md
Files: engine.py (pricing by code from the rate card), extract.py (LLM + regex field extraction, LLM output is cross-checked against the customer's text), flow.py (ask-for-missing, merge across messages, approval card), ratecards/*.json.
Telegram (owner only): `/quote <customer enquiry text>` ; `/quotenew <text>` starts a fresh enquiry. Result is a draft in /approvals. Nothing is sent to anyone.
CLI: `python3 flow.py --no-llm --reset "<enquiry>"`
Rate card: copy ratecards/SAMPLE_photographer.json, fill the vendor's real prices. SAMPLE prices are made up. Never send a quote built from them.
Not built yet: WhatsApp Cloud API receive/send (needs the owner's go-ahead for platform setup), PDF quote, calendar clash check.
Tested: pricing, Hindi/Hinglish dates (Devanagari months too), lakh/hazar/k budgets, missing-field questions, approval card creation, tg_center command path. LLM extraction fell back to regex when the free provider returned 429, so the regex path is what is proven; the LLM path is untested live.

## हिंदी गाइड (Owner ke liye)
1. Telegram bot mein likho: /quote India mein shaadi 14 feb ko, photography, 200 log, budget 1 lakh
2. Agar kuch missing hai to bot batayega ki customer se kya poochna hai. Customer ka jawab phir /quote ke saath bhejo.
3. Poori jaankari ho jaye to bot quotation ka DRAFT banata hai. /approvals mein dekho.
4. Approve karne ka matlab sirf "shabd theek hain". Customer ko bhejna tum khud karoge. Bot kuch nahi bhejta.
5. Ye SAMPLE rate card hai (fake prices). Asli vendor ka rate card bharna zaroori hai.
