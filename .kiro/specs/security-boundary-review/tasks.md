# Implementation Plan: Security Boundary Hardening

## Overview

Eleven tasks address the eight security findings from the boundary review. Tasks 1–3 add a path-confinement guard and input-ordering regression to the runtime execution layer. Tasks 4–5 tighten the output extraction regex. Tasks 6–11 add regression tests for tool-name validation, NaN propagation, upload-ID path traversal, copybook-name injection, and MCP server startup.

## Task Dependency Graph

```json
{
  "waves": [
    ["1", "4", "6", "7", "9", "10", "11"],
    ["2", "3", "5", "8"]
  ]
}
```

## Notes

- Do not compile or execute any uploaded COBOL source in any task.
- The trusted binary allowlist in `server/config.py` must not be modified by any task here.
- Each task is independently testable with `pytest -q`.

## Relevant Files

- `runtime/execution.py` — add path confinement and symlink check (Finding 1)
- `runtime/output.py` — tighten output extraction regex and add line-anchor (Finding 3)
- `agent/orchestrator.py` — add explicit NaN guard before missing-fields check (Finding 5)
- `tests/test_execution_security.py` — new regression tests for Findings 1 and 2
- `tests/test_output.py` — additional regression tests for Finding 3
- `tests/test_specification.py` — parametrised tool name tests for Finding 4
- `tests/test_generation_api.py` — API-level tool name rejection tests for Finding 4
- `tests/test_agent_orchestrator.py` — NaN error message tests for Finding 5
- `tests/test_analysis_api.py` — upload ID path traversal tests for Finding 6
- `tests/test_pipeline_security.py` — new regression tests for Finding 7
- `tests/test_mcp_server.py` — startup edge case tests for Finding 8

## Tasks

- [x] 1. Add path confinement guard to `execute_cobol_program`
  - In `runtime/execution.py`, BEFORE the existing `executable = Path(executable_path).resolve()` line, build `unresolved = Path(executable_path)` and immediately call `if unresolved.is_symlink(): raise CobolExecutionError("Symbolic links are not permitted as executables: ...")`. Only after that check passes, resolve the path with `executable = unresolved.resolve()`. Then verify `executable.relative_to(PROJECT_ROOT)` succeeds; on `ValueError` raise `CobolExecutionError("Executable is outside the project root: ...")`.
  - Derive `PROJECT_ROOT` from `Path(__file__).resolve().parents[1]` at module level (mirrors `server/config.py`).
  - Verify existing tests `test_execute_loan_calculator` and `test_execute_zero_interest_loan` still pass.
  - _Requirement: 1.1, 1.2, 1.4_

- [x] 2. Write regression tests for path confinement (Finding 1)
  - Create `tests/test_execution_security.py`.
  - `test_rejects_executable_outside_project_root`: create a temporary executable file in `tmp_path` (outside project root) and assert `CobolExecutionError` with "outside the project root".
  - `test_rejects_symlinked_executable`: create `link` in `tmp_path` as a symlink pointing to any file (e.g. the real loan calculator binary), pass `str(link)` directly to `execute_cobol_program`, and assert `CobolExecutionError` with "Symbolic links". The symlink itself is what must be rejected, before any resolution occurs.
  - _Requirement: 1.1, 1.2_

- [x] 3. Write regression test for input ordering (Finding 2)
  - Add `test_input_order_follows_spec_not_caller_dict` to `tests/test_execution_security.py`.
  - Monkeypatch `subprocess.run`, supply inputs in reverse key order, and assert that `stdin_data` lines match spec-property order (principal first, then annual_rate, then months).
  - _Requirement: 2.2_

- [x] 4. Add line-anchor to output extraction regex (Finding 3)
  - In `runtime/output.py`, change each compiled pattern from `rf"{re.escape(label)}\s*:\s*([-+]?\d+(?:\.\d+)?)"` to `rf"^{re.escape(label)}\s*:\s*([-+]?\d+(?:\.\d+)?)"` and add `re.MULTILINE` to the flags.
  - This ensures that a label embedded mid-line in COBOL diagnostic text does not match.
  - _Requirement: 3.1, 3.2_

- [x] 5. Write regression tests for output extraction edge cases (Finding 3)
  - Add to `tests/test_output.py`:
    - `test_first_match_wins_when_spoofed_label_precedes_real_label`: stdout with an `EVIL: 0` line before `MONTHLY PAYMENT:659.95` must return `659.95`.
    - `test_first_occurrence_returned_when_label_appears_twice`: stdout with the same label twice must return the first value.
    - `test_bare_sign_with_no_digits_raises`: stdout `"MONTHLY PAYMENT: -\n"` must raise `OutputExtractionError`.
  - _Requirement: 3.1, 3.2, 3.3, 3.4_

- [x] 6. Add parametrised tool name regression tests (Finding 4)
  - In `tests/test_specification.py`, add `test_rejects_invalid_tool_names` parametrised with `["1abc", "abc-def", "ABC", "abc def", "", "abc!", "_abc"]`.
  - In `tests/test_generation_api.py`, add `test_api_rejects_invalid_tool_names` parametrised with the same set, posting to `/api/generation/{upload_id}` and asserting HTTP 400.
  - _Requirement: 4.1, 4.2_

- [x] 7. Add explicit NaN guard to orchestrator (Finding 5)
  - In `agent/orchestrator.py`, inside `understand_request`, before the `missing` list check, add:
    ```python
    nan_fields = [
        name for name, value in required.items()
        if isinstance(value, float) and math.isnan(value)
    ]
    if nan_fields:
        return AgentResponse(
            success=False,
            message="Please provide valid numeric values.",
            tool_name=tool_name,
        )
    ```
  - This runs before the `missing` check so a `nan` value returns "valid numeric values", not "missing information".
  - _Requirement: 5.1, 5.4_

- [x] 8. Write regression tests for orchestrator NaN handling (Finding 5)
  - Add to `tests/test_agent_orchestrator.py`:
    - `test_nan_rate_produces_valid_numeric_values_message`: request with `rate 0.0.5%` must produce `success=False` with "valid numeric values" in the message.
    - `test_nan_principal_produces_valid_numeric_values_message`: request with `principal 10,00,0` must produce `success=False` with "valid numeric values" and not "missing" in the message.
  - _Requirement: 5.2, 5.3, 5.4_

- [x] 9. Write upload ID path traversal regression tests (Finding 6)
  - Add to `tests/test_analysis_api.py`: parametrised `test_analysis_rejects_path_traversal_upload_id` with IDs `["../../../etc/passwd", "..%2F..%2Fetc%2Fpasswd", "not-a-uuid"]`, asserting HTTP 400 or 404.
  - Add to `tests/test_generation_api.py`: parametrised `test_generation_rejects_path_traversal_upload_id` with the same path-traversal IDs, asserting HTTP 400 or 404.
  - _Requirement: 6.1, 6.2, 6.3_

- [x] 10. Write copybook path-traversal regression tests (Finding 7)
  - Create `tests/test_pipeline_security.py`.
  - `test_copybook_resolved_by_name_ignoring_traversal_prefix`: call `_resolve_copybook_source("LOAN-RECORD.cpy", {"../../evil/LOAN-RECORD.cpy": source})` and assert it returns `source`.
  - `test_ambiguous_copybook_collision_raises`: call with two keys whose `Path.name` is the same and assert `AnalysisPipelineError` with "Ambiguous".
  - In `tests/test_upload_service.py`, add `test_rejects_copybook_with_path_traversal_filename`: call `validate_source_file("../../evil/FOO.cpy", valid_content)` and assert `UploadValidationError`.
  - _Requirement: 7.1, 7.2, 7.3_

- [x] 11. Write MCP server startup regression tests (Finding 8)
  - Add to `tests/test_mcp_server.py`:
    - `test_rejects_empty_program_configs`: call `create_mcp_server(program_configs=[])` and assert `ValueError` with "At least one COBOL program".
    - `test_rejects_duplicate_tool_names`: build a minimal config pair with the same `tool_name` and assert `ValueError` with "Duplicate MCP tool name".
    - `test_rejects_executable_path_that_is_a_directory`: build a config where `executable_path` is a `tmp_path` directory and assert `FileNotFoundError` with "COBOL executable not found".
  - _Requirement: 8.1, 8.2, 8.3_
