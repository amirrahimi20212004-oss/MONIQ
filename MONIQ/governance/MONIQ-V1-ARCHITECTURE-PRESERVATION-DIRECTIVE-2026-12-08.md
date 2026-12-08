# MONIQ V1 — Architecture preservation and resource-constraint directive

| Item | Value |
|---|---|
| Received | 2026-12-08, from the owner, after the MacBook environment report (8 GB RAM, 10.1 GB free disk) |
| Status | **Owner instruction in force.** Recorded verbatim below (formatting normalised to Markdown, wording unchanged) |
| Relationship | Adds to `MONIQ-V1-MASTER-DIRECTIVE-2026-12-08.md`; does not replace it. Changes it causes are tracked in `MONIQ-V1-CHANGE-RECORD.md` |

---

Recommended Claude model: Claude Opus
Effort: High

## Mission

Re-engineer the MONIQ V1 development strategy to overcome the limitations of the current development environment without sacrificing the product's intended intelligence, functionality, privacy, or long-term wearable vision.

The 8 GB M2 MacBook and its available storage are engineering constraints. They are not permission to reduce MONIQ to a basic speech-to-text application.

## 1. Non-negotiable product vision

Preserve the following capabilities as core system requirements:

- Live speech recognition and captions.
- Anonymous speaker diarisation.
- Environmental sound detection.
- Conversational context.
- Intelligent event prioritisation.
- Visual and haptic notifications.
- Local-first processing.
- A credible progression towards a wearable device.

Do not remove, silently weaken, or redefine these requirements to make development easier.

## 2. Architecture investigation

Design and evaluate a modular architecture containing:

1. Speech intelligence.
2. Speaker intelligence.
3. Environmental intelligence.
4. Context intelligence.
5. An intelligence coordination layer.
6. A presentation and notification layer.

Investigate event-driven execution, streaming inference, model quantisation, shared processing, model unloading and workload scheduling.

Do not assume every subsystem must operate its most computationally expensive model continuously.

## 3. Computing architecture

Evaluate three distinct environments:

- Development: M2 MacBook with 8 GB RAM.
- Portable processing: smartphone or dedicated compute module.
- Wearable: glasses hardware, sensors, display and haptics.

Compare phone-assisted, dedicated-compute and hybrid architectures.

The final architecture must not depend on the MacBook remaining physically connected to the user.

Cloud processing may be investigated but must not become a mandatory dependency without an explicit privacy, security, latency and cost assessment.

## 4. Model selection

Create an evidence-based model comparison.

Evaluate:

- Accuracy.
- Memory consumption.
- CPU/GPU requirements.
- Latency.
- Model size.
- Offline functionality.
- Power consumption where measurable.
- Licensing and commercial-use restrictions.

Investigate compact and quantised models, but never assume smaller automatically means better.

Do not choose final models before benchmarking them.

## 5. Resource management

Reassess the 30 GB free-storage requirement.

Determine:

- Actual minimum development storage.
- Recommended working storage.
- Dataset storage requirements.
- Model storage requirements.
- Temporary build requirements.

Identify safe ways to manage storage without deleting unknown user files.

Do not install unrelated Second Sight dependencies into the MONIQ environment.

## 6. Performance gates

Propose measurable acceptance criteria for every subsystem.

Include:

- Accuracy.
- Latency.
- Memory.
- Reliability.
- Offline performance.
- Resource consumption.

Distinguish proposed targets from experimentally verified results.

## 7. Governance and document changes

Read the existing MONIQ repository before modifying anything.

Preserve historical decisions, audit findings and existing evidence.

Do not silently overwrite the previous strategy or claim that previous research has been invalidated.

Create a documented change record identifying:

- Existing requirement or decision.
- Proposed change.
- Reason.
- Consequences.
- Evidence required.
- Approval status.

Do not mark milestones complete without evidence.

Do not begin human testing, recruitment or collection of identifiable participant data without resolving the existing legal and governance restrictions.

## 8. Execution protocol

Work in small, reviewable stages.

For every stage:

1. State the objective.
2. Inspect the relevant existing files.
3. Present the proposed changes.
4. Implement only authorised changes.
5. Run relevant tests.
6. Record test results.
7. Update the development log.
8. Update milestone status.
9. Notify me when the stage is complete.

Do not silently move onto the next stage.

If a decision requires my approval, stop and ask.

## Final instruction

Your responsibility is to make MONIQ technically achievable without compromising its intended intelligence.

Optimise the engineering, not the ambition.

Do not confuse a limitation of the current development machine with a limitation of the product we are building.
