# Use cases

> Five questions NVIDIA Marketplace's applications engineers answer every day. Each one is a demo query you can run on the call.

| Use case | What the agent does | Show it with |
|---|---|---|
| **Which product fits my spec?** | Filters the catalog on every requirement, and lists near-misses with the exact value that is missing | [Query 1](04-demo-queries.md) |
| **How do two products compare?** | Side by side, with the warnings that matter: sparse vs dense TOPS, plate vs air temperature, pin-compatibility | [Query 2](04-demo-queries.md) |
| **Where does the datasheet say that?** | Any number, with its file, page, table row and the exact printed text | [Query 3](04-demo-queries.md) |
| **Spot the traps** | Two datasheets disagree, a number needs Super mode, a product is end of life | [Query 4](04-demo-queries.md) |
| **Know what is not there** | Price, lead time, unstated specs: it says "not stated" and who can answer | [Query 5](04-demo-queries.md) |

## Who is on the call

| Person | Cares about | Show them |
|---|---|---|
| Director of Applications Engineering | Will it ever give a customer a wrong spec? | Sources on every number; the disagreement it caught; "not stated" instead of a guess |
| Sales team | Faster answers for customers and distributors | "Which product fits?" and the comparison |

## Why this, and not a generic chatbot

- A chatbot reads PDFs at question time and can mix up look-alike numbers. This reads them **once**, checks them, and keeps each number in its own column.
- Every number in an answer must come from the catalog, with its page.
- It says when two datasheets **disagree**, before a customer finds out.
- Their engineers fix a value **once**, and every rebuild keeps the fix.
