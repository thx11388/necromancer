# Design Document

## Overview

This document describes the concrete security weaknesses found in Necromancer's eight security-relevant boundaries, the proposed code changes to close each gap, and the pytest regression tests that prove the fix. The review covers the boundary from COBOL upload through static analysis, tool specification generation, runtime input validation, subprocess execution, MCP tool routing, and the agent orchestrator — plus the output extraction regex. No uploaded source is compiled or executed in any fix.

---

## Architecture

Necromancer has six layers that cross security boundaries:

1. **Upload boundary** — `dashboard/upload_service.py` and `dashboard/app.py` receive untrusted filenames and content.
2. **Analysis boundary** — `dashboard/analysis_service.py` hands source text to `analyzer/pipeline.py`. Copybook resolution happens here.
3. **Generation boundary** — `dashboard/generation_service.py` and `generator/specification.py` turn analysis output into a tool specification.
4. **Runtime validation boundary** — `runtime/validation.py` checks inputs against the JSON Schema before passing them to the subprocess layer.
5. **Execution boundary** — `runtime/execution.py` constructs `stdin_data` and spawns the COBOL binary via `subprocess.run`.
6. **MCP server boundary** — `server/mcp_server.py` registers tools and routes calls; `server/config.py` is the trusted allowlist.
7. **Orchestrator boundary** — `agent/orchestrator.py` extracts numeric parameters from natural-language strings before invoking MCP tools.
8. **Output parsing boundary** — `runtime/output.py` extracts structured values from COBOL stdout using regex.

---

## Components and Interfaces

### Finding 1 — No path-confinement check on `executable_path`

**Location:** `runtime/execution.py` — `execute_cobol_program`

**Weakness:** The function resolves `executable_path` with `Path.resolve()` and checks `is_file()` and `os.access(X_OK)`, but does not verify that the resolved path lies inside `PROJECT_ROOT`. An operator error (or a future code change to `server/config.py`) that sets an absolute path like `/usr/bin/sh` or `/tmp/malicious` would be accepted without complaint. Additionally, the existing `is_file()` check returns `False` for a symlink target that is not a file, but it does not explicitly block symlinks whose target is a file — `is_file()` follows symlinks, so a symlink pointing to an executable outside the project root would pass today.

**Impact:** An attacker who can influence `PROGRAM_CONFIGS` (e.g., by modifying the JSON interface file or via a future misconfiguration) could cause the server to run any executable on the host, with the invoking process's privileges.

**Proposed fix:**

```python
# runtime/execution.py — inside execute_cobol_program, replacing the existing
# `executable = Path(executable_path).resolve()` line
PROJECT_ROOT = Path(__file__).resolve().parents[1]

unresolved = Path(executable_path)
if unresolved.is_symlink():
    raise CobolExecutionError(
        f"Symbolic links are not permitted as executables: {executable_path}"
    )

executable = unresolved.resolve()

try:
    executable.relative_to(PROJECT_ROOT)
except ValueError:
    raise CobolExecutionError(
        f"Executable is outside the project root: {executable}"
    )
```

**Regression tests (new file `tests/test_execution_security.py`):**

```python
def test_rejects_executable_outside_project_root(loan_specification, tmp_path):
    """An executable resolved outside PROJECT_ROOT must be refused."""
    external = tmp_path / "malicious"
    external.write_bytes(b"")
    external.chmod(0o755)
    with pytest.raises(CobolExecutionError, match="outside the project root"):
        execute_cobol_program(str(external), loan_specification, valid_inputs)

def test_rejects_symlinked_executable(loan_specification, tmp_path):
    """A symlink path must be refused before resolution."""
    real_exe = Path("examples/loan_system/loan_calculator").resolve()
    link = tmp_path / "link"
    link.symlink_to(real_exe)
    with pytest.raises(CobolExecutionError, match="Symbolic links"):
        execute_cobol_program(str(link), loan_specification, valid_inputs)
```

---

### Finding 2 — `stdin_data` ordering depends on caller-supplied dict iteration order

**Location:** `runtime/execution.py` — lines that build `stdin_data`

**Weakness:** The code is:

```python
input_values = [
    str(validated_inputs[name])
    for name in tool_specification["input_schema"]["properties"]
]
```

This already iterates over `properties` (the spec), not over `validated_inputs` (the caller's dict). In Python 3.7+ dicts preserve insertion order, so the current code is correct. However, the fix relies implicitly on the CPython dict ordering contract and there is no test that proves the order is spec-driven rather than caller-driven.

**Impact:** If a future refactor changes the comprehension to iterate `validated_inputs.items()`, or if the validated inputs are supplied as a `collections.OrderedDict` with a different order, the ACCEPT slots in the COBOL program would receive swapped values without any error being raised — causing silent wrong results (e.g., principal and months exchanged).

**Proposed fix:** The existing code is correct. Add a comment and a regression test to freeze the contract.

```python
 # The order MUST follow the spec's property order, which mirrors the
 # COBOL ACCEPT sequence. Never iterate validated_inputs here.
input_values = [
    str(validated_inputs[name])
    for name in tool_specification["input_schema"]["properties"]
]
```

**Regression test (add to `tests/test_execution.py`):**

```python
def test_input_order_follows_spec_not_caller_dict(loan_specification, monkeypatch):
    """stdin_data order is spec-driven regardless of caller dict key order."""
    captured = {}

    def fake_run(cmd, *, input, **kwargs):
        captured["stdin"] = input
        return subprocess.CompletedProcess(cmd, 0, stdout="MONTHLY PAYMENT:100.00\n", stderr="")

    monkeypatch.setattr(subprocess, "run", fake_run)

    # Supply inputs with keys in reverse order.
    execute_cobol_program(
        "examples/loan_system/loan_calculator",
        loan_specification,
        {"months": 12, "annual_rate": 5.0, "principal": 1000.0},
    )
    lines = captured["stdin"].splitlines()
    # Spec order: principal, annual_rate, months
    assert lines[0] == "1000.0"
    assert lines[1] == "5.0"
    assert lines[2] == "12"
```

---

### Finding 3 — Output regex accepts a bare sign character as a valid number

**Location:** `runtime/output.py` — the extraction regex

**Weakness:** The numeric capture group is `([-+]?\d+(?:\.\d+)?)`. When `re.search` finds the label followed by whitespace and then a bare `-` or `+` with no digits, `Decimal(match.group(1))` will raise `InvalidOperation` and become `OutputExtractionError`. That error path exists, but the regex itself does not enforce that at least one digit is present after the optional sign. Under the current regex, `MONTHLY PAYMENT: -` would still match the outer pattern because `[-+]?` is optional and `\d+` requires at least one digit — so actually the regex correctly rejects bare signs. The residual gap is that a crafted stdout with a spoofed label *before* the real label could substitute values if `re.search` picks up the first occurrence of the spoofed label. The existing code already finds the first match, but there is no test for this case.

**Impact:** A COBOL program whose output contains extra diagnostic text that happens to match a label pattern (or a deliberately crafted program, though those are not in scope for the trusted list) could return a different value than the intended one.

**Proposed fixes:**

1. Tighten the numeric group to require at least one digit: `([-+]?\d[\d]*(?:\.\d+)?)` — no semantic change since `\d+` already requires one digit, but a comment makes the intent explicit.
2. Add `re.MULTILINE` and anchor the label to the start of a line: change `pattern = re.compile(rf"^{re.escape(label)}\s*:\s*([-+]?\d+(?:\.\d+)?)", re.IGNORECASE | re.MULTILINE)` to prevent an embedded label mid-line from matching.

**Regression tests (add to `tests/test_output.py`):**

```python
def test_first_match_wins_when_spoofed_label_precedes_real_label(loan_specification):
    """An earlier spoofed label must not override the first real label match."""
    stdout = "EVIL HEADER: 0\nMONTHLY PAYMENT:659.95\n"
    result = extract_tool_outputs(loan_specification, stdout)
    assert result["monthly_payment"] == 659.95

def test_first_occurrence_returned_when_label_appears_twice(loan_specification):
    """When the same label appears twice, the first value is returned."""
    stdout = "MONTHLY PAYMENT:100.00\nMONTHLY PAYMENT:999.99\n"
    result = extract_tool_outputs(loan_specification, stdout)
    assert result["monthly_payment"] == 100.0

def test_bare_sign_with_no_digits_raises(loan_specification):
    """A label followed by a bare sign and no digits must raise OutputExtractionError."""
    stdout = "MONTHLY PAYMENT: -\n"
    with pytest.raises(OutputExtractionError):
        extract_tool_outputs(loan_specification, stdout)
```

---

### Finding 4 — Tool name validation has no parametrised regression tests

**Location:** `generator/specification.py` — `build_tool_specification`

**Weakness:** The `re.fullmatch(r"[a-z][a-z0-9_]*", tool_name)` guard is present and correct, but the existing test suite has only a single generic `test_rejects_invalid_tool_name` case using `"Calculate Loan Payment"`. Inputs like `"1abc"`, `"abc-def"`, `"ABC"`, and `""` are not covered. Additionally, the dashboard's `generate_uploaded_tool_specification` delegates validation entirely to `build_tool_specification` without a pre-check, meaning the same gap exists at the API layer.

**Impact:** Uncovered inputs leave the door open for a regression that weakens the regex without a failing test to catch it. No immediate exploit exists because the existing regex is correct.

**Proposed fix:** Add parametrised tests.

**Regression tests (add to `tests/test_specification.py` and `tests/test_generation_api.py`):**

```python
@pytest.mark.parametrize("bad_name", [
    "1abc",          # digit-first
    "abc-def",       # hyphen
    "ABC",           # uppercase
    "abc def",       # space
    "",              # empty
    "abc!",          # special character
    "_abc",          # leading underscore
])
def test_rejects_invalid_tool_names(loan_interface, bad_name):
    with pytest.raises(ToolSpecificationError):
        build_tool_specification(loan_interface, bad_name, "desc")

 # In test_generation_api.py:
@pytest.mark.parametrize("bad_name", ["1abc", "abc-def", "ABC", "abc def", ""])
def test_api_rejects_invalid_tool_names(upload_dir, uploaded_loan, bad_name):
    response = client.post(
        f"/api/generation/{uploaded_loan['upload_id']}",
        json={"tool_name": bad_name, "description": "desc"},
    )
    assert response.status_code == 400
```

---

### Finding 5 — Orchestrator `nan` check does not cover all extracted fields

**Location:** `agent/orchestrator.py` — `understand_request`

**Weakness:** The `math.isfinite` guard runs only on `principal` and `rate`:

```python
if not all(
    math.isfinite(value)
    for value in (principal, rate)
):
```

`months` is returned by `_extract_integer`, which uses `int(match.group(1))` and can never return `nan`. However, `months` can also be derived from `years` via `_extract_number`, which *can* return `nan` for a malformed input like `2.0.5 years`. When `years` is `nan`, `(nan * 12).is_integer()` is `False`, so the branch that converts years to months is skipped and `months` stays `None`. The `missing` check then catches this and returns "missing information", which is a weaker error message than the nan-specific "valid numeric values" message.

Additionally, `_extract_number` returns `nan` for a malformed thousands-separator in the principal. The `missing` list comprehension checks `value is None`, so `nan` passes the missing check and reaches the `math.isfinite` guard — that path is correct. But the same is not guaranteed for future fields.

**Impact:** A user submitting `"loan with principal 10,00,0 rate 5% 24 months"` gets "valid numeric values" (correct). A user submitting `"loan with principal 1000 rate 0.0.5% 24 months"` also gets "valid numeric values" (correct path exists). The residual gap is that the error messages differ between `nan` from principal vs. `nan` from rate, and there are no tests to freeze this behaviour.

**Proposed fix:**

```python
 # After extracting all fields, before the missing check:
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

This makes the nan check explicit, runs before the `missing` check, and covers any future numeric field.

**Regression tests (add to `tests/test_agent_orchestrator.py`):**

```python
def test_nan_rate_produces_valid_numeric_values_message():
    agent = AgentOrchestrator()
    result = agent.understand_request(
        "Calculate a loan with principal 10000, rate 0.0.5%, 24 months."
    )
    assert isinstance(result, AgentResponse)
    assert result.success is False
    assert "valid numeric values" in result.message

def test_nan_principal_produces_valid_numeric_values_message():
    agent = AgentOrchestrator()
    result = agent.understand_request(
        "Calculate a loan with principal 10,00,0, rate 5%, 24 months."
    )
    assert isinstance(result, AgentResponse)
    assert result.success is False
    assert "valid numeric values" in result.message
    # Must NOT say "missing"
    assert "missing" not in result.message.lower()
```

---

### Finding 6 — Upload ID path traversal not explicitly tested at the API layer

**Location:** `dashboard/app.py` — `POST /api/analysis/{upload_id}` and `POST /api/generation/{upload_id}`

**Weakness:** `analyze_uploaded_program` calls `str(UUID(upload_id))` early, which causes any non-UUID string (including `../../../etc/passwd`) to raise `AnalysisServiceError("Invalid upload ID.")`. The API converts that to HTTP 400. This path is correct. However, there is no test that verifies a path-traversal `upload_id` specifically — only `test_rejects_invalid_upload_id` covers `"not-a-uuid"`. On some frameworks, a path parameter with `/` in it may be routed differently or may never reach the handler if the router splits on `/`. This should be verified explicitly.

**Impact:** No known bypass; the UUID normalisation is a solid guard. But the absence of a targeted test means a future refactor (e.g., moving UUID validation to a separate helper) could weaken it without a red test.

**Proposed fix:** Add regression tests only (no code change needed).

**Regression tests (add to `tests/test_analysis_api.py` and `tests/test_generation_api.py`):**

```python
@pytest.mark.parametrize("bad_id", [
    "../../../etc/passwd",
    "..%2F..%2Fetc%2Fpasswd",
    "not-a-uuid",
    "",
])
def test_analysis_rejects_path_traversal_upload_id(bad_id):
    response = client.post(f"/api/analysis/{bad_id}")
    assert response.status_code in (400, 404, 422)

@pytest.mark.parametrize("bad_id", [
    "../../../etc/passwd",
    "..%2F..%2Fetc%2Fpasswd",
])
def test_generation_rejects_path_traversal_upload_id(bad_id):
    response = client.post(
        f"/api/generation/{bad_id}",
        json={"tool_name": "calculate_loan_payment", "description": "desc"},
    )
    assert response.status_code in (400, 404, 422)
```

---

### Finding 7 — Copybook path-traversal name matching is not explicitly tested

**Location:** `analyzer/pipeline.py` — `_resolve_copybook_source`

**Weakness:** The resolver uses `Path(supplied_name).name.casefold()` to compare keys, so a key registered as `"../../evil/LOAN-RECORD.cpy"` is matched by stripping to `"loan-record.cpy"`. This is the intended behaviour — the name component is all that matters. The gap is that there is no test that explicitly registers a path-traversal key and verifies the resolution still succeeds (and doesn't return the wrong file for a collision).

**Impact:** No bypass exists. The `Path.name` extraction is reliable. The gap is test coverage only, but the absence of an adversarial test means a refactor could break the name-only matching without detection.

**Proposed fix:** Add regression tests only.

**Regression tests (add to `tests/test_dependencies.py` or a new `tests/test_pipeline_security.py`):**

```python
def test_copybook_resolved_by_name_ignoring_traversal_prefix():
    source = "       01 WS-TEST PIC 9.\n"
    result = _resolve_copybook_source(
        "LOAN-RECORD.cpy",
        {"../../evil/LOAN-RECORD.cpy": source},
    )
    assert result == source

def test_ambiguous_copybook_collision_raises():
    source = "       01 WS-TEST PIC 9.\n"
    with pytest.raises(AnalysisPipelineError, match="Ambiguous"):
        _resolve_copybook_source(
            "FOO.cpy",
            {"a/FOO.cpy": source, "b/FOO.cpy": source},
        )
```

---

### Finding 8 — MCP server startup edge cases lack regression tests

**Location:** `server/mcp_server.py` — `create_mcp_server`

**Weakness:** The existing `test_mcp_server.py` has a single test: that `main()` passes `PROGRAM_CONFIGS` to `create_mcp_server`. The following guards exist in the code but are not independently tested:
- `FileNotFoundError` when `executable_path` is a directory rather than a file.
- `ValueError("Duplicate MCP tool name")` for duplicate `tool_name` values.
- `ValueError("At least one COBOL program must be configured.")` for empty configs.

**Impact:** These are startup-time safety guards. If they regress silently, the server either starts with broken tools or runs with duplicate-named tools that cause non-deterministic routing.

**Proposed fix:** Add regression tests only.

**Regression tests (add to `tests/test_mcp_server.py`):**

```python
def test_rejects_empty_program_configs():
    with pytest.raises(ValueError, match="At least one COBOL program"):
        create_mcp_server(program_configs=[])

def test_rejects_duplicate_tool_names(tmp_path):
    exe = tmp_path / "prog"
    exe.write_bytes(b""); exe.chmod(0o755)
    iface = tmp_path / "iface.json"
    iface.write_text('{"program":{"name":"P"},"symbols":[],"data_flow":[]}')
    cfg = {"interface_path": iface, "executable_path": exe,
           "tool_name": "my_tool", "description": "d"}
    with pytest.raises(ValueError, match="Duplicate MCP tool name"):
        create_mcp_server(program_configs=[cfg, cfg])

def test_rejects_executable_path_that_is_a_directory(tmp_path):
    iface = tmp_path / "iface.json"
    iface.write_text('{"program":{"name":"P"},"symbols":[],"data_flow":[]}')
    with pytest.raises(FileNotFoundError, match="COBOL executable not found"):
        create_mcp_server(program_configs=[{
            "interface_path": iface,
            "executable_path": tmp_path,  # directory, not file
            "tool_name": "my_tool",
            "description": "d",
        }])
```

---

## Data Models

No new data models are introduced. All fixes are guards added to existing functions; the tool specification schema, upload metadata schema, and MCP message format are unchanged.

---

## Error Handling

Each new guard raises the existing exception type for its layer:
- `CobolExecutionError` for path-confinement and symlink violations in `execution.py`.
- `OutputExtractionError` for the output parsing edge cases.
- `ToolSpecificationError` for invalid tool names (already raises; tests added).
- `AgentResponse(success=False)` for `nan` values in the orchestrator.
- HTTP 400 for invalid `upload_id` values (already returns 400; tests added).
- `AnalysisPipelineError` for ambiguous copybooks (already raises; tests added).
- `FileNotFoundError` / `ValueError` for MCP server startup guards (already raise; tests added).

---

## Security Considerations

- No uploaded source is compiled or executed in any proposed fix.
- The path-confinement fix in Finding 1 adds a hard boundary around `PROJECT_ROOT`. In production deployment, this root should be a read-only mount so that an operator error cannot add an arbitrary executable inside it.
- The symlink rejection in Finding 1 and in `upload_service.py` closes the TOCTOU window between `is_file()` and `open()`. The same pattern should be applied consistently wherever the codebase reads files by path.
- All proposed test stubs use `tmp_path` fixtures and do not write outside the test-scoped temporary directory.

## Testing Strategy

Each finding maps to one or more pytest regression tests. Tests are grouped by the module they target:

- `tests/test_execution_security.py` — new file for Findings 1 and 2 (path confinement, input ordering).
- `tests/test_output.py` — additions for Finding 3 (output regex edge cases).
- `tests/test_specification.py` — additions for Finding 4 (parametrised tool name validation).
- `tests/test_generation_api.py` — additions for Finding 4 (API layer tool name rejection).
- `tests/test_agent_orchestrator.py` — additions for Finding 5 (NaN handling).
- `tests/test_analysis_api.py` and `tests/test_generation_api.py` — additions for Finding 6 (upload ID path traversal).
- `tests/test_pipeline_security.py` — new file for Finding 7 (copybook name injection).
- `tests/test_mcp_server.py` — additions for Finding 8 (startup validation edge cases).

All tests are unit or integration level; none require a live MCP server or a compiled COBOL binary except those in `test_execution_security.py` that call `execute_cobol_program` against the real binary (which is already compiled in the examples directory).

## Correctness Properties

### Property 1: Path confinement

**Validates: Requirements 1.1, 1.2**

For every `executable_path` value `p`, `execute_cobol_program` accepts `p` if and only if `Path(p).resolve()` is a non-symlink regular file and is a descendant of `PROJECT_ROOT`.

### Property 2: Input ordering

**Validates: Requirements 2.1, 2.2**

For any permutation of the validated inputs dict, `stdin_data` is identical to the `stdin_data` produced when dict keys are in spec-property order.

### Property 3: Output first-match

**Validates: Requirements 3.1, 3.2, 3.3**

`extract_tool_outputs` returns the value from the first regex match for each output field, regardless of how many times the label appears in stdout.

### Property 4: Tool name strictness

**Validates: Requirements 4.1, 4.2, 4.3**

`build_tool_specification` accepts a `tool_name` if and only if `re.fullmatch(r"[a-z][a-z0-9_]*", tool_name)` is truthy.

### Property 5: NaN rejection

**Validates: Requirements 5.1, 5.3, 5.4**

`understand_request` returns `AgentResponse(success=False)` for any input string that causes any extracted numeric field to evaluate to `math.nan`.

### Property 6: UUID normalisation

**Validates: Requirements 6.1, 6.2, 6.3**

Any `upload_id` string that is not a valid UUID (including strings with path separators) causes `AnalysisServiceError` or HTTP 400 before any filesystem path is constructed.
