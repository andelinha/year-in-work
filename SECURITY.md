# Security and privacy

Year in Work handles people's own work data, so privacy bugs are treated as security bugs.

## How data is handled

- The skill runs inside the user's own Claude session, with the tools and files that user connects. The renderer runs locally and makes no network requests.
- Nothing is posted, sent or uploaded on the user's behalf.
- Facts are sorted into public, internal and private tiers before anything is rendered; private data (candidates' or customers' personal data, pay, health, HR, legal or security matters) never appears in either edition.

## Reporting a problem

If you find a way the skill or renderer could leak private data into a public edition, run untrusted content as instructions, or otherwise put users at risk, **please report it privately**: open the repository's **Security** tab and choose **Report a vulnerability**. Please don't open a public issue for it.

You'll get an acknowledgement within a week. Fixes go into the latest version only.
