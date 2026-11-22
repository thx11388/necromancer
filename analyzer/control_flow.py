"""Structured control-flow analysis for the supported COBOL subset."""

from dataclasses import dataclass

from parser.models import ProgramDefinition, Statement


@dataclass(frozen=True)
class ControlFlowNode:
    """A node representing a COBOL statement and its possible branches."""

    kind: str
    line: int
    operands: tuple[str, ...]
    then_branch: tuple["ControlFlowNode", ...] = ()
    else_branch: tuple["ControlFlowNode", ...] = ()


def _build_nodes(statements: list[Statement]) -> tuple[ControlFlowNode, ...]:
    """Recursively convert parsed statements into control-flow nodes."""

    nodes = []

    for statement in statements:
        if statement.kind == "IF":
            node = ControlFlowNode(
                kind="IF",
                line=statement.line,
                operands=tuple(statement.operands),
                then_branch=_build_nodes(statement.body or []),
                else_branch=_build_nodes(statement.else_body or []),
            )
        else:
            node = ControlFlowNode(
                kind=statement.kind,
                line=statement.line,
                operands=tuple(statement.operands),
            )

        nodes.append(node)

    return tuple(nodes)


def build_control_flow(program: ProgramDefinition) -> tuple[ControlFlowNode, ...]:
    """Build a structured control-flow representation of a COBOL program."""

    return _build_nodes(program.statements)
