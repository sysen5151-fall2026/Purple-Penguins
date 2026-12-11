# Deviation Log — Recipe Roulette

**Project:** Recipe Roulette  
**Baseline:** Innoslate XML10 model and Phase 5/Phase 6 repository implementation  
**Date:** November 3, 2026  
**Status:** Draft — team review and approval required

## 1. Purpose

This deviation log documents differences between the Recipe Roulette system model, its requirements, the component design, and the implemented software. It identifies where the implementation differs from the modeled architecture, where the model or requirements require clarification, and where verification evidence is incomplete.

Each deviation is evaluated according to its source, observed condition, potential impact, and proposed reconciliation. The purpose is to maintain consistency between the system architecture and the software implementation while ensuring that deviations are deliberate, justified, and traceable.

## 2. Deviation classifications

The following classifications are used throughout this log:

- **Implementation deviation:** The implemented software differs from the behavior or architecture represented in the approved model or specification.
- **Modeling/traceability issue:** The Innoslate model contains an incomplete, ambiguous, or potentially incorrect relationship, allocation, or functional definition.
- **Requirements gap:** A system requirement is not implemented or is not adequately allocated to a software component.
- **Verification gap:** The implementation may satisfy the requirement, but sufficient test evidence has not been established.
- **Documentation gap:** Required design, implementation, or review information is missing from the repository.

## 3. Deviation register

### DEV-001 — Deterministic pricing implementation instead of modeled LLM/web-search pricing

**Classification:** Implementation deviation  
**Affected elements:** C.2.4.4 — Request Submission Component; F.2.4.4 — Submit Recipe and Pricing Requests; C.3.3 — Retrieve Ingredient Pricing

**Expected/model behavior:** The Innoslate architecture represents ingredient pricing as part of the LLM/web-search-oriented pricing path.

**Observed implementation:** The repository obtains recipe recommendations through the recipe service and, when pricing is requested, uses the local `grocery_store_interface` implementation. Pricing is deterministic rather than retrieved through the modeled LLM/web-search process. The OpenAI adapter does not generate ingredient prices.

**Reason for deviation:** The Phase 6 implementation deliberately retained deterministic pricing to avoid relying on LLM-generated prices and to maintain predictable pricing behavior.

**Impact:** The implemented pricing architecture does not fully represent the modeled pricing subsystem. The application can calculate costs using its local pricing data, but it does not demonstrate live or web-retrieved grocery pricing.

**Proposed reconciliation:** Retain deterministic pricing for the current prototype and update the Innoslate model to reflect the implemented pricing source and interface. If live pricing is a required future capability, retain it as a planned capability rather than representing it as implemented.

**Verification/evidence:** Review `grocery_store_interface`, `recipe_service.py`, and the Phase 6 prompt log. Verify that pricing tests exercise the deterministic implementation.

**Status:** Implemented deviation; model reconciliation pending.  
**Owner/reviewer:** TBD

---

### DEV-002 — Retry behavior implemented within the LLM adapter rather than through a separate subsystem handoff

**Classification:** Implementation deviation / modeling issue  
**Affected elements:** F.2.5 — Resend LLM API Request; C.2.5; F.2.4.4; Requirement 2.9.1 — Failed Request Handoff

**Expected/model behavior:** The model represents failed request handling through a separate retry-related subsystem. Requirement 2.9.1 describes providing failed-request status and associated information for the retry process.

**Observed implementation:** Retry behavior is handled locally within the OpenAI adapter. Transient failures are retried by the adapter rather than being handed off to a separately implemented C.2.5 subsystem. The repository does not demonstrate a distinct subsystem receiving and managing the failed request.

**Reason for deviation:** The Phase 6 implementation kept retry handling within the existing adapter to avoid introducing additional subsystem complexity.

**Impact:** The current implementation provides retry behavior, but the architectural handoff represented in the model is not demonstrated. Requirement 2.9.1 is therefore only partially represented by the implementation.

**Proposed reconciliation:** For the current prototype, update the model to show retry handling as an internal responsibility of the LLM adapter or the appropriate allocated component. Update the requirement allocation and functional flows accordingly. If a separate retry subsystem is intended to remain part of the architecture, implement and verify the explicit handoff in a future iteration.

**Verification/evidence:** Review `llm_api_interface/openai_adapter.py` and `tests/test_openai_integration.py`. Confirm that tests exercise transient failures and retry exhaustion. Add a test for the final failure response if one is not already present.

**Status:** Retry implementation exists; architectural reconciliation pending.  
**Owner/reviewer:** TBD

---

### DEV-003 — Retry-count interpretation differs between stakeholder and system requirements

**Classification:** Requirements inconsistency / implementation decision  
**Affected elements:** STH.1.1.14; Sys.2.4.2; Phase 6 implementation

**Expected/model behavior:** STH.1.1.14 describes up to 10 retry attempts, while Sys.2.4.2 specifies a maximum of 10 total attempts.

**Observed implementation:** The Phase 6 implementation uses a maximum of 10 total attempts, including the initial request.

**Reason for deviation:** The Phase 6 implementation selected the system-level interpretation of 10 total attempts to establish a finite request limit.

**Impact:** The two requirement statements can be interpreted differently. If the stakeholder requirement means 10 retries after the initial attempt, the implementation permits one fewer retry than expected.

**Proposed reconciliation:** Confirm the intended interpretation with the project team. If the intended limit is 10 total attempts, revise the stakeholder-level wording or add a clarification that explicitly states that the initial request is included. Maintain consistent wording across the stakeholder and system requirements.

**Verification/evidence:** Review the retry loop and its tests. Confirm that the test suite verifies the exact number of total attempts.

**Status:** Implementation decision documented in Phase 6; formal requirement reconciliation pending.  
**Owner/reviewer:** TBD

---

### DEV-004 — Ambiguous responsibility of the Ingredients List Redundancy Removal component

**Classification:** Modeling/specification ambiguity  
**Affected elements:** C.2.4.3 — Ingredients List Redundancy Removal Device; F.2.4.3 — Specify Already-Owned Recipe Ingredients

**Expected/model behavior:** The component name suggests that it removes redundant ingredients, while its associated function describes specifying ingredients already owned by the user.

**Observed implementation:** The repository normalizes and deduplicates the user's owned-ingredient list and uses that information when matching generated recipe ingredients. It does not demonstrate removal of duplicate ingredients from generated recipes or removal of ingredients from the LLM request.

**Reason for deviation:** The model's component name and functional description do not clearly establish whether redundancy removal refers to the user's input list, generated recipe ingredients, or another operation.

**Impact:** The intended component responsibility is unclear, making it difficult to determine whether the implementation fully satisfies the component's specification.

**Proposed reconciliation:** Clarify the component's intended behavior. If its purpose is to normalize and deduplicate the user's owned-ingredient input, revise the component name and specification to reflect that responsibility. If it is intended to remove redundant ingredients from generated recipes, define that behavior and add corresponding implementation and verification tests.

**Verification/evidence:** Review the ingredient preparation and ownership-matching logic in `recipe_service.py` and the related functional tests.

**Status:** Clarification required; proposed model update pending.  
**Owner/reviewer:** TBD

---

### DEV-005 — Requirement 1.4.3 appears allocated to the wrong function

**Classification:** Modeling/traceability issue  
**Affected elements:** Requirement 1.4.3 — Submit Recipe and Pricing Requests; F.2.4.3; F.2.4.4

**Expected/model behavior:** The requirement titled “Submit Recipe and Pricing Requests” would logically correspond to F.2.4.4, which is also titled “Submit Recipe and Pricing Requests.”

**Observed model:** Requirement 1.4.3 is associated with F.2.4.3, “Specify Already-Owned Recipe Ingredients,” rather than F.2.4.4. The parent subsystem C.2.4 is also associated with the requirement.

**Reason for deviation:** The current function-level allocation appears inconsistent with the requirement's stated purpose.

**Impact:** The traceability relationship may incorrectly indicate that specifying already-owned ingredients alone satisfies the broader submission requirement. This weakens the accuracy of the functional traceability matrix.

**Proposed reconciliation:** Review the original requirement wording and confirm the intended allocation. If the requirement concerns the complete submission process, associate it with F.2.4.4. If F.2.4.3 has a separate ownership-related responsibility, identify or create the appropriate requirement rather than using 1.4.3 as its sole justification.

**Verification/evidence:** Review the Innoslate relationship between requirement 1.4.3 and functions F.2.4.3/F.2.4.4. Confirm the corrected relationship in a subsequent XML export.

**Status:** Model correction proposed; team confirmation pending.  
**Owner/reviewer:** TBD

---

### DEV-006 — JSON request formatting requirement lacks direct component/function traceability

**Classification:** Modeling/traceability issue  
**Affected elements:** Requirement 2.4.1.1 — JSON Request Formatting; F.2.4.2; C.2.4.2

**Expected/model behavior:** The JSON formatting requirement should be traceable to the function and component responsible for formatting and validating API requests.

**Observed model:** Requirement 2.4.1.1 traces to Sys.2.6.1 but does not have a direct satisfaction/allocation relationship to F.2.4.2 or C.2.4.2.

**Observed implementation:** The repository includes API request formatting and validation behavior in the request-processing path.

**Impact:** The implementation appears to provide relevant functionality, but the model does not clearly identify which component is responsible for satisfying the requirement. This creates a gap between implementation evidence and model traceability.

**Proposed reconciliation:** Add the appropriate relationship between requirement 2.4.1.1 and F.2.4.2/C.2.4.2, provided the requirement wording supports that allocation. Verify that the component specification explicitly describes the JSON formatting and validation responsibilities.

**Verification/evidence:** Review the API contract, request validation implementation, and related functional tests. Confirm the relationship in the updated Innoslate export.

**Status:** Implementation appears present; traceability correction pending.  
**Owner/reviewer:** TBD

---

### DEV-007 — Duplicate API request prevention is not implemented

**Classification:** Requirements gap  
**Affected elements:** Requirement 2.5.1 — Duplicate API Request Prevention; Sys.2.1.1

**Expected/model behavior:** The requirement calls for preventing duplicate API requests.

**Observed implementation:** The repository does not demonstrate an idempotency mechanism, request deduplication cache, or persistent request-state mechanism that prevents repeated client requests from triggering duplicate API operations.

**Reason for deviation:** The Phase 6 implementation explicitly deferred caching and persistent state.

**Impact:** Repeated submissions may trigger repeated API calls and associated processing or usage costs. The current implementation does not demonstrate satisfaction of requirement 2.5.1.

**Proposed reconciliation:** Either implement a request-deduplication mechanism and verify it with tests, or formally defer the requirement and update the project scope/model to identify it as not implemented in the current prototype. Do not claim this requirement is satisfied by the existing retry logic; retrying a transient failure and preventing duplicate client submissions are different behaviors.

**Verification/evidence:** Add tests demonstrating that repeated equivalent submissions are handled according to the intended idempotency policy. Review the request-handling and persistence design.

**Status:** Not implemented; deferred pending team decision.  
**Owner/reviewer:** TBD

---

### DEV-008 — Request-processing latency requirement lacks verification evidence

**Classification:** Verification gap  
**Affected elements:** Requirement 2.7.1 — Request Processing Latency; C.2.4

**Expected/model behavior:** The requirement specifies a request-processing latency target associated with preparation, validation, and initial submission, excluding LLM processing.

**Observed implementation:** The component is allocated to requirement 2.7.1 in the model, but the repository evidence reviewed does not establish a measurement or test proving that the specified latency target is met.

**Impact:** The requirement may be satisfied in practice, but compliance cannot be claimed without measured evidence. Changes to validation or request preparation could also affect response time.

**Proposed reconciliation:** Add a performance test or measurement procedure that isolates the activities included in the requirement. Record the test environment, measurement boundaries, sample count, and observed results. If the target is not met, document the corrective action.

**Verification/evidence:** Produce a repeatable performance test and retain its results in the repository or CI artifacts.

**Status:** Verification pending.  
**Owner/reviewer:** TBD

---

### DEV-009 — Failed-request handoff behavior is only partially demonstrated

**Classification:** Requirements/architecture gap  
**Affected elements:** Requirement 2.9.1 — Failed Request Handoff; C.2.4; C.2.5

**Expected/model behavior:** The model describes providing failed-request status and associated information to the retry-related subsystem.

**Observed implementation:** The application returns defined failure responses, including backend-failure status and HTTP 502/503 behavior, and handles retries locally within the adapter. It does not demonstrate the distinct subsystem handoff represented in the model.

**Impact:** The failure-reporting portion appears generally aligned with the requirement, but the modeled handoff is not demonstrated. The requirement should not be considered fully verified until the intended behavior is clarified and tested.

**Proposed reconciliation:** Coordinate this entry with DEV-002. Clarify whether the requirement is intended to describe a user/API failure response, a subsystem-to-subsystem handoff, or both. Update the requirement and model to match the selected architecture, then add tests for the resulting behavior.

**Verification/evidence:** Review the failure-handling code and route tests. Add explicit verification for the agreed handoff or failure-reporting behavior.

**Status:** Partially implemented; clarification and verification pending.  
**Owner/reviewer:** TBD

---

### DEV-010 — Cost-calculation helper is not explicitly represented in the functional architecture

**Classification:** Modeling/traceability issue  
**Affected elements:** `calculate_recipe_costs` in `recipe_service.py`; F.2.4; C.2.4

**Expected/model behavior:** System functions and component responsibilities should be represented in the functional architecture when they constitute distinct system behavior.

**Observed implementation:** The repository contains a `calculate_recipe_costs` helper that calculates recipe costs. The reviewed model does not identify this helper as a separate function or explicitly allocate it to a modeled component/function.

**Reason for deviation:** The helper was introduced as a service-level implementation detail rather than as a separately modeled system function.

**Impact:** The implementation contains behavior that is not directly visible in the functional architecture. This may be acceptable if the helper is merely an internal implementation detail, but its relationship to the cost-calculation responsibility should be clear.

**Proposed reconciliation:** Determine whether cost calculation is an internal step of an existing modeled function or a distinct system function. If it is internal, document its allocation within the relevant component specification. If it represents distinct externally meaningful behavior, add the appropriate function and traceability relationships to Innoslate.

**Verification/evidence:** Review `calculate_recipe_costs`, its callers, and the relevant cost-calculation tests. Confirm the chosen model treatment.

**Status:** Implemented helper; model allocation decision pending.  
**Owner/reviewer:** TBD

---

### DEV-011 — Component specifications are incomplete in the Innoslate export and repository

**Classification:** Documentation gap  
**Affected elements:** C.2.4.1 through C.2.4.4; `SPEC.md`; Chapter 9 component specification deliverables

**Expected/model behavior:** The selected second-level component should have a complete specification describing its purpose, behavior, interfaces, constraints, and applicable requirements.

**Observed model/repository:** The reviewed Asset descriptions for C.2.4.1 through C.2.4.4 are blank. The repository's `SPEC.md` contains headings for needs and acceptance criteria, data contract, and model response contract, but does not contain a completed component specification.

**Impact:** The implementation cannot be fully evaluated against a complete, approved component baseline. This also makes it difficult to determine whether implementation differences are intentional deviations or missing functionality.

**Proposed reconciliation:** Select the component being used for the Chapter 9 second-level implementation exercise and complete its specification. C.2.4.4 is a reasonable candidate because it represents the request-submission boundary and connects the recipe and pricing operations, but the team should confirm the selection. Complete `SPEC.md` or create a dedicated component specification and ensure that it agrees with the Innoslate model.

**Verification/evidence:** Review the completed specification against the component's requirements, interfaces, inputs, outputs, constraints, and implementation. Confirm that the document and Innoslate component description are consistent.

**Status:** Documentation incomplete; specification required.  
**Owner/reviewer:** TBD

---

### DEV-012 — Formal deviation log and prompt-log review metadata are incomplete

**Classification:** Documentation gap  
**Affected elements:** `docs/deviation-log.md`; `docs/prompt-log.md`; Chapter 9 documentation expectations

**Expected/model behavior:** Deviations and implementation decisions should be formally recorded and reconciled. Prompt records should contain the required review and attribution information.

**Observed repository:** The original repository did not contain a formal `docs/deviation-log.md`. The Phase 5 and Phase 6 prompt-log entries contain `[Manual confirmation required]` placeholders for team member, assistant/model, and reviewer information.

**Impact:** Although the prompt log captures important implementation decisions, the repository does not yet provide a complete formal record of deviations and approvals. Unresolved placeholders also reduce the auditability of the development process.

**Proposed reconciliation:** Add this deviation log to `docs/deviation-log.md`. Review every entry with the project team, replace placeholders with verified information, and record approval decisions. Link the relevant prompt-log entries, specifications, model revisions, and tests where applicable.

**Verification/evidence:** Confirm that `docs/deviation-log.md` is committed to the repository, all applicable prompt-log placeholders are resolved, and each deviation has an owner and disposition.

**Status:** Draft log prepared; team review and documentation completion pending.  
**Owner/reviewer:** TBD

---

## 4. Additional repository cleanup observation

### OBS-001 — Python cache files included in repository archive

**Classification:** Repository hygiene observation

**Observed condition:** The ZIP archive includes files under `tests/__pycache__`.

**Impact:** These generated files are not source artifacts and can create unnecessary repository noise or platform-specific differences.

**Recommended action:** Add `__pycache__/` and `.pytest_cache/` to `.gitignore` and remove tracked cache files from the repository.

**Status:** Cleanup recommended.

## 5. Reconciliation priorities

The following order is recommended to address the most consequential issues before considering the Chapter 9 work complete:

1. **Complete the selected component specification.** Establish an approved baseline against which implementation can be evaluated.
2. **Resolve architectural deviations.** Decide whether deterministic pricing and adapter-level retries are accepted design choices or temporary departures from the modeled architecture.
3. **Correct model traceability.** Review the allocation of requirement 1.4.3 and add the missing relationship for requirement 2.4.1.1.
4. **Disposition unimplemented requirements.** Determine whether requirement 2.5.1 is in scope for the current prototype or formally deferred.
5. **Clarify retry and failure requirements.** Reconcile the retry-count interpretation and the intended behavior of requirement 2.9.1.
6. **Establish verification evidence.** Demonstrate the latency requirement and confirm the relevant failure-handling and request-formatting tests.
7. **Complete the audit trail.** Resolve prompt-log placeholders, assign owners, and record team approval for each deviation.

## 6. Overall assessment

The current Recipe Roulette repository contains a functioning software prototype with meaningful implementation of recipe request preparation, API validation, ingredient ownership handling, recipe generation, pricing, and failure handling. However, the implementation and Innoslate model are not yet fully aligned. The most significant differences involve the pricing architecture, retry handling, duplicate request prevention, and incomplete component specifications.

The deviations documented here should be reviewed and dispositioned by the project team. A deviation should not be considered closed solely because it has been identified or described. Closure requires an agreed reconciliation decision, any necessary model or code changes, and supporting verification evidence.

**Final approval**

- Prepared by: TBD
- Reviewed by: TBD
- Approved by: TBD
- Approval date: TBD

