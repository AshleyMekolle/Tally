from tally.models import Invoice


def find_differences(expected: Invoice, actual: Invoice) -> list[str]:
    """Return the names of the fields that do not match."""
    expected_data = expected.model_dump()
    actual_data = actual.model_dump()

    differences = []
    for field in expected_data:
        if expected_data[field] != actual_data[field]:
            differences.append(field)

    return differences
