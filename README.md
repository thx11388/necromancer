# Necromancer

**A safe COBOL-to-MCP bridge for legacy business systems.**

Necromancer makes existing COBOL business logic accessible to modern AI applications through the **Model Context Protocol (MCP)**, without requiring organizations to rewrite their legacy programs.

It analyzes supported COBOL source code, extracts business interfaces, generates MCP tool specifications, and exposes trusted, preconfigured COBOL executables through a controlled MCP server.

## The Problem

Many banks, insurance companies, and other organizations still depend on decades-old COBOL applications to run critical business operations.

These systems contain valuable business logic, but integrating them with modern AI applications and agent-based workflows can be difficult.

Rewriting these systems is expensive, risky, and often unnecessary.

**Necromancer explores another approach: make existing business logic accessible through standardized MCP tools.**

## The Solution

Necromancer provides a pipeline that connects legacy COBOL programs to modern AI applications:

1. **Analyze** COBOL source files and copybooks to extract program structure, symbols, dependencies, control flow, and data flow.
2. **Generate** structured MCP tool specifications from the analyzed business interfaces.
3. **Expose** trusted, preconfigured COBOL executables through an MCP server.
4. **Invoke** supported business operations through a deterministic natural-language agent integrated into the dashboard.

The goal is to bridge legacy business logic and modern AI tooling while maintaining explicit execution boundaries.

## Key Features

- **COBOL parsing:** Lexer and parsers for supported COBOL constructs and copybooks.
- **Static analysis:** Symbol extraction, semantic analysis, control-flow representation, data-flow analysis, and dependency tracking.
- **MCP tool generation:** Generate structured tool specifications from analyzed program interfaces.
- **Controlled runtime:** Validate inputs, invoke configured executables, and extract structured outputs.
- **MCP server:** Expose trusted business operations through the Model Context Protocol.
- **Dashboard:** Upload COBOL source files, inspect analysis results, generate tool specifications, and interact with supported operations.
- **Natural-language interface:** A deterministic agent that identifies supported requests and invokes the corresponding MCP tools.
- **Security boundaries:** Separate static analysis, specification generation, and execution.

## Architecture

The project is organized into the following components:

| Component | Responsibility |
|---|---|
| `parser/` | COBOL lexer, program parser, and copybook parser |
| `analyzer/` | Symbol tables, semantic analysis, control flow, data flow, dependencies, and serialization |
| `generator/` | MCP tool specification generation |
| `runtime/` | Input validation, execution, invocation, and output extraction |
| `server/` | MCP server configuration and tool registration |
| `agent/` | Deterministic intent extraction and MCP tool orchestration |
| `dashboard/` | FastAPI application, HTML templates, CSS, and JavaScript |
| `examples/` | Demonstration COBOL programs and copybooks |
| `build/` | Generated interface specifications |
| `tests/` | Automated unit, integration, security, and regression tests |

### Processing Workflow

```text
        COBOL Source + Copybooks
                  |
                  v
          Static Analysis
                  |
                  v
       Extracted Business Interface
                  |
                  v
        MCP Tool Specification
                  |
                  v
       Trusted Runtime Configuration
                  |
                  v
             MCP Server
                  |
                  v
          Deterministic Agent
                  |
                  v
       Structured Business Results
```

## Demonstration Programs

Necromancer includes two COBOL examples demonstrating how existing business logic can be exposed through MCP.

### 1. Loan Calculator

- Source: `examples/loan_system/loan_calculator.cbl`
- Copybook: `examples/loan_system/copybooks/LOAN-RECORD.cpy`
- MCP tool: `calculate_loan_payment`

Inputs:
- `principal`
- `annual_rate`
- `months`

Output:
- `monthly_payment`

**Example:** A loan of 10,000 at an annual interest rate of 5% over 24 months produces a monthly payment of **438.71**.

### 2. Simple Interest Calculator

- Source: `examples/interest_system/simple_interest.cbl`
- MCP tool: `calculate_simple_interest`

Inputs:
- `principal`
- `annual_rate`
- `years`

Outputs:
- `interest`
- `total_amount`

**Example:** A principal of 10,000 at 5% annual interest over 2 years produces:
- Interest: **1,000.00**
- Total amount: **11,000.00**

## Dashboard

The web dashboard provides a visual interface for the complete workflow:

- Upload COBOL source files and copybooks.
- Inspect static analysis results.
- Generate and inspect MCP tool specifications.
- Submit supported natural-language requests to the integrated agent.
- View structured results returned by configured MCP tools.

Uploaded source files are analyzed statically and are not automatically compiled or executed.

## Security Design

Security is a core design objective.

Necromancer separates source analysis, tool specification generation, and runtime execution.

Key safeguards include:

- Uploaded COBOL files are statically analyzed and are never automatically compiled or executed.
- Generated MCP specifications are inspectable artifacts and are not automatically registered or executed.
- Only trusted, preconfigured executables are exposed through the MCP server.
- Runtime inputs are validated against generated schemas and COBOL numeric constraints.
- Upload handling includes file validation, size restrictions, path checks, and symlink protections.
- Executable paths are constrained to the project boundary.
- Regression tests cover important security boundaries and invalid inputs.

**Security scope:** Necromancer is a research and demonstration prototype, not a production-ready legacy integration platform. Production deployments would require additional authentication, authorization, resource limits, monitoring, and deployment-level process isolation.

## Requirements

- Python 3.12 or later
- GnuCOBOL
- pip
- Linux or WSL environment recommended

## Installation

Clone the repository:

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

Make sure GnuCOBOL is installed and available through the `cobc` command.

## Compile the COBOL Examples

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

These commands compile the trusted demonstration programs. They are separate from the dashboard upload and static analysis workflow.

## Run the Dashboard

Start the development server:

```bash
uvicorn dashboard.app:app --reload --host 127.0.0.1 --port 8000
```

Open:

```text
http://127.0.0.1:8000/
```

## Run the MCP Server

Start the MCP server:

```bash
python -m server.mcp_server
```

The server uses the MCP standard input/output transport and exposes the configured tools to compatible MCP clients.

The server relies on trusted executable paths defined in the project configuration.

## Run the Tests

Run the complete test suite:

```bash
pytest -q
```

Latest verified result:

**230 tests passed.**

Run the dedicated golden-value regression tests:

```bash
pytest -v tests/test_equivalence.py
```

Latest verified result:

**6 golden-value tests passed.**

### Golden-Value Regression Coverage

The six scenarios invoke the trusted COBOL demonstration executables through the runtime and compare their structured outputs against independently calculated expected values.

Coverage includes:

- Loan calculator: standard repayment, zero interest, and short-term loan.
- Simple interest: standard rate, zero rate, and fractional rate.

These tests validate the listed scenarios. They are not a formal equivalence proof for arbitrary COBOL programs.

## Current Implementation Scope

Necromancer supports a defined subset of COBOL constructs. It is not intended to be a complete COBOL compiler or a universal parser for every legacy COBOL application.

The workflow has three distinct stages:

**1. Static Analysis**

Uploaded COBOL source files and copybooks are inspected to extract supported program structures and business interfaces. Uploaded programs are not compiled or executed.

**2. Tool Specification Generation**

The generator produces structured MCP tool specifications for inspection. Generated specifications are not automatically registered or executed.

**3. Controlled Runtime Execution**

The MCP server exposes only trusted, preconfigured COBOL executables. When an available tool is invoked, the runtime validates its inputs, calls the existing executable, and parses its output into structured results.

The integrated dashboard agent uses deterministic intent extraction to select and invoke supported MCP tools. It does not currently implement an autonomous LLM-based reasoning loop.

## Project Status

The core prototype is implemented, integrated, and validated through automated tests.

Current capabilities include:
- COBOL parsing and static analysis.
- MCP tool specification generation.
- Controlled execution of trusted COBOL examples.
- MCP server integration.
- Dashboard and deterministic agent integration.
- Security hardening and regression testing.

Further work is needed before production deployment, particularly around broader COBOL language coverage, deployment isolation, and enterprise access controls.

## Built With

- Python
- GnuCOBOL
- FastAPI
- Model Context Protocol (MCP)
- HTML, CSS, and JavaScript
- Pytest

## Acknowledgments

Developed during the **Kiroween Hackathon**, using **Amazon Kiro** as a development environment to support specification, architecture, implementation, testing, and security-focused development.

---

**Necromancer — Bringing legacy business logic into the MCP ecosystem.**