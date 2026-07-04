# Sleep FSM Unification Review

## Scope

This document compares the `WPC Sleep`, `MF SW Sleep`, and `PSU Sleep` sequences from
[Fail_Safety.pdf](/C:/Users/User/Downloads/Fail_Safety.pdf) and proposes a single
finite state machine (FSM) that can be shared across all three controllers.

The goal is to replace three similar but inconsistent sleep sequences with:

- one common sleep FSM
- one common slipup recovery FSM
- one controller-specific profile per ECU

This direction is intended for embedded C implementation and should be compatible with
MISRA C style constraints.

## Source Review Summary

The PDF shows three separate left-hand sleep sequences and one almost identical
right-hand `Slipup Recovery` sequence reused across all pages.

### Sequence Comparison

| Item | WPC Sleep | MF SW Sleep | PSU Sleep |
| --- | --- | --- | --- |
| Sleep trigger | `IGN OFF` and LP/diagnostic/power-off related conditions | `IGN OFF` followed by `Request_NO_COM_State` | `IGN OFF` followed by CAN sleep condition calculation |
| Entry condition complexity | High | Low | High |
| Full COM handling | Explicit `FULL_COM` request path before `NO_COM` | Not shown as mandatory | Not shown as separate mandatory state |
| NO_COM handling | Explicit request and response path | Direct request to sleep after `NO_COM` request | `PNC146/PNC153 NO_COM` request and confirmation |
| Platform sleep sequence | Limited in diagram | Limited in diagram | Explicit `EcuM_RequestSleep` and `EcuM` sleep sequence |
| Abort / wake-up | `LP_OK` and `BCAN wake-up` path visible | `IGN ON` wake-up path visible | Wake-up source handling is explicit after sleep request |
| Slipup recovery | Reused | Reused | Reused |
| Timeout/reset behavior | Present | Present | Present |

## Review Findings

### 1. Sleep entry policy is inconsistent

`WPC` and `PSU` perform richer precondition filtering before moving deeper into sleep.
`MF SW` is comparatively direct. As a result, the same system-level event, `IGN OFF`,
does not mean the same thing for all controllers.

Impact:

- sleep latency differs by controller
- failure triage becomes controller-specific
- regression test cases cannot be shared cleanly

### 2. Sleep success criteria are different

The three diagrams use different practical end conditions:

- `WPC`: communication mode transition dominates the flow
- `MF SW`: `NO_COM` request and completion dominate the flow
- `PSU`: `NO_COM` plus `EcuM` sleep sequence dominate the flow

Impact:

- system-level "sleep complete" definition is ambiguous
- some controllers may be considered asleep before others
- reset/recovery timing can become non-deterministic

### 3. Slipup recovery is duplicated but not abstracted

The right-hand `Slipup Recovery` path is nearly the same across all three pages:

1. `SESSION_START`
2. session transition check
3. `WAIT_GATE_OPEN`
4. gate open accepted
5. `WAIT_SHUTDOWN`
6. shutdown transition check
7. timeout handling
8. `RESET_REQUESTED / Reset`

Impact:

- repeated logic will drift over time
- fixes to one ECU can miss the others
- document and implementation divergence becomes likely

### 4. Timeout ownership is unclear

The diagrams refer to time-based expectations such as `3s`, `5s`, and timeout checks,
but the owner of each timer is not consistently defined.

Impact:

- false reset risk
- uncontrolled overlap between communication timers and platform timers
- weak traceability for safety review

### 5. Wake-up and abort paths are not normalized

Each sequence has its own wake-up or abort triggers:

- `WPC`: LP/BCAN-related wake-up path
- `MF SW`: `IGN ON`
- `PSU`: wake-up source reconfiguration during the platform sleep path

Impact:

- abort handling is scattered
- common verification strategy is difficult
- edge cases during IGN bounce or network wake-up are harder to prove

## Design Principle

The three controllers should not own three separate sleep state machines.

They should share:

- one common sleep FSM
- one common recovery FSM
- one normalized event interface

They should differ only by controller profile:

- whether precondition filtering is required
- whether `FULL_COM` must be requested first
- whether platform sleep sequence is required
- timer values

## Unified Sleep FSM

### Top-Level States

The proposed common FSM uses these states:

1. `SLEEP_IDLE`
2. `SLEEP_WAIT_PRECONDITION`
3. `SLEEP_REQUEST_FULL_COM`
4. `SLEEP_REQUEST_NO_COM`
5. `SLEEP_WAIT_NO_COM`
6. `SLEEP_REQUEST_PLATFORM_SLEEP`
7. `SLEEP_WAIT_PLATFORM_SLEEP`
8. `SLEEP_COMPLETE`
9. `SLEEP_ABORT`
10. `SLEEP_RECOVERY`

### Normalized Input Events

Raw ECU-specific signals should be normalized before entering the FSM.
The FSM should not directly parse WPC-only or PSU-only signal names.

Recommended abstract inputs:

- `sleep_request`
- `abort_request`
- `precondition_met`
- `full_com_ready`
- `no_com_ready`
- `platform_sleep_ready`
- `recovery_session_started`
- `recovery_gate_open_accepted`
- `recovery_shutdown_accepted`

### Controller Profiles

| Profile Item | WPC | MF SW | PSU |
| --- | --- | --- | --- |
| `use_precondition` | Yes | No or minimal | Yes |
| `use_full_com_request` | Yes | No | No |
| `use_platform_sleep` | No or minimal | No | Yes |
| `precondition_hold_ms` | Yes | 0 | Yes |
| `full_com_timeout_ms` | Yes | 0 | 0 |
| `no_com_timeout_ms` | Yes | Yes | Yes |
| `platform_sleep_timeout_ms` | 0 | 0 | Yes |

## Unified Slipup Recovery

Recovery should be identical for all three controllers.
Only timer values should vary if justified.

### Recovery Substates

1. `RECOVERY_SESSION_START`
2. `RECOVERY_WAIT_GATE_OPEN`
3. `RECOVERY_WAIT_SHUTDOWN`
4. `RECOVERY_RESET_REQUESTED`

### Recovery Policy

- enter recovery on any mandatory phase timeout
- start session transition monitoring
- wait for gate open accept
- wait for shutdown acceptance
- request reset on timeout or failed transition
- return to `SLEEP_IDLE` only through a clearly defined reset or reinitialization path

## Proposed State Flow

```mermaid
stateDiagram-v2
    [*] --> SLEEP_IDLE
    SLEEP_IDLE --> SLEEP_WAIT_PRECONDITION: sleep_request
    SLEEP_WAIT_PRECONDITION --> SLEEP_REQUEST_FULL_COM: precondition_met and use_full_com
    SLEEP_WAIT_PRECONDITION --> SLEEP_REQUEST_NO_COM: precondition_met and not use_full_com
    SLEEP_WAIT_PRECONDITION --> SLEEP_ABORT: abort_request
    SLEEP_WAIT_PRECONDITION --> SLEEP_RECOVERY: precondition timeout
    SLEEP_REQUEST_FULL_COM --> SLEEP_REQUEST_NO_COM: full_com_ready
    SLEEP_REQUEST_FULL_COM --> SLEEP_ABORT: abort_request
    SLEEP_REQUEST_FULL_COM --> SLEEP_RECOVERY: full_com timeout
    SLEEP_REQUEST_NO_COM --> SLEEP_WAIT_NO_COM
    SLEEP_WAIT_NO_COM --> SLEEP_REQUEST_PLATFORM_SLEEP: no_com_ready and use_platform_sleep
    SLEEP_WAIT_NO_COM --> SLEEP_COMPLETE: no_com_ready and not use_platform_sleep
    SLEEP_WAIT_NO_COM --> SLEEP_ABORT: abort_request
    SLEEP_WAIT_NO_COM --> SLEEP_RECOVERY: no_com timeout
    SLEEP_REQUEST_PLATFORM_SLEEP --> SLEEP_WAIT_PLATFORM_SLEEP
    SLEEP_WAIT_PLATFORM_SLEEP --> SLEEP_COMPLETE: platform_sleep_ready
    SLEEP_WAIT_PLATFORM_SLEEP --> SLEEP_ABORT: abort_request
    SLEEP_WAIT_PLATFORM_SLEEP --> SLEEP_RECOVERY: platform timeout
    SLEEP_RECOVERY --> SLEEP_RECOVERY: recovery substates
    SLEEP_ABORT --> SLEEP_IDLE
    SLEEP_COMPLETE --> [*]
```

## Embedded C Structure

Recommended implementation structure:

- one `enum` for main states
- one `enum` for recovery substates
- one context structure for state and timers
- one immutable profile structure per controller
- one periodic `MainFunction`
- no dynamic allocation
- no recursion
- no hidden state transitions outside the FSM module

### Recommended Module Split

- `sleep_fsm.h`: public types and interfaces
- `sleep_fsm.c`: state transition logic
- upper integration layer: raw signal to normalized event mapping

### Integration Boundary

The upper layer remains controller-specific and maps raw conditions to abstract inputs.

Examples:

- `WPC`: LP, BCAN wake-up, diagnostic status, WPC power status
- `MF SW`: IGN state and communication request state
- `PSU`: CAN sleep conditions, PNC state, `EcuM` progression

This separation avoids leaking ECU-specific naming into the common FSM.

## MISRA-Oriented Implementation Guidance

The implementation should follow these constraints:

- explicit-width integer types
- no dynamic memory
- no function-like macros for state logic
- no fall-through switch branches
- null pointer checks at module boundary
- one exit point where practical
- state transition helper isolated in one module
- output command flags cleared every cycle before use

Recommended review items:

- all state transitions covered by test
- all timer expirations covered by test
- abort path coverage from every active phase
- recovery path coverage from every timeout-producing phase

## Expected ECU Mapping

### WPC

- use precondition filtering
- require `FULL_COM` before `NO_COM`
- allow abort on LP wake-up or network wake-up
- route timeout to common recovery FSM

### MF SW

- minimal precondition filtering
- direct `NO_COM` request path
- abort on `IGN ON`
- route timeout to common recovery FSM

### PSU

- use CAN sleep precondition filtering
- direct `NO_COM` request path
- require platform sleep sequence after `NO_COM`
- route timeout to common recovery FSM

## Recommendation

The correct unification target is not "one identical sequence drawn three times."
It is:

- one reusable sleep FSM
- one reusable recovery FSM
- three thin profile adapters

This provides better determinism, lower maintenance cost, and clearer safety review
traceability than the current document structure.
