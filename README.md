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
git clone <repository-url>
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

The current development baseline is **82 passing tests**.

## Current implementation scope

Necromancer currently supports a defined subset of COBOL constructs.
It is not intended to be a complete COBOL compiler or parser.

The MCP server currently loads generated interface JSON files and
configured COBOL executables. The complete automated workflow from
arbitrary COBOL source to deployed MCP tools remains under development.

## Security considerations

Security is a core design objective.

Generated tools must not write to real business data files.
Execution, input validation, output handling, and process isolation
require further security hardening before production use.

The current implementation is a research and demonstration prototype.
Do not connect it to production systems or sensitive business data.

## Development status

- Week 0 — Environment and tooling setup: completed.
- Week 1 — Scope, specification, and COBOL examples: completed.
- Week 2 — Parsing and analysis engine: completed.
- Week 3 — MCP generation and runtime integration: core functionality
  implemented and validated.
- Week 4 — Dashboard and AI-agent demonstration: planned.
- Week 5 — Security hardening, regression testing, and submission: planned.
