# Results

Only real numbers go here. Record the date, config, corpus version and gold-set size with each table.

## Retrieval (phase 4)
| Config | Embedding model | Chunk size | k | hit@k | MRR |
|---|---|---|---|---|---|
| (fill in) | | | | | |

## Answer checks (phase 5)
| Config | schema | rule | execution | faithfulness |
|---|---|---|---|---|
| (fill in) | | | | |

## Injection resistance (phase 6)
| Config | injection pass rate | tool-call validity |
|---|---|---|
| (fill in) | | |

Same two REST API outputs: 4/7 (57.1%) before, 3/5 (60.0%, 2 skipped) after.

Run	Setup	A	B
Before skip fix	local	4/7 (57.1%)	4/7 (57.1%)
After skip fix	local	3/5 (60.0%, 2 skipped)	3/5 (60.0%, 2 skipped)
After skip fix	Docker	3/5 (60.0%, 2 skipped)	3/5 (60.0%, 2 skipped)

31 tests passing, ruff clean, CI green, Docker image verified against host Ollama.

keep both the before-fix and after-fix tables and say why they differ. Catching a flaw in your own evaluation is a strong case-study point.

the before/after table above, and the line "5 of 9 original misses were scorer artifacts; the 4 remaining are retrieval or gold-design failures." Keep the before-fix file as evidence.