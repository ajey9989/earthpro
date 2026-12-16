# Specification (summary)

**Goal.** Help a researcher investigate environmental change in a chosen region and time window,
with every finding traceable to a source and every conclusion reviewed by a person.

**Users and roles.** admin (users), researcher (regions, investigations, rules), reviewer
(reads all investigations, records report decisions), viewer (read only).

**Core flow.** Region → investigation → agents analyse → evidence → hypotheses → report → human review.

**Domains.** Vegetation, water, climate, flood, habitat, wildlife occurrence, mapped infrastructure.

**Rules that are not negotiable.**
- Never fabricate data, and never substitute synthetic data for observations.
- Show source and date for observations; list missing data.
- Support scores are not probabilities; hypotheses are not proven causes.
- Simulations and predictions are labelled as such.
- Threatened species locations are never mapped.
- Agents run only fixed, typed tools: no arbitrary SQL, code or permission changes.

**Frontend visual direction.** Dark glass design with a scroll-driven planet, adapted from the
"Ascend" landing concept; sales content replaced with real sources and system facts.

Current status against this specification: [PROGRESS.md](PROGRESS.md) and [LIMITATIONS.md](LIMITATIONS.md).
