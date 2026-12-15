# HackerRank Orchestrate December 2026
A hackathon project. An AI agent that decides which ads to fund, in which markets and with how much budget.

## My Participation in HackerRank Orchestrate
This repo has my campaign agent. I made it during the HackerRank Orchestrate December 2026 hackathon.

🔗 Official Hackathon Link: https://www.hackerrank.com/hackerrank-orchestrate-december26

## Event Overview
- **Dates:** December 12-13, 2026
- **Format:** 24 hour online hackathon
- **Problem:** "Are the Campaigns Working?"

## Project Info
| Field | Details |
|---|---|
| Developed by | Dawood Sikandar |
| Hackathon | HackerRank Orchestrate December 2026 |
| Hackathon Platform | HackerRank |
| Hackathon Date | December 12-13, 2026 |
| Project Type | Hackathon Project |
| AI Technology | LLM API (pluggable brain, Groq by default) |
| Language | Python |

## Result
🔗 Leaderboard: https://www.hackerrank.com/contests/hackerrank-orchestrate-december26/challenges/are-the-campaigns-working/leaderboard?name=Dawood+Sik

- **Final rank:** 2559 out of 4448
- **Final score:** 51.5 out of 100
- **Output CSV:** 24.1 / 30
- **Code zip:** 18.6 / 30

## Problem & Solution
**Problem:** A company runs many ads in different markets. Someone has to decide which ads to fund, in which markets and how much budget to give. There are also limits that should not break. Doing this by hand for 500 cases is slow.

**Solution:** My agent reads the data from SQLite files. Code does the calculations. Then an LLM makes the decision from the evidence. In the end a checker checks every decision before it is saved.

## How It Works
1. **Tools** get the data. `tools.py` reads ads, markets, deliveries and reports from SQLite files.
2. **Metrics** are calculated by code. `metrics.py` makes one evidence pack for the case. So the model does not have to do the maths itself. Reports after the decision date are hidden. Future data should not change a decision.
3. **The brain** makes the decision. `brain.py` sends the evidence to an LLM. The LLM reads the case and decides where the money should go. Nothing is hard coded. It is not rule based.
4. **The checker** checks the answer. `checker.py` checks the budget, the caps and the limits. If something is wrong the plan is fixed or sent back.

The brain is separate from the rest of the agent. Any user can enter their own API key. The rest of the code stays the same.

## Implemented Features
### Data and Metrics
- **SQLite Data Reading:** Reads ads, markets, deliveries and reports with SQL queries.
- **Cost Per Outcome:** Finds how much one order costs for each ad and market.
- **Limit Check:** Checks if the secondary metric is within the limit.
- **Future Data Masking:** Hides reports after the decision date.
### Decision Making
- **LLM Decision:** The model reads the evidence and decides the budget split.
- **Pluggable Brain:** The LLM is separate from the architecture. Any user can enter their own API key.
- **Evidence and Reason:** Every decision has a reason and evidence with it.
- **No Funding Option:** If both ads fail the limit the agent can fund nothing.
### Validation
- **Budget Check:** Total money never goes above the case budget.
- **Cap Check:** No market gets more than its cap.
- **Eligible Market Check:** Money only goes to approved markets.
- **Repair Round:** If a decision breaks a rule, it goes back to be fixed.

## Project Structure
```
orchestrate-campaign-agent/
├── code/
│   ├── tools.py         # Reads the dataset from SQLite files
│   ├── metrics.py       # Calculates metrics and builds the evidence pack
│   ├── brain.py         # Talks to the LLM, pluggable with your own API key
│   ├── agent.py         # Connects all the parts and runs one case
│   ├── checker.py       # Validates the final plan
│   └── run_samples.py   # Runs the sample cases and compares the answers
├── .gitignore
└── README.md
```

## What I Learned
An agent should not be only rules. It should also not depend only on the model. Code is better for calculations and checking. The model is better for understanding the case and making the decision.

This was my first proper step in learning how AI agents work. Still learning and building through hackathons.

## Author
Dawood Sikandar

Developed for the HackerRank Orchestrate December 2026 hackathon.
