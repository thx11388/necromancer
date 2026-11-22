"""Dependency graph construction from COBOL data-flow results."""

from dataclasses import dataclass

from analyzer.data_flow import StatementFlow


@dataclass(frozen=True)
class Dependency:
    """A relationship between a source and calculated variable."""

    source: str
    target: str
    line: int


def build_dependency_graph(
    flows: list[StatementFlow],
) -> list[Dependency]:
    """Build variable dependencies from COMPUTE statements."""

    dependencies = []

    for flow in flows:
        if flow.kind != "COMPUTE":
            continue

        for target in flow.writes:
            for source in flow.reads:
                dependencies.append(
                    Dependency(
                        source=source,
                        target=target,
                        line=flow.line,
                    )
                )

    return dependencies
