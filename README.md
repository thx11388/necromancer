# Necromancer

**A safe COBOL-to-MCP bridge for legacy business systems.**

Necromancer analyzes legacy COBOL programs, extracts their business
logic interfaces, and exposes configured operations as tools through
the Model Context Protocol (MCP).

The objective is to make existing COBOL business logic accessible to
AI agents without requiring the underlying legacy programs to be
rewritten.

## Project objectives

- Parse supported COBOL source files and copybooks.
- Analyze program structure, symbols, dependencies, and data flow.
- Generate structured tool interface specifications.
- Execute configured COBOL programs through a controlled runtime.
- Expose business operations as MCP tools.
- Keep generated operations isolated from real business data files.

## Architecture

The project is organized into the following components:

- `parser/` — COBOL lexer, program parser, and copybook parser.
- `analyzer/` — Symbol tables, semantic analysis, control flow,
  data flow, dependencies, and serialization.
- `generator/` — MCP tool specification generation.
- `runtime/` — Input validation, execution, invocation, and output
  extraction.
- `server/` — MCP server configuration and tool registration.
- `examples/` — Demonstration COBOL programs and copybooks.
- `build/` — Generated interface specifications.
- `tests/` — Automated test suite.

## Demonstration programs

### Loan calculator

Source: `examples/loan_system/loan_calculator.cbl`

Copybook: `examples/loan_system/copybooks/LOAN-RECORD.cpy`

Exposed MCP tool: `calculate_loan_payment`

Inputs:
- `principal`
- `annual_rate`
- `months`

Output:
- `monthly_payment`

### Simple interest calculator

Source: `examples/interest_system/simple_interest.cbl`

Exposed MCP tool: `calculate_simple_interest`

Inputs:
- `principal`
- `annual_rate`
- `years`

Outputs:
- `interest`
- `total_amount`

## Requirements

- Python 3.12 or later
- GnuCOBOL
- pip
- Linux or WSL environment recommended

## Installation

Clone the repository and enter its directory:

```bash
git clone https://github.com/thx11388/necromancer.git
cd necromancer
```

Create and activate a virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install the project and development dependencies:

```bash
pip install -e ".[dev]"
```

## Compile the COBOL examples

Compile the loan calculator:

```bash
cobc -x \
    -I examples/loan_system/copybooks \
    -o examples/loan_system/loan_calculator \
    examples/loan_system/loan_calculator.cbl
```

Compile the simple interest calculator:

```bash
cobc -x \
    -o examples/interest_system/simple_interest \
    examples/interest_system/simple_interest.cbl
```

## Run the dashboard

Start the development server:

```bash
uvicorn dashboard.app:app --reload --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000/` in your browser.

The dashboard supports source uploads, static analysis, tool specification generation, and natural-language requests through the trusted MCP tools. Uploaded source files are never compiled or executed automatically.

## Run the MCP server

Start the server with:

```bash
python -m server.mcp_server
```

The server uses the MCP standard input/output transport.
It normally remains running while waiting for an MCP client.
Connect to it through an MCP-compatible client to discover and
invoke the registered tools.

Press Ctrl+C to stop the server when running it interactively.

## Run the tests

Run the complete test suite:

```bash
pytest -q
```

The current development baseline is **195 passing tests**.

## Current implementation scope

Necromancer currently supports a defined subset of COBOL constructs.
It is not intended to be a complete COBOL compiler or parser.

The dashboard supports source upload, static analysis, and MCP tool
specification generation. These stages are separate:

- Analysis: uploaded COBOL source and copybooks are inspected statically.
  Uploaded programs are not compiled or executed.
- Generation: the generator produces inspectable MCP tool specifications.
  They are not automatically registered or executed.
- Runtime: the MCP server exposes only trusted, preconfigured COBOL
  executables. When a configured tool is invoked, the runtime validates
  its inputs, calls the existing executable, and parses its output into
  structured results.

The dashboard agent uses deterministic intent extraction to select and
invoke these configured MCP tools; it does not use an autonomous
LLM-based reasoning loop.

## Security considerations

Security is a core design objective.

Uploaded COBOL source files are statically analyzed and are never
compiled or executed automatically. Generated specifications are not
registered automatically. Runtime inputs are validated against the
generated schemas and COBOL numeric constraints. Upload handling includes
file validation and symlink checks. Only trusted, preconfigured
executables are exposed through the MCP server.

This remains a research and demonstration prototype. Production use
requires additional controls, including authentication, authorization,
resource limits, and deployment-level process isolation.


## Development status

- Week 0 — Environment and tooling setup: completed.
- Week 1 — Scope, specification, and COBOL examples: completed.
- Week 2 — Parsing and analysis engine: completed.
- Week 3 — MCP generation and runtime integration: core functionality
  implemented and validated.
- Week 4 — Dashboard and AI-agent integration: completed.
- Week 5 — Security hardening and regression testing: completed; submission preparation: in progress.

## Golden-value regression tests

Run the dedicated tests:

```bash
pytest -v tests/test_equivalence.py
```

The six cases invoke the trusted COBOL example executables through the runtime and compare structured outputs against independently calculated expected values.

Coverage:
- Loan calculator: standard repayment, zero interest, and short-term loan.
- Simple interest: standard rate, zero rate, and fractional rate.

Latest verified results:
- Golden-value tests: **6 passed**.
- Complete test suite: **195 passed**.

These tests validate the listed scenarios; they are not a formal equivalence proof for arbitrary COBOL programs.
