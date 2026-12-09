# How it works

> Two parts. A pipeline builds the catalog with no AI. An agent reads the catalog to answer questions.

## 1. The pipeline (no AI)

1. **Read.** Each PDF's spec table is read row by row, with its page and row number.
2. **Map.** A registry file maps each printed name ("Power Envelope") to a column with a unit.
3. **Parse.** Text such as "7–15 W" becomes two numbers, 7 and 15. A wrong unit is refused and reported.
4. **Check.** Rules look for disagreements, end of life and missing key values. Findings go to the Review sheet.
5. **Write.** The Excel file with its six sheets.

It runs with one command and takes seconds.

## 2. The agent

The agent never sees the whole catalog. For each question, the model picks one of **seven read-only tools**: find products, get a product, compare, get a source, search the text, list the fields, and read the Review findings. Python does the exact filtering and returns each value with its source. The model writes the answer, and a final check makes sure every number in it came from a tool.

The same tools work in Claude Desktop and in a terminal agent.

## More detail

- **Code and README:** [github.com/Enoshraju7-prog/datasheet-catalog-agent](https://github.com/Enoshraju7-prog/datasheet-catalog-agent)
- **Architecture, pipeline, code tour and test findings:** the [engineering site](https://datasheet-catalog-agent.vercel.app/architecture/)
- **What changed in v2, and the automation run step by step:** [What changed in v2](https://datasheet-catalog-agent.vercel.app/whats-new/) · [Automation, a real example](https://datasheet-catalog-agent.vercel.app/automation/)
