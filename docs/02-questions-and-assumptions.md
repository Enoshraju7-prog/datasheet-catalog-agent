# Questions for the sales rep, and my assumptions

> What I'd ask before the call, and what I assumed when I couldn't ask. Each assumption is easy to change.

## Questions for the sales rep

1. **Are these 20 datasheets the full range for the demo, or a sample?** Which products sell most?
2. **Can we get 10–20 real customer or distributor emails?** The demo queries should come from their real questions.
3. **Which TOPS should customers see: base or Super mode, sparse or dense?** The datasheets mix them.
4. **Is the IGX Orin 700's 1,705 TOPS with the optional discrete GPU?** Should we also show the number without it?
5. **The NRU-120S says 22 TOPS, but its AGX Xavier module says 32.** Which should we trust?
6. **Should end-of-life products (Jetson TX2, NRU-120S, reComputer Industrial J2012) still appear?** Hidden, or shown with a warning?
7. **Do they want price, stock or lead time in the agent?** That needs their store or ERP data, not datasheets.
8. **Which generic chatbot vendor are we up against,** and what did it show them?
9. **When the agent can't answer, where should the hand-off go:** applications engineering, a form, or sales?
10. **What should website customers see, compared with their Sales team?** For example: are datasheet conflicts
    (Review sheet) internal only, and are EOL products shown to customers with a warning?
11. **Which product family should go first** in a pilot, and who on their side can grade answers (pass or fail)?
12. **Can their applications engineers spend 30 minutes "grilling" the agent** with their hardest recent questions,
    before the demo or right after it?

## My assumptions

| Assumption | Why | If it's wrong |
|---|---|---|
| The 20 PDFs are current, and the datasheet is the source of truth | It's the only source we have | Add their newer data as another source; conflicts go to Review |
| One row per product | Each PDF describes one product | Variants become rows; the Facts sheet already holds one value per row |
| Base and Super-mode values are separate columns | Mixing them gives wrong answers (40 vs 67 TOPS) | Nothing to change: both are kept |
| Sparse/dense is recorded only where printed | Guessing would be inventing a spec | Fill it in `corrections.csv` once they tell us |
| A missing value means "not stated", never "No" | "Not stated" is honest; "No" can lose a sale | — |
| EOL products stay in the catalog, flagged, never recommended | Customers still ask about them | One filter change |
| Price, stock and lead time are out of scope | They aren't in the datasheets (except one $249 dev kit price) | Join their ERP/store data by part number |
| English only | All datasheets are in English | — |
| Customers and Sales see the same answers | No rule for different audiences was given | Scope what each audience sees (question 10) |
