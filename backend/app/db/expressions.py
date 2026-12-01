from sqlalchemy import String
from sqlalchemy.ext.compiler import compiles
from sqlalchemy.sql.functions import GenericFunction


class trim_text(GenericFunction[str]):
    """Portable trim with PostgreSQL's canonical expression for index reflection."""

    type = String()
    inherit_cache = True
    name = "trim"


@compiles(trim_text, "postgresql")
def compile_postgresql_trim(element, compiler, **kw):  # type: ignore[no-untyped-def]
    return f"btrim({compiler.process(element.clauses, **kw)})"
