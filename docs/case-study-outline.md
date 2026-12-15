# Case study outline

1. **Problem** — teams cannot tell whether a prompt/RAG change helped.
2. **Constraints** — free tiers (512 MB RAM, cold starts, HF availability), NDA boundary, solo build.
3. **Approach** — configs x fixed test set -> deterministic scores -> side-by-side + traces + CI gate.
4. **Architecture** — diagram + one paragraph per component.
5. **Experiments** — each comparison, the numbers, what changed the result.
6. **What failed** — dead ends and fixes, straight from devlog.md.
7. **What I would do next.**


A rewrite done without reading the existing callers broke an existing contract. The test suite caught it right away, which is the reason to run tests after every change.

"Identical 57.1% scores on two very different outputs exposed that a fixed rule rubric measures format, not quality, and that skipped checks were inflating scores."

"Prompt A and prompt B still score identically even though they differ a lot. Format rules can't see audience fit or factual accuracy, and the 1B model expanded REST wrongly with no check catching it. That is the motivation for retrieval metrics and gold-answer evaluation in Phases 3-4." This is also your bridge into Phase 3.