# Orchestrate Campaign Agent

An AI agent I built for the HackerRank Orchestrate hackathon. The problem was called "Are the Campaigns Working?"

For each case, the agent decides which ads to fund, in which markets, and with how much budget. It worked on 500 cases. Every decision had to stay within the budget and the given limits.

## How it works

1. **Tools** get the data. `tools.py` reads the campaign records, delivery reports, ad limits and test results.
2. **Metrics** are calculated by code. `metrics.py` builds one evidence pack for the case, so the model does not have to do the maths itself.
3. **The brain** makes the decision. `brain.py` sends the evidence to an LLM, and the LLM reads the case and decides where the money should go. The decision is not hard coded and it is not rule based.
4. **The checker** validates the answer. `checker.py` checks the budget, the caps and the limits before the final answer is saved. If something is wrong, the plan is fixed or sent back.

The brain is separate from the rest of the agent. Any user can enter their own API key and the rest of the code stays the same.

## Files

- `code/tools.py` reads the dataset.
- `code/metrics.py` calculates the metrics and builds the evidence pack.
- `code/brain.py` talks to the LLM.
- `code/agent.py` connects all the parts and runs one case.
- `code/checker.py` validates the final plan.
- `code/run_samples.py` runs the sample cases and compares the answers.

## Setup

The hackathon dataset is not included in this repo. Keep it in a folder called `dataset`, or point the code to it:

```bash
export ORCHESTRATE_DATASET=/path/to/dataset
export GROQ_API_KEY=your-own-key
cd code
python run_samples.py
```

Never put your API key in the code. Always keep it in the environment.

## What I learned

An agent should not be only rules, and it should not depend only on the model. Code is better for calculations and validation. The model is better for understanding the case and making the decision.

This was my first proper step in learning how AI agents work. Still learning and building through hackathons.
