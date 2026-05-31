# 25 - Commercialization, cloud and business-model planning

## Product framing

FastJobCrawler should not be sold merely as a job-board scraper. The stronger framing is a real-world autonomy/productivity system where the first operational vertical is job-search automation: discovery, enrichment, profiling, tailored artifacts, application tracking, sendability, follow-up, interview preparation, evidence and observability.

## Deployment options to compare

1. Local-first beta server on the dedicated machine with neural accelerator.
2. Single-tenant hosted instance for high-trust early customers.
3. Multi-tenant cloud with strict isolation and cost controls.
4. Hybrid mode: local inference plus cloud orchestration.
5. Bring-your-own API key mode for expensive LLM/image/inference features.

## Business-model hypotheses

- Free private beta in exchange for feedback and telemetry consent.
- Paid monthly subscription for individual job seekers.
- Local-first license for advanced users who run their own machine.
- Managed service / assisted job-search package.
- B2B seats for schools, bootcamps, career services or outplacement.
- Premium automation tier for higher volume, deeper company intelligence and more advanced interview preparation.

## Profitability gates

Before committing to cloud scale, measure:

- cost per active user;
- compute time per workflow;
- source crawl yield and failure rate;
- CV/letter generation cost and success rate;
- sendability/channel success rate;
- support and bug-resolution time;
- onboarding completion rate;
- weekly active usage;
- applications generated and sent per user;
- user-reported value and willingness to pay.

## Cloud readiness prerequisites

- accounts and sessions;
- tenant isolation;
- logging and telemetry;
- bug reports;
- backup/restore;
- secrets management;
- rate limiting;
- data export/deletion;
- admin/operator console;
- model/inference/provider abstraction;
- cost and quota limits per user/workspace.