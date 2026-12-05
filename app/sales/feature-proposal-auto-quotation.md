# Feature proposal: WhatsApp auto-quotation (lead-catch kit)
Status: APPROVED by owner 2026-12-02; v0 (Telegram paste flow) built in app/quote/, see its README. Source: owner-forwarded reel (@kapilinfolife, Hindi), 2026-12-02. The reel's "29 seconds" is the creator's claim, untested by us.

## Problem
Wedding vendors (photographer, decorator, caterer) get "rate kya hai?" while busy on a shoot. A slow reply loses the lead. They reply late or with a vague number.

## Whose rate card
Important: the reel is about the CLIENT vendor's own rate card. Our `app/RATE_CARD.md` is the agency's price list for selling this kit. The feature reads a per-client rate card (a simple file the vendor fills once), not ours.

## Flow (human approves, never auto-send)
1. Setup once: vendor fills a rate-card file (services, price per package or per guest, city surcharges, date rules like peak season, advance %). We validate it with them.
2. Enquiry arrives on the vendor's WhatsApp.
3. LLM extraction (JSON): service, event date, city, guest count, budget, language. Missing fields get a short follow-up question drafted in the customer's language (Hindi/Hinglish/English).
4. Pricing is computed by plain code from the rate card, NOT by the LLM. The LLM only extracts fields and phrases the message. This prevents invented prices.
5. Draft quotation (short WhatsApp text, optionally a PDF) goes to the vendor on Telegram as an approval card: Approve / Edit / Skip. Nothing reaches the customer without a tap. (Same rule as our outbound policy.)
6. After approval, send. Log the lead (date, status) for the follow-up sequence in `followup-sequence.md`.

## Feasibility on our stack
- Rate card parse: easy. Use a structured file (YAML/CSV/Google Sheet). Parsing PDFs or photos of price lists is possible with an LLM but error-prone, so avoid it for v1.
- Extraction: easy. A small LLM on our free router, tier 'fast', JSON output, validated by code. Hinglish works with current models; test on 30 real-style sample chats first.
- Approval card: already how our bot works (Telegram).
- The hard part is the WhatsApp side, not the AI:
  - Reading and replying on a vendor's WhatsApp needs the official WhatsApp Business Platform (Cloud API). Reading chats by scraping or using unofficial libraries on personal accounts risks a ban and breaks WhatsApp's terms. Do not do that.
  - Cost (checked 2026-12-02, sources below): in India, from 1 Oct 2026, customer-started chats get 1,000 free service messages per number per month, then about Rs 0.115 each. Template messages the vendor starts (e.g. a follow-up after 24 h) are charged. Inbound messages are free. So a small vendor at tens of enquiries a month costs about Rs 0. Meta setup needs a business number and verification, and some Cloud API providers charge a monthly fee on top. This is the real Rs 0 risk.
  - Rs 0 fallback for v1: a "paste the customer's message to our Telegram bot" flow. Vendor forwards or pastes the enquiry, bot returns the draft quote, vendor copies it into WhatsApp. Weaker, but zero platform cost and no ban risk. Good for a pilot demo.
- Compliance: customer chats hold phone numbers and event details = personal data. Needs a consent/notice line and a retention rule (see `roles/knowledge/compliance-basics.md`, India DPDP). Do not store more than needed.

## Honest pitch to a vendor
"Your quote draft is ready in under a minute after an enquiry; you tap Approve." Do not promise 29 seconds, do not claim lead numbers or revenue gain. We have no client data yet.

## Effort and order
- v0 (about 1 day): Telegram paste flow + rate-card YAML + code pricing + LLM extraction + approval card, tested on sample chats. Demo-able to prospects.
- v1: WhatsApp Cloud API receive/reply for one pilot vendor, after the owner agrees to the platform setup.
- v2: PDF quote, calendar check for date clashes, follow-up sequence.

## Risks
- Wrong price = vendor loses money or trust. Mitigated by code pricing + approval tap.
- Rate cards with custom, negotiated pricing do not fit tidy rules. Offer "range + 'final after call'" wording.
- Platform terms and cost can change. Re-check before launch.

## Sources
https://waise.in/blog/whatsapp-service-messages-pricing-india
https://www.moneycontrol.com/technology/whatsapp-business-platform-pricing-changes-from-october-1-here-s-what-businesses-need-to-know-article-14042527.html
https://developers.facebook.com/documentation/business-messaging/whatsapp/pricing
