# 28 - Business model, pricing hypotheses and unit economics (INIT-0141)

## Customer segments

| Segment | Value prop | Willingness to pay |
|---------|-----------|-------------------|
| Active job seeker (individual) | Save 20h/week on job search | €20-50/month |
| Career switcher | Tailored applications + interview prep | €30-80/month |
| Bootcamp graduate | Fast first-job placement | €15-30/month |
| Freelancer | Continuous client prospecting | €40-100/month |
| Outplacement agency | Manage 10-50 candidates | €200-500/month (B2B) |
| School / bootcamp | Placement rate improvement | €500-2000/month (B2B seat) |

## Pricing hypotheses

### Model A — Free private beta
- Goal: gather feedback, measure value
- Gate: invitation only, telemetry consent required
- Timeline: current → next 2 months

### Model B — Freemium + paid tier
- Free: 10 applications/month, no auto-send
- Paid (€29/month): unlimited applications, auto-send, interview prep
- Risk: free tier cannibalizes paid; strong value at free level

### Model C — Success-fee constraints
- No monthly fee; percentage of first salary
- Legal complexity, deferred revenue, hard to enforce

### Model D — Local-first license
- One-time purchase (€99-299) for self-hosted version
- Suitable for privacy-conscious or technical users
- Zero cloud cost for FastJobCrawler

### Model E — B2B seats
- €30-50/seat/month for schools, outplacement, agencies
- Higher LTV, lower churn, procurement cycle is longer

## Preferred beta-to-paid path

1. Free beta → measure onboarding completion and first-workflow rate
2. Gate: user finds ≥5 relevant openings in first session
3. Gate: user generates and reviews first letter
4. Upgrade trigger: auto-send requires paid plan
5. Target: 30-day paid conversion ≥ 15% of completed onboardings

## Profitability gates (before scaling)

- [ ] Cost per active user < €5/month (infrastructure only)
- [ ] Avg workflow compute time < 3 min
- [ ] Letter generation success rate > 80%
- [ ] Sendability rate (channel found) > 60%
- [ ] User NPS ≥ 40 after 2 completed workflows

## Unit economics model

```
Revenue per user:        €29/month (paid tier)
Infrastructure cost:     €3-5/month
Inference cost:          €1-2/month (at 50 workflow runs/month)
Support + oncall:        €2/month (amortized)
---
Gross margin:            ~75% at scale
Break-even:              ~20 paying users on current server
```
