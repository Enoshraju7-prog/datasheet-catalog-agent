# Ask the agent

> Ask in plain English. The agent looks the answer up in the catalog and writes the source after every number.

<!-- fig: answer-preview -->

## What it does

- It uses **only the catalog**. It never answers a spec from memory and never searches the web.
- It puts a **source after every number**, for example *(Vecow_EAC_2100_datasheet.pdf p.1 row 24)*.
- It says **"not stated in the datasheet"** when a value is missing, and it says who can answer (NVIDIA sales or a distributor).
- It **passes on the catalog's warnings**: end of life, a disagreement between datasheets, a value with no margin.

## Where to ask

**In Claude Desktop** (best for the call). It needs no API key. The catalog is connected as a tool server, and a Claude Desktop Project carries the rules. The setup steps are in [the repo](../../demo/claude-desktop-project.md).

**In a terminal**, from the repo folder:

```bash
uv run ask "Does the Jetson Orin Nano 8GB give 67 TOPS at 15 W?"
```

## Good questions to try

- Which fanless boxes work at −20 °C from a 24 V supply?
- Compare the Jetson AGX Orin 64GB and the AGX Orin Industrial.
- Where does the datasheet say the AGX Thor T5000's plate temperature?
- What is the price of the IGX Orin 700? (It should say "not stated".)
