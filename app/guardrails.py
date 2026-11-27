import sqlglot
from sqlglot import exp
from sqlglot.expressions import table_name

BLOCKED_TABLES = {"api_keys"}

class SecurityViolation(Exception):
    pass

def validate_sql(query: str) -> str:
    try:
        statements = sqlglot.parse(query, read="sqlite")
    except sqlglot.errors.ParseError as e:
        raise SecurityViolation(f"Invalid SQL statement: {e}")

    if len(statements) != 1 or statements[0] is None:
        raise SecurityViolation("Exactly one SQL statement is allowed")

    stmt = statements[0]

    if not isinstance(stmt, exp.Select):
        raise SecurityViolation(f"Blocked non-SELECT operation: {stmt.key.upper()}")

    for table in stmt.find_all(exp.Table):
        if table.name.lower() in BLOCKED_TABLES:
            raise SecurityViolation(f"Access denied to restricted table: {table.name}")

    return stmt.sql(dialect="sqlite")