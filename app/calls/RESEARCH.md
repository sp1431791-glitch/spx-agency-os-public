# Outbound AI calls: rules, costs, what is free (research, 2026-12-02)
Not legal advice. Prices are public pages read on the date shown; confirm before paying. Items marked UNVERIFIED were not confirmed on a primary source.

## 1. Rules that apply
- TRAI TCCCPR 2018 (in force 28 Feb 2019) covers promotional SMS and voice calls; senders go through registration, preference (DND) checks and the DLT platform. Source: https://trai.gov.in/tcccpr and the Legal 500 explainer https://www.legal500.com/intelligence/india/privacy/marketing-consent-in-india-navigating-trais-tcccpr-and-the-dpdp-act (20 Nov 2026).
- Second Amendment, 12 Feb 2025: senders may not use normal 10-digit numbers for telemarketing. 140 series = promotional calls; 1600 series = transactional/service calls. Sources: https://trai.gov.in/sites/default/files/2025-02/PR_No.11of2025.pdf and https://trai.gov.in/sites/default/files/2025-02/Regulation_12022025.pdf
- A "Third Amendment 2026" exists and says TCCCPR compliance does not exempt a sender from the DPDP Act (Legal 500 link above). I did not read its full text.
- Registered vs unregistered telemarketer definitions: https://trai.gov.in/advice-telemarketers . A sender of commercial communication who is not registered is an "Unregistered Telemarketer".
- Calling hours: a vendor guide says promotional calls are generally limited to 9am to 9pm (https://edesy.in/blog/ai-outbound-calling-india-guide-2026). Secondary source; our gate uses a stricter 10 to 19.
- DND/NCPR: promotional calls must not reach numbers that opted out of that category. Our list must be scrubbed through a telemarketer or telephony provider. Edesy says it does not scrub for you (same link).
- DPDP: consent must be free, specific, informed, unconditional, unambiguous (Act s.6(1), explained at https://callmitra.ai/compliance/dpdp-consent-for-calls ). Rules notified 13 Nov 2025: https://www.dpdpa.in/dpdpa_rules_2025/dpdpa_rules_english_2.pdf . A gym owner's personal mobile is personal data; a business-listing number is greyer. Keep the source of every number and the purpose.
- AI-caller disclosure: I found no primary-source TRAI rule on it. Our script discloses "AI assistant" in the first line anyway (honest-copy rule).
- A cold call that only pitches is promotional, so the B2B gym calls are covered. UNVERIFIED: whether TRAI treats a B2B intro to a business landline differently. Assume covered.

## 2. What it would cost (rupees, before 18% GST)
Telephony and platform:
- Plivo India: domestic calls Rs 0.38/min outbound, 30-second pulse, number rental Rs 200/month, KYC before an Indian number, India data region required. Source: https://bananaflow.ai/blog/plivo-vs-twilio-vs-exotel/ (read 15 Nov 2026, secondary). UNVERIFIED: whether Plivo sells 140-series numbers; the promotional line normally comes via a registered telemarketer.
- Twilio to Indian mobiles $0.0496/min: https://www.twilio.com/en-us/voice/pricing/in . Twilio says outbound to India must come from international numbers (same bananaflow source), which does not give a compliant 140 line.
- Exotel: prepaid plans with credits, KYC in three stages (PAN, business details, signatory link). No public per-minute rate.
- Knowlarity: Inbound & Outbound contact center Rs 2,999/month, 30-second pulse: https://www.knowlarity.com/pricing/voice
- All-in AI calling platforms: Telleo from Rs 3.49 to 3.99/min (https://telleo.ai/pricing/), Edesy Rs 6/min pay-as-you-go with telephony at cost (https://edesy.in/blog/ai-outbound-calling-india-guide-2026; it also says up to 100 parallel calls per campaign).
Our own voice stack (Bodhan, https://console.bodhan.ai/pricing): TTS Rs 6 per 10,000 characters, STT (indic-transcribe) Rs 0.10 per audio minute. Our current key can only do TTS; STT needs a separate key (my test returned 403).

One pass over 103 gyms at about 1 minute each (rough estimate, mine):
- own build: telephony ~Rs 40 + STT ~Rs 10 + TTS ~Rs 40-60 = about Rs 100-120 per pass, plus Rs 200/month number, plus the unknown 140-series/telemarketer registration cost, plus an LLM that holds 100 parallel conversations (the free LLM provider already returns 429 at low volume, so this is a paid line item).
- all-in platform: about Rs 360-620 per 103 minutes.
So 103 calls is cheap in rupees. The blockers are KYC, the 140-series line and DND scrubbing, not the per-minute price. None of it is Rs 0.

## 3. Free options (real ones)
1. Walk-in visits to the 103 gyms in India with a 1-page demo on his phone. Not a telecom message at all. Best conversion and Rs 0.
2. He calls by hand from his own number using callmgr.py as the script/log helper (the dry-run log fits). Still commercial communication: scrub against DND first and stop after two refusals. UNVERIFIED: free bulk DND scrub for individuals.
3. Inbound instead: WhatsApp click-to-chat from a gym's own Google listing or Instagram, where THEY write first. Gets consent for free.
4. WebRTC/Telegram voice: free, but you can only ring people who installed the app. Useless for gym owners.
5. Self-hosted Asterisk/FreeSWITCH: the software is free but needs a paid SIP trunk to reach phones. Not a free path.

## 4. What I built (no call can happen)
app/calls/callmgr.py + README_hi.md. Demo result (synthetic "TEST GYM" leads, not the real list): 103 rows imported, 1 invalid number rejected, 17 blocked by the gate (6 DND-registered, 5 unknown scrub, 7 no recorded basis), 85 simulated calls ran at once with peak concurrency 85 (limit is 100); a second run at 22:00 was fully blocked by the calling window. RealDialer raises on purpose. Approval card (script hash + list hash) is created only with `python3 callmgr.py card`, and approving it records agreement only.
The real 103-gym list (PDF "India_Client_Prospects") is not in my sandbox; I need it as CSV or text to import it.

## 5. Recording customer calls (added 2026-12-02)
What I found (secondary sources, not a lawyer; sector regulators not covered):
- India has no statute that specifically bans a participant from recording their own call; the common reading is one-party consent (R.M. Malkani v State of Maharashtra, 1973), and recording a call you are NOT part of is unlawful. Sources: https://rmdialer.com/blog/call-recording-law-india-business/ , https://frejun.com/call-recording-compliance-india/
- One guide searched the TRAI, MeitY and DPDP texts and found NO rule that requires telling the caller about recording, but rates that finding medium confidence: https://callmitra.ai/compliance/ai-disclosure-and-call-recording
- Privacy risk: recording someone without telling them can breach the right to privacy (Supreme Court, 2017) and High Courts have differed: https://drmate.in/blog/call-recording-law-india-hospitals/
- DPDP: a recorded voice of an identifiable person is personal data. From 13 May 2027 a business that records sales calls needs a lawful purpose, consent or a legitimate use, a clear notice, a contract with any recording/AI-transcription vendor, security and erasure: https://www.dpdpaready.in/blog/posts/2026-12-01-call-recordings-voice-notes-meeting-recordings-dpdp-act/
- Practice: say in the first sentence that it is an AI/automated call and that it is recorded; say why, how long you keep it, and how to object: https://edesy.in/blog/ai-call-recording-consent-wording-india-2026 , https://talk.groweasy.ai/feed/call-recording-announcement
Decision built into the design: the opener says it is an AI assistant and that the call is recorded "for quality and follow-up", with an easy objection. If the customer objects the call ends and the recording is deleted; no-answer calls create no recording; kept recordings expire after 90 days unless a meeting was booked. Storing and listening to follow-ups: transcript + outcome + summary per call in calls.db (table recordings). Real audio capture needs a telephony line (paid), so it is simulated today.
