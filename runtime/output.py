"""Extract structured outputs from COBOL program output."""

import re
from decimal import Decimal, InvalidOperation
from typing import Any


class OutputExtractionError(ValueError):
    """Raised when COBOL output cannot be extracted reliably."""


def extract_tool_outputs(
    tool_specification: dict[str, Any],
    stdout: str,
) -> dict[str, Any]:
    """Extract declared output fields from COBOL standard output."""

    if not isinstance(stdout, str):
        raise OutputExtractionError("COBOL output must be text")

    outputs = tool_specification["outputs"]

    if not outputs:
        raise OutputExtractionError("Tool specification declares no outputs")

    result = {}

    for output in outputs:
        field_name = output["cobol_field"]
        output_name = output["name"]

        # Try the explicit COBOL display label first.
        labels = []

        display_label = output.get("display_label")
        if display_label:
            labels.append(display_label)

        labels.append(output_name.replace("_", " "))

        field_label = (
            field_name.replace("WS-", "").replace("-", " ")
        )
        labels.append(field_label)

        match = None

        for label in labels:
            pattern = re.compile(
                rf"^{re.escape(label)}\s*:\s*"
                rf"([-+]?\d+(?:\.\d+)?)",
                re.IGNORECASE | re.MULTILINE,
            )

            match = pattern.search(stdout)

            if match:
                break




        if not match:
            raise OutputExtractionError(
                f"Output field not found in COBOL output: {field_name}"
            )

        try:
            value = Decimal(match.group(1))
        except InvalidOperation as exc:
            raise OutputExtractionError(
                f"Invalid numeric output for {field_name}"
            ) from exc

        schema_type = output["schema"]["type"]

        if schema_type == "integer":
            if value != value.to_integral_value():
                raise OutputExtractionError(
                    f"Expected integer output for {field_name}"
                )
            result[output_name] = int(value)

        elif schema_type == "number":
            result[output_name] = float(value)

        else:
            raise OutputExtractionError(
                f"Unsupported output type for {field_name}: {schema_type}"
            )

    return result
