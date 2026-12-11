from __future__ import annotations

SAMPLE_TRANSCRIPTS = [
    {
        "meeting_label": "meeting_a",
        "title": "[SAMPLE / DEMO] Meeting A – Website Improvements (Discovery Call)",
        "client_name": "Northstar Local Directory",
        "is_sample": True,
        "raw_text": """[00:00] Consultant (Alex): Thanks for joining today, Maya. Let's review your goals for improving your Brilliant Directories site.
[00:24] Client (Maya): First, our visitors complain about website search. When someone searches for a service or product keyword, results feel disorganized and don't prioritize featured listings. We need better website search relevance.
[01:12] Consultant (Alex): Understood. Are there specific search fields or priority rules you want?
[01:30] Client (Maya): We definitely want search priority weighting and searchable custom fields. Also, we need product filters in the search sidebar — specifically category dropdowns, location radius filtering, and maybe multi-select custom field facets, though I'm not 100% sure which filter facets our members will actually fill out yet.
[02:35] Consultant (Alex): Good note — we should clarify the exact custom facet fields before build. What about mobile?
[02:50] Client (Maya): We need an improved mobile experience. Right now our mobile header menu wraps awkwardly and product cards look cramped on phones. Do we need a native iOS app, or just responsive web improvements? Actually let's stick to responsive mobile web improvements — no native mobile app in this phase.
[03:45] Consultant (Alex): Any target deadline or constraints?
[04:00] Client (Maya): We want to launch these website improvements by November 30, 2026. Also, we must keep our existing member database intact and avoid breaking Pretty URLs for SEO.
[04:38] Client (Maya): Oh, one more thing — can you send us sample filter layouts by Friday? I'll send over our current Google Maps API key credentials tomorrow so radius search works.
[05:05] Consultant (Alex): Sounds great. We will validate what is native configuration versus custom widget work and send a clear Scope of Work.""",
    },
    {
        "meeting_label": "meeting_b",
        "title": "[SAMPLE / DEMO] Meeting B – E-Commerce Workflow",
        "client_name": "Artisan Guild Marketplace",
        "is_sample": True,
        "raw_text": """[00:00] Consultant (Alex): Today we're scoping your E-Commerce workflow on Brilliant Directories. What are the core priorities?
[00:25] Client (David): Number one is checkout improvements. Right now buyers get confused between membership signup and digital product cart checkout, and we want promo coupon codes enabled cleanly at checkout.
[01:15] Consultant (Alex): Got it. What about notifications after an order is placed?
[01:30] Client (David): We need automated order notifications — customized email confirmations with invoice numbers, PLUS instant WhatsApp and SMS order alerts sent to vendors when a product sells.
[02:18] Consultant (Alex): Email templates are native, while SMS/WhatsApp will depend on an external webhook or Twilio/Zapier setup. Let's check payment integration too.
[02:42] Client (David): For payment integration, we want Stripe checkout for cards, and ideally automatic Stripe Connect multi-vendor split payouts where our platform takes 12% and the vendor gets 88% instantly. Also, we need real-time FedEx multi-vendor shipping rate calculation at checkout.
[03:35] Consultant (Alex): Those two — multi-vendor split payouts and live shipping rate calculation — may hit platform limitations and require custom middleware or external APIs. Are you open to external middleware if native support isn't available?
[04:05] Client (David): Yes, if needed, though our budget prefers native configuration wherever possible. We also depend on Stripe verifying our merchant account before testing live payments. Target launch is December 15, 2026.""",
    },
    {
        "meeting_label": "meeting_c",
        "title": "[SAMPLE / DEMO] Meeting C – Follow-Up (Scope Review for Website Improvements)",
        "client_name": "Northstar Local Directory",
        "is_sample": True,
        "raw_text": """[00:00] Consultant (Alex): Thanks for reviewing the Meeting A baseline, Maya. What changes or updates do you have?
[00:22] Client (Maya): A few important updates. First, regarding website search: we tested the built-in priority search and that stays unchanged.
[00:48] Client (Maya): Second, for product filters — instead of just basic category and location radius filters, we are MODIFYING the requirement to require full multi-select AJAX custom field facets with live result counts without page reload.
[01:35] Client (Maya): Third, we decided to REMOVE the mobile header menu redesign from this phase because our marketing team is handling a separate branding refresh next quarter. So please remove the mobile experience overhaul from scope.
[02:15] Client (Maya): Fourth, we want to ADD a brand new requirement: automated CSV member directory export synced nightly to our external CRM via webhook or REST API.
[02:55] Client (Maya): Finally, because of the added CRM sync and AJAX filter work, we are changing our target launch deadline from November 30, 2026 to December 18, 2026. Also, could you throw in a custom iOS mobile app if time permits?
[03:30] Consultant (Alex): A custom iOS mobile app would be out of scope for this web engagement, so we'll flag that clearly in the change comparison and revised estimate.""",
    },
]
