"""Count the checks made each day, so visitors can't use up the Groq limit."""

import os

from psycopg_pool import ConnectionPool

EVERYONE = "everyone"

CREATE_TABLE = """
CREATE TABLE IF NOT EXISTS check_usage (
    day date NOT NULL,
    who text NOT NULL,
    checks integer NOT NULL,
    PRIMARY KEY (day, who)
)
"""

# Postgres reads and adds to the count in one step. This means two clicks at the
# same moment can't both take the last check. No row comes back at the limit.
ADD_ONE = """
INSERT INTO check_usage (day, who, checks)
SELECT (now() AT TIME ZONE 'UTC')::date, %(who)s, 1
WHERE %(limit)s > 0
ON CONFLICT (day, who) DO UPDATE
SET checks = check_usage.checks + 1
WHERE check_usage.checks < %(limit)s
RETURNING checks
"""


class LimitReached(Exception):
    """There are no checks left today."""


def create_usage_table(pool: ConnectionPool) -> None:
    with pool.connection() as connection:
        connection.execute(CREATE_TABLE)


def take_check(pool: ConnectionPool, visitor_id: str) -> None:
    """Use one of today's checks, or raise LimitReached if none are left."""
    limits = {
        visitor_id: int(os.getenv("TALLY_VISITOR_DAILY_LIMIT", "10")),
        EVERYONE: int(os.getenv("TALLY_TOTAL_DAILY_LIMIT", "30")),
    }
    # In a transaction, an error undoes everything. So if the shared limit is
    # reached, the visitor does not lose one of their own checks.
    with pool.connection() as connection, connection.transaction():
        for who, limit in limits.items():
            row = connection.execute(ADD_ONE, {"who": who, "limit": limit}).fetchone()
            if row is None:
                raise LimitReached
