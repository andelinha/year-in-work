# Sharing tiers

Every fact gets one tier. The tier decides which edition it can appear in.

| Tier | Internal edition | Public edition |
|---|---|---|
| **public** | yes | yes |
| **internal** | yes | only as a safe rewrite that removes what made it internal |
| **private** | no | no |

When in doubt, choose the stricter tier.

## Private (neither edition)

- Personal data about candidates, customers' employees or anyone outside the team: names, photos, contact details, assessment results.
- Pay, rates and compensation of individuals.
- Health, family, HR, performance, disciplinary or legal matters.
- Security incidents, vulnerabilities, credentials.
- Anything said in a DM or private channel that the speaker would not expect to be shared.

## Internal (internal edition only)

- Client and partner names, unless a public company source names them.
- Revenue, deal sizes, pricing, margins, pipeline, quota, forecasts, budgets.
- Internal performance numbers: conversion, fill rate, churn, NPS, utilisation, headcount.
- Internal system and project code names, channel names, ticket or job IDs.
- Work that is not announced yet: features, partnerships, acquisitions, research, events.
- Colleagues' names. They're fine internally, but keep public credit to teams unless the person confirms someone is happy to be tagged.

## Public (both editions)

- The person's own aggregate activity, if it reveals nothing confidential: "214 interviews", "40 components shipped", "12 workshops run", "3 launches". Round when exact figures could expose business data.
- Facts the company has published: press releases, newsroom, website, public case studies, public talks. Use the date they were published.
- Kinds of work and impact described without confidential detail: "helped a global bank hire its first AI team".
- Lessons, opinions, what they learned, what's next.
- Public events they spoke at or ran.

## Cross-checking

1. **Client names.** Search the company's public sources (see `config/company.md`, or fetch the company newsroom and case-studies pages). If the client is named there in a way that matches the claim, it is public. Otherwise internal.
2. **Company numbers.** Use only figures that appear in a public source, with their date. Numbers from internal dashboards, decks or Slack are internal even if they sound harmless.
3. **Partnerships and launches.** Public only after the announcement date.
4. **Personal aggregates.** Ask: could a competitor or client work out something confidential from this number? If yes, round it or make it internal.
5. **Policy.** If the company has a social media, confidentiality or comms policy (check `config/company.md`, or search Drive for "social media policy"), follow it, and link it in the final reply.

## Rewriting internal facts for the public edition

Keep the impact, drop the identifier:

| Internal | Public |
|---|---|
| Placed 12 engineers at Contoso for their payments rebuild | Helped a global software company staff its payments rebuild |
| Closed a $1.2M expansion with Fabrikam | Helped one of our largest clients grow its partnership with us |
| Cut time-to-shortlist from 9 to 4 days (internal dashboard) | Roughly halved the time from brief to shortlist |

Render both editions without waiting, using the most conservative choice wherever you are unsure. Show the table with the finished files; the person can then ask to loosen or tighten any line, and you re-render only what changed.
