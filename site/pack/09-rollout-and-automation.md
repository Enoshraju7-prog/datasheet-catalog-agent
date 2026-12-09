# Rollout and automation

> How it would go live at NVIDIA Marketplace, and how a new batch of datasheets is added with one command.

## Rollout, in three steps

1. **Week 1: one product family, internal only.** Their applications engineers test the agent for 30 minutes with their hardest real questions. That call is the first evaluation.
2. **Pilot with Sales and applications engineers.** Every wrong or weak answer becomes a test question and a fix. The pass rate is measured before anyone else sees it.
3. **Distributors, then the website,** once the scores hold. Decide what each audience sees: for example, disagreements between datasheets may stay internal, while end-of-life warnings show to everyone.

## New datasheets: one command

```bash
uv run ingest datasheets.zip
```

1. **Receive.** Keeps only real PDFs, and lists every other file with the reason.
2. **Build.** Makes the Excel catalog and CSV copies, with no AI.
3. **Check.** Every value has a source, and every tool works on every product.
4. **Test the agent.** It asks questions made from the new catalog and checks the answers.
5. **Go live.** Only if everything passes. A report says what a person should review.

A datasheet in a layout it does not know is skipped and reported. New attribute names are listed, so a person can add them to the registry once.

See it run step by step on a real, messy zip: [Automation, a real example](https://datasheet-catalog-agent.vercel.app/automation/).
