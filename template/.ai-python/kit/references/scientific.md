# Scientific computing in Python

Use this reference when the Scientific profile applies. Apply
[ENG-CON-01](../engineering/requirements.md#eng-con-01) to interfaces and
[ENG-TEST-01](../engineering/requirements.md#eng-test-01) to test design.

- State physical units, dimensional consistency, conversions, assumptions,
  validity limits and boundary conditions in interfaces, fixtures and
  docstrings. Check conservation laws and invariants where applicable, including
  at boundary cases.
- Prefer stable formulations. Explain relevant floating-point roundoff and
  conditioning. Justify absolute and relative tolerances by scale, units and
  conditioning. A known conserved total and an independently determined
  tolerance make an appropriate oracle.
- Use analytical solutions or independent reference data and record test input
  provenance. Test convergence for numerical approximations when applicable.
- Record toolchain, platform, input versions, seeds, thread counts and
  algorithm settings when results depend on them. Review sensitivity to those
  conditions and distinguish evidence of reproducibility from model validity.

Use pytest and project-approved numerical dependencies such as NumPy when
warranted. The profile recommends NumPy-style docstrings and the project's
`[docstrings].format` sets the effective syntax. Selecting the profile adds
no runtime dependency. [Scientific Python Development Guide](https://learn.scientific-python.org/development/).
