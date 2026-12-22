# Work handoff: statistics and propositional logic
Base exact-check checkpoint 6ba6696df8314d77eb6ef4788212b6f56ca63135; previous 12/12 offline test run 48783260824. Current branch council/stat-logic-20261211, CI trigger ccf8b6c8186324fac6d8d18c87e6ef7de7f4bb47. Check the actual run before claiming pass.

## New independent checks (no AI or external calls)
- Statistica verificabile: 18;2;11;7;9 — exact count, sum, mean, median, min, max, range and repeated modes. 1–12 numbers, up to 6 whole and 6 decimal digits, semicolon separators, dot or comma decimals; nonterminating mean returned as fraction.
- Logica verificabile: A -> B; A; ? B — exhaustive truth tables for propositional logic, maximum six variables and eight premises. Operators !, &, |, ->, parentheses. Distinguishes entailed, contradicted, undetermined, inconsistent premises; includes example valuations.
- Checks apply only to explicit user-provided data/formulas, not prose interpretation. User notes replace earlier check requests to avoid applying stale assumptions.
- Evidence goes to the judge and is displayed separately from uncertified generated synthesis. No additional inference requests; no claims about factual source verification or general programming correctness.
- Android composer includes optional syntax guidance. No live deployment or visual device acceptance claimed.

Next: improve human-readable evidence presentation, structured verification records even if AI synthesis fails, evaluate source verification with authorized tools and exact references. Integrate with current Work branch only after review; no main merge, no provider retry during pause, no paid calls.
