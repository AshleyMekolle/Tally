from tally.models import Invoice, ExpectedException


def find_differences(expected: Invoice, actual: Invoice) -> list[str]:
    """Return the names of the fields that do not match."""
    expected_data = expected.model_dump()
    actual_data = actual.model_dump()

    differences = []
    for field in expected_data:
        if expected_data[field] != actual_data[field]:
            differences.append(field)

    return differences

def same_problems(
    found: list[ExpectedException], expected: list[ExpectedException]
) -> bool:
    """Return True if the problem types and amounts match, in any order."""
    return sorted(found, key=lambda p: p.type) == sorted(expected, key=lambda p: p.type)
