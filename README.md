# HackerRank Orchestrate December 2026

This is my hackathon project. I made an AI agent that decides which ads should get money in which markets.

## My participation

I took part in HackerRank Orchestrate December 2026. It was a 24 hour online hackathon. 

The problem was "Are the Campaigns Working?"

Official link: https://www.hackerrank.com/hackerrank-orchestrate-december26

Dates: December 12 to 13 2026

## Project info

| Field | Details |
|---|---|
| Developed by | Dawood Sikandar |
| Hackathon | HackerRank Orchestrate December 2026 |
| Platform | HackerRank |
| Date | December 12 to 13 2026 |
| Type | Hackathon project |
| AI | LLM API. Brain is separate so any user can add their own API key |
| Language | Python |

## Result

Leaderboard: https://www.hackerrank.com/contests/hackerrank-orchestrate-december26/challenges/are-the-campaigns-working/leaderboard?name=Dawood+Sik

My final rank was 2559 out of 4459. My score was 51.5 out of 100.

## Certificate

[![HackerRank Orchestrate December 2026 certificate](certificate.png)](certificate.png)

[View full certificate](certificate.png)

## Problem and solution

Problem: A company runs many ads in different markets. Someone has to decide which ads to fund and how much money to give. There are limits also. Doing this by hand for 500 cases takes a lot of time.

Solution: My agent reads the data first. Then code does the calculations. After that the LLM takes the decision. In the end a checker checks the decision before saving it.

## How it works

First tools.py reads ads and markets and reports from SQLite files.

Then metrics.py does the calculations and makes one pack of evidence. Reports after the decision date are hidden so future data does not change the decision.

Then brain.py sends this evidence to the LLM. The LLM decides where the money should go. Nothing is hard coded and it is not rule based.

In the end checker.py checks the budget and limits. If something is wrong it is fixed or sent back.

The brain is separate from the rest of the agent. Any user can enter their own API key and the rest of the code stays the same.

## Features

- Reads data from SQLite with SQL queries
- Finds cost per order for each ad and market
- Checks if the limit is crossed or not
- Hides future data
- LLM takes the budget decision with a reason
- Brain is separate. User can add their own API key
- If both ads fail agent can give no money
- Budget and caps are checked before saving

## Project structure

```
orchestrate-campaign-agent/
├── code/
│   ├── tools.py
│   ├── metrics.py
│   ├── brain.py
│   ├── agent.py
│   ├── checker.py
│   └── run_samples.py
├── certificate.png
├── .gitignore
└── README.md
```

## What I learned

I learned that an agent should not be only rules. It should also not depend only on the model. Code is good for calculations and checking. The model is good for understanding and deciding.

This was my first proper step in learning AI agents. I am still learning through hackathons.

## Author

Dawood Sikandar
