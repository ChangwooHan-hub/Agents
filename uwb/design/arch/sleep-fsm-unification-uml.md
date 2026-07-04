# Sleep FSM UML State Diagrams

This document converts the proposed unified Sleep FSM from
[sleep-fsm-unification.md](/C:/Users/User/git/uwb/design/arch/sleep-fsm-unification.md)
into UML-style state diagrams.

## Main Sleep FSM

```mermaid
stateDiagram-v2
    [*] --> SLEEP_IDLE

    SLEEP_IDLE --> SLEEP_WAIT_PRECONDITION: sleep_request

    SLEEP_WAIT_PRECONDITION --> SLEEP_REQUEST_FULL_COM: precondition_met\nand use_full_com_request
    SLEEP_WAIT_PRECONDITION --> SLEEP_REQUEST_NO_COM: precondition_met\nand not use_full_com_request
    SLEEP_WAIT_PRECONDITION --> SLEEP_ABORT: abort_request
    SLEEP_WAIT_PRECONDITION --> SLEEP_RECOVERY: precondition_timeout
    SLEEP_WAIT_PRECONDITION --> SLEEP_WAIT_PRECONDITION: wait precondition / hold timer

    SLEEP_REQUEST_FULL_COM --> SLEEP_REQUEST_NO_COM: full_com_ready
    SLEEP_REQUEST_FULL_COM --> SLEEP_ABORT: abort_request
    SLEEP_REQUEST_FULL_COM --> SLEEP_RECOVERY: full_com_timeout
    SLEEP_REQUEST_FULL_COM --> SLEEP_REQUEST_FULL_COM: request_full_com

    SLEEP_REQUEST_NO_COM --> SLEEP_WAIT_NO_COM: request_no_com

    SLEEP_WAIT_NO_COM --> SLEEP_REQUEST_PLATFORM_SLEEP: no_com_ready\nand use_platform_sleep
    SLEEP_WAIT_NO_COM --> SLEEP_COMPLETE: no_com_ready\nand not use_platform_sleep
    SLEEP_WAIT_NO_COM --> SLEEP_ABORT: abort_request
    SLEEP_WAIT_NO_COM --> SLEEP_RECOVERY: no_com_timeout
    SLEEP_WAIT_NO_COM --> SLEEP_WAIT_NO_COM: request_no_com

    SLEEP_REQUEST_PLATFORM_SLEEP --> SLEEP_WAIT_PLATFORM_SLEEP: request_platform_sleep

    SLEEP_WAIT_PLATFORM_SLEEP --> SLEEP_COMPLETE: platform_sleep_ready
    SLEEP_WAIT_PLATFORM_SLEEP --> SLEEP_ABORT: abort_request
    SLEEP_WAIT_PLATFORM_SLEEP --> SLEEP_RECOVERY: platform_sleep_timeout
    SLEEP_WAIT_PLATFORM_SLEEP --> SLEEP_WAIT_PLATFORM_SLEEP: request_platform_sleep

    SLEEP_ABORT --> SLEEP_IDLE: sleep_request cleared
    SLEEP_COMPLETE --> [*]

    state SLEEP_RECOVERY {
        [*] --> RECOVERY_SESSION_START
        RECOVERY_SESSION_START --> RECOVERY_WAIT_GATE_OPEN: recovery_session_started
        RECOVERY_WAIT_GATE_OPEN --> RECOVERY_WAIT_SHUTDOWN: recovery_gate_open_accepted
        RECOVERY_WAIT_GATE_OPEN --> RECOVERY_RESET_REQUESTED: recovery_gate_timeout
        RECOVERY_WAIT_SHUTDOWN --> RECOVERY_RESET_REQUESTED: recovery_shutdown_accepted
        RECOVERY_WAIT_SHUTDOWN --> RECOVERY_RESET_REQUESTED: recovery_shutdown_timeout
        RECOVERY_RESET_REQUESTED --> [*]: request_reset
    }
```

## Recovery FSM

```mermaid
stateDiagram-v2
    [*] --> RECOVERY_SESSION_START
    RECOVERY_SESSION_START --> RECOVERY_WAIT_GATE_OPEN: recovery_session_started
    RECOVERY_WAIT_GATE_OPEN --> RECOVERY_WAIT_SHUTDOWN: recovery_gate_open_accepted
    RECOVERY_WAIT_GATE_OPEN --> RECOVERY_RESET_REQUESTED: recovery_gate_timeout
    RECOVERY_WAIT_SHUTDOWN --> RECOVERY_RESET_REQUESTED: recovery_shutdown_accepted
    RECOVERY_WAIT_SHUTDOWN --> RECOVERY_RESET_REQUESTED: recovery_shutdown_timeout
    RECOVERY_RESET_REQUESTED --> [*]: request_reset
```

## Profile Notes

- `WPC`: `use_precondition = true`, `use_full_com_request = true`
- `MF SW`: direct `NO_COM` path, minimal precondition filtering
- `PSU`: `use_precondition = true`, `use_platform_sleep = true`
