# Agent design

LangGraph: orchestrator → one specialist at a time → evidence agent → report agent.

Order: vegetation, water, climate, flood, habitat, wildlife, infrastructure. Climate and water
feed flood; change polygons feed infrastructure.

- Specialists are **deterministic**. Each calls one method on a fixed `Toolbox`; inputs and
  outputs are Pydantic models. There is no SQL, shell or code-execution tool.
- A failing source or insufficient data becomes a "missing data" entry, never a guessed value.
- Every run is recorded (agent, input, output, status, timings) in `agent_runs`.

## Evidence and hypotheses
Quality = lowest source quality × data coverage. Four hypotheses have explicit weighted rules:
drought_stress, local_clearing, inundation, water_depletion.

`support = (Σ weight·quality supporting − Σ weight·quality contradicting) / Σ weight`, clipped to 0..1.

Status: insufficient_evidence (under half the rule weight answerable), supported (≥ 0.4 and two
independent sources), contradicted, or weakly_supported.

## Optional language model
Off unless `ENABLE_LLM=true` and credentials exist. Model `claude-opus-5-5` (override `LLM_MODEL`).
It receives only evidence statements and hypotheses. Its summary is discarded if it cites an
unknown evidence ID, cites none, or contains a number absent from its input. These checks cannot
catch every misleading sentence, so human review still applies. This path has not been run
against the live API.
