# Exact arithmetic and blind review — Work handoff
Base application commit 6cc443c6d06c883ee8cea8b36756d11bfe7558ec. Blind review run 48782406692: 9/9 offline. Real inference run 48776205306: Qwen4 35B, Apertus 8B, Reflection Beam, all answered the synthetic caravan-margin question correctly (1400 EUR), collective synthesis complete; 43.661s. Deployment skipped. OVH paused until its stated reset; do not retry during the pause. Previous benchmark 48774349040: Nemotron Lightning 5/5, Mistral 2/5, Apertus malformed JSON; review incomplete and no judge. No claim of superiority.

## New feature
In Android chat, add a separate line:
```
Calcolo verificabile: 6800-(4800+350+250)
```
The exact rational parser uses BigInt, no eval, no external API, no extra inference calls. It checks only the user-supplied expression; operands and semantic interpretation are NOT certified. Decimal dot or comma, no thousands separators; basic arithmetic and parentheses; no arbitrary code or percentages (use factors). Nonterminating decimals return exact fractions. If a new intervention is present, only its expression is checked. The independent result is sent to the judge and prepended to the generated summary; generated prose remains explicitly unverified and is preserved even if inconsistent. No claim of full factual verification or deployment.

## Tests and next steps
CI workflow council-blind-review-qa.yml in branch council/exact-check-20261211. Check actual run for commit ea6100be94a2ff9c6aef688e8cf35d41d1be8fe5. Tests use fixtures and no external network calls. Review merge with current Work branch before any deployment; no merge to main, no new billing or credentials. Next: Android UI hint and independently structured evidence for other verifiable domains, then real multi-turn tests when providers permit and Android acceptance. No PC required.
