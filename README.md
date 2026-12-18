# HackerRank Orchestrate December 2026

This is my hackathon project. I made an AI agent that decides which ads should get money in which markets.

## My Participation in HackerRank Orchestrate

I took part in HackerRank Orchestrate December 2026. It was a 24 hour online hackathon.

The problem was "Are the Campaigns Working?".

🔗 Official Hackathon Link: https://www.hackerrank.com/hackerrank-orchestrate-december26

## Featured On LinkedIn

📣 [Check out the LinkedIn post here](https://www.linkedin.com/posts/dawoodsikandar_hackerrank-aiagent-hackathon-activity-7538716894275575809-KIP8)

## Event Overview

- **Dates:** December 12 to 13 2026
- **Hosted on:** HackerRank
- **Format:** 24 hour online hackathon
- **Problem:** "Are the Campaigns Working?"

## Project Info

| Field | Details |
|---|---|
| Developed by | Dawood Sikandar |
| Hackathon | HackerRank Orchestrate December 2026 |
| Platform | HackerRank |
| Date | December 12 to 13 2026 |
| Type | Hackathon project |
| AI Technology | LLM API |
| Language | Python |

## Result

🔗 Leaderboard: https://www.hackerrank.com/contests/hackerrank-orchestrate-december26/challenges/are-the-campaigns-working/leaderboard?name=Dawood+Sik

My final rank was 2559 out of 4459. My score was 51.5 out of 100.

## Certificate

[![HackerRank Orchestrate December 2026 certificate](certificate.png)](certificate.png)

🔗 [View full certificate](https://drive.google.com/file/d/12nnATY4ap2VEcpfQPDUzsF76mIjXSa_e/view?usp=sharing)

## Problem & Solution

Problem: A company runs many ads in different markets. Someone has to decide which ads to fund and how much money to give. There are limits also. Doing this by hand for 500 cases takes a lot of time.

Solution: My agent reads the data first. Then code does the calculations. After that the LLM takes the decision. In the end a checker checks the decision before saving it.

## How It Works

### Tools

tools.py reads ads and markets and reports from SQLite files.

### Metrics

metrics.py does the calculations and makes one pack of evidence. Reports after the decision date are hidden so future data does not change the decision.

### Brain

brain.py sends this evidence to the LLM. The LLM decides where the money should go. Nothing is hard coded and it is not rule based.

The brain is separate from the rest of the agent. Any user can enter their own API key and the rest of the code stays the same.

### Checker

checker.py checks the budget and limits. If something is wrong it is fixed or sent back.

## Implemented Features

### Data and Metrics

- Reads data from SQLite with SQL queries
- Finds cost per order for each ad and market
- Checks if the limit is crossed or not
- Hides future data

### Decision Making

- LLM takes the budget decision with a reason
- If both ads fail agent can give no money

### Validation

- Budget is checked before saving
- Caps are checked before saving
- Wrong decision is sent back for fixing

## Project Structure

```
orchestrate-campaign-agent/
├── code/
│   ├── tools.py          # Reads data from SQLite files
│   ├── metrics.py        # Does calculations and makes evidence pack
│   ├── brain.py          # Talks to LLM with your own API key
│   ├── agent.py          # Connects all parts and runs one case
│   ├── checker.py        # Checks budget and limits
│   └── run_samples.py    # Runs sample cases
├── certificate.png
├── .gitignore
└── README.md
```
## What I Learned

I learned that an agent should not be only rules. It should also not depend only on the model. Code is good for calculations and checking. The model is good for understanding and deciding.

This was my first proper step in learning AI agents. I am still learning through hackathons.

## Author

Dawood Sikandar

Developed for the HackerRank Orchestrate December 2026 hackathon on HackerRank.
