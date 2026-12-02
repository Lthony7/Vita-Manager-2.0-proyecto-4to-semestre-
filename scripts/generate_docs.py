#!/usr/bin/env python3
"""Generate repository documentation from manifests, source code, and executed checks."""

from __future__ import annotations

import argparse
import ast
import json
import os
import re
import subprocess
import sys
import tomllib
from datetime import datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
START = "<!-- BEGIN GENERATED CONTENT -->"
END = "<!-- END GENERATED CONTENT -->"
RESULTS = ROOT / "docs" / "_generated" / "verification.json"


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def run(command: list[str], cwd: Path, timeout: int = 300) -> dict[str, Any]:
    def scrub(value: str) -> str:
        return value.replace(str(ROOT), ".").replace(str(Path.home()), "~")

    try:
        result = subprocess.run(
            command,
            cwd=cwd,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            timeout=timeout,
            check=False,
        )
        return {
            "command": scrub(" ".join(command)),
            "exit_code": result.returncode,
            "output": scrub(result.stdout[-12000:]),
        }
    except (OSError, subprocess.TimeoutExpired) as exc:
        output = getattr(exc, "stdout", "") or ""
        if isinstance(output, bytes):
            output = output.decode(errors="replace")
        return {
            "command": scrub(" ".join(command)),
            "exit_code": None,
            "output": scrub(f"{output}\n{exc}"),
        }


def run_checks() -> dict[str, Any]:
    candidates = [
        ROOT / "backend" / ".venv" / "Scripts" / "python.exe",
        ROOT / "backend" / ".venv" / "bin" / "python",
    ]
    backend_python = next(
        (candidate for candidate in candidates if candidate.exists()),
        Path(sys.executable),
    )
    python = str(backend_python)
    results = {
        "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "python_runtime": sys.version.split()[0],
        "checks": {},
    }
    npm_prefix = ["cmd.exe", "/c"] if os.name == "nt" else []
    backend = ROOT / "backend"
    checks: dict[str, tuple[list[str], Path, int]] = {
        "backend_pytest_coverage": (
            [python, "-m", "pytest", "-q", "--cov=app", "--cov-report=term-missing"],
            backend,
            600,
        ),
        "ruff": ([python, "-m", "ruff", "check", "."], backend, 180),
        "ruff_format": ([python, "-m", "ruff", "format", "--check", "."], backend, 180),
        "mypy": ([python, "-m", "mypy", "app"], backend, 180),
        "frontend_build": (
            npm_prefix + ["npm", "run", "build"],
            ROOT / "frontend",
            300,
        ),
        "frontend_format": (
            npm_prefix + ["npm", "run", "format:check"],
            ROOT / "frontend",
            180,
        ),
    }
    for name, (command, cwd, timeout) in checks.items():
        results["checks"][name] = run(command, cwd, timeout)
    RESULTS.parent.mkdir(parents=True, exist_ok=True)
    RESULTS.write_text(
        json.dumps(results, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    return results


def discovered_routes() -> list[dict[str, str]]:
    routes: list[dict[str, str]] = []
    root_router = ROOT / "backend" / "app" / "api" / "router.py"
    api_prefix = ""
    if root_router.exists():
        router_tree = ast.parse(root_router.read_text(encoding="utf-8"))
        for item in ast.walk(router_tree):
            if (
                isinstance(item, ast.Call)
                and ast.unparse(item.func).split(".")[-1] == "APIRouter"
            ):
                api_prefix = next(
                    (
                        kw.value.value
                        for kw in item.keywords
                        if kw.arg == "prefix" and isinstance(kw.value, ast.Constant)
                    ),
                    "",
                )
                break
    for path in sorted((ROOT / "backend" / "app").rglob("*.py")):
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"))
        except (OSError, SyntaxError):
            continue
        prefixes: dict[str, str] = {}
        for node in ast.walk(tree):
            if not isinstance(node, (ast.Assign, ast.AnnAssign)):
                continue
            value = node.value
            if (
                not isinstance(value, ast.Call)
                or ast.unparse(value.func).split(".")[-1] != "APIRouter"
            ):
                continue
            prefix = next(
                (
                    kw.value.value
                    for kw in value.keywords
                    if kw.arg == "prefix" and isinstance(kw.value, ast.Constant)
                ),
                "",
            )
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            for target in targets:
                if isinstance(target, ast.Name):
                    prefixes[target.id] = str(prefix)
        for node in ast.walk(tree):
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            for decorator in node.decorator_list:
                if not isinstance(decorator, ast.Call) or not isinstance(
                    decorator.func, ast.Attribute
                ):
                    continue
                if decorator.func.attr.lower() not in {
                    "get",
                    "post",
                    "put",
                    "patch",
                    "delete",
                    "options",
                    "head",
                }:
                    continue
                base = decorator.func.value
                prefix = prefixes.get(base.id, "") if isinstance(base, ast.Name) else ""
                route_path = (
                    decorator.args[0].value
                    if decorator.args and isinstance(decorator.args[0], ast.Constant)
                    else ""
                )
                if path.name == "main.py":
                    prefix = ""
                full_path = f"{prefix.rstrip('/')}/{str(route_path).lstrip('/')}"
                if (
                    full_path != "/"
                    and api_prefix
                    and not full_path.startswith(api_prefix + "/")
                ):
                    full_path = f"{api_prefix.rstrip('/')}/{full_path.lstrip('/')}"
                tags = next(
                    (kw.value for kw in decorator.keywords if kw.arg == "tags"), None
                )
                tag = (
                    tags.elts[0].value
                    if isinstance(tags, ast.List)
                    and tags.elts
                    and isinstance(tags.elts[0], ast.Constant)
                    else path.parent.name
                )
                routes.append(
                    {
                        "method": decorator.func.attr.upper(),
                        "path": full_path,
                        "handler": node.name,
                        "tag": str(tag),
                    }
                )
    return sorted(routes, key=lambda item: (item["path"], item["method"]))


def discovered_models() -> list[dict[str, Any]]:
    models: list[dict[str, Any]] = []
    folder = ROOT / "backend" / "app" / "db" / "models"
    for path in sorted(folder.glob("*.py")):
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"))
        except (OSError, SyntaxError):
            continue
        for node in tree.body:
            if not isinstance(node, ast.ClassDef):
                continue
            table = next(
                (
                    stmt.value.value
                    for stmt in node.body
                    if isinstance(stmt, ast.Assign)
                    and any(
                        isinstance(t, ast.Name) and t.id == "__tablename__"
                        for t in stmt.targets
                    )
                    and isinstance(stmt.value, ast.Constant)
                ),
                None,
            )
            if not table:
                continue
            relations: list[dict[str, str]] = []
            columns: list[dict[str, Any]] = []
            for stmt in node.body:
                if not isinstance(stmt, (ast.Assign, ast.AnnAssign)):
                    continue
                if not isinstance(stmt.value, ast.Call):
                    continue
                func_name = ast.unparse(stmt.value.func).split(".")[-1]
                annotation = (
                    ast.unparse(stmt.annotation)
                    if isinstance(stmt, ast.AnnAssign)
                    else ""
                )
                field = (
                    stmt.target.id
                    if isinstance(stmt, ast.AnnAssign)
                    and isinstance(stmt.target, ast.Name)
                    else "field"
                )
                if func_name == "relationship":
                    target = stmt.value.args[0] if stmt.value.args else None
                    target_class = (
                        target.value
                        if isinstance(target, ast.Constant)
                        and isinstance(target.value, str)
                        else None
                    )
                    if target_class is None:
                        match = re.search(r"['\"]([A-Z][A-Za-z0-9_]*)['\"]", annotation)
                        target_class = match.group(1) if match else None
                    if target_class:
                        relations.append(
                            {
                                "field": field,
                                "target": target_class,
                                "collection": "list[" in annotation,
                            }
                        )
                elif func_name == "mapped_column":
                    names = {
                        child.func.id
                        for child in ast.walk(stmt.value)
                        if isinstance(child, ast.Call)
                        and isinstance(child.func, ast.Name)
                    }
                    primary = any(
                        kw.arg == "primary_key"
                        and isinstance(kw.value, ast.Constant)
                        and kw.value.value is True
                        for kw in stmt.value.keywords
                    )
                    foreign = "ForeignKey" in names or "ForeignKeyConstraint" in names
                    simple_type = re.search(
                        r"Mapped\[(?:list\[)?(?:['\"])?([A-Za-z]+)", annotation
                    )
                    data_type = simple_type.group(1).lower() if simple_type else "value"
                    data_type = {
                        "uuid": "uuid",
                        "str": "string",
                        "int": "int",
                        "bool": "boolean",
                        "datetime": "datetime",
                        "decimal": "decimal",
                    }.get(data_type, data_type)
                    columns.append(
                        {
                            "name": field,
                            "type": data_type,
                            "primary": primary,
                            "foreign": foreign,
                        }
                    )
            models.append(
                {
                    "class": node.name,
                    "table": table,
                    "relations": sorted(
                        relations, key=lambda r: (r["field"], r["target"])
                    ),
                    "columns": columns,
                    "source": path.relative_to(ROOT).as_posix(),
                }
            )
    return models


def project_tree() -> list[str]:
    lines: list[str] = []
    excluded = {
        ".git",
        ".idea",
        ".venv",
        "venv",
        "node_modules",
        "dist",
        "__pycache__",
        ".pytest_cache",
        ".ruff_cache",
        ".mypy_cache",
    }
    tracked = subprocess.run(
        ["git", "ls-files", "--cached", "-z"],
        cwd=ROOT,
        check=True,
        stdout=subprocess.PIPE,
        text=True,
    ).stdout
    for name in tracked.split("\0"):
        if not name:
            continue
        path = Path(name)
        if any(part in excluded or part.endswith(".egg-info") for part in path.parts):
            continue
        if path.name in {".coverage", "coverage.xml"} or path.name.endswith(".egg-info"):
            continue
        lines.append(path.as_posix())
    return lines


def technology_inventory() -> list[tuple[str, str, str]]:
    entries: list[tuple[str, str, str]] = []
    pyproject = tomllib.loads(
        (ROOT / "backend" / "pyproject.toml").read_text(encoding="utf-8")
    )
    project = pyproject.get("project", {})
    entries.append(
        (
            "Python",
            project.get("requires-python", "No declarado"),
            "backend/pyproject.toml",
        )
    )
    entries.append(
        (
            "TraceFlow API",
            str(project.get("version", "No declarada")),
            "backend/pyproject.toml",
        )
    )
    requirements = project.get("dependencies", []) + project.get(
        "optional-dependencies", {}
    ).get("dev", [])
    for requirement in requirements:
        match = re.match(
            r"^([A-Za-z0-9_.-]+(?:\[[A-Za-z0-9_,.-]+\])?)(.*)$", requirement
        )
        name, version = (match.group(1), match.group(2)) if match else (requirement, "")
        entries.append(
            (name, version or "sin versión fijada", "backend/pyproject.toml")
        )
    legacy_requirements = ROOT / "requirements.txt"
    if legacy_requirements.exists():
        for line in legacy_requirements.read_text(encoding="utf-8").splitlines():
            requirement = line.strip()
            if not requirement or requirement.startswith(("#", "-")):
                continue
            match = re.match(
                r"^([A-Za-z0-9_.-]+(?:\[[A-Za-z0-9_,.-]+\])?)(.*)$", requirement
            )
            name, version = (
                (match.group(1), match.group(2)) if match else (requirement, "")
            )
            entries.append(
                (
                    f"Legado · {name}",
                    version or "sin versión fijada",
                    "requirements.txt (aplicación Tkinter)",
                )
            )
    package = read_json(ROOT / "frontend" / "package.json")
    lock = read_json(ROOT / "frontend" / "package-lock.json")
    for group in ("dependencies", "devDependencies"):
        for name, declared in package.get(group, {}).items():
            locked = (
                lock.get("packages", {})
                .get(f"node_modules/{name}", {})
                .get("version", "no encontrado en lockfile")
            )
            entries.append(
                (name, locked, f"package.json ({declared}) / package-lock.json")
            )
    entries.extend(
        [
            ("PostgreSQL", "17-alpine (imagen Compose)", "infrastructure/compose.yaml"),
            ("Docker Compose", "servicio db declarado", "infrastructure/compose.yaml"),
        ]
    )
    return entries


def changelog_summary() -> list[str]:
    path = ROOT / "CHANGELOG.md"
    if not path.exists():
        return ["No se encontró `CHANGELOG.md`."]
    content = path.read_text(encoding="utf-8")
    match = re.search(r"## \[Unreleased\](.*?)(?=\n## |\Z)", content, re.DOTALL)
    if not match:
        return ["No se encontró una sección `[Unreleased]`."]
    items = [
        line.strip()
        for line in match.group(1).splitlines()
        if line.strip().startswith("-")
    ]
    return items[:8] or ["La sección `[Unreleased]` no contiene entradas."]


def discovered_migrations() -> list[dict[str, str]]:
    migrations: list[dict[str, str]] = []
    folder = ROOT / "backend" / "app" / "db" / "migrations" / "versions"
    for path in sorted(folder.glob("*.py")):
        if path.name == "__init__.py":
            continue
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"))
        except (OSError, SyntaxError):
            continue
        values: dict[str, str] = {}
        for node in tree.body:
            if isinstance(node, ast.Assign) and len(node.targets) == 1:
                target = node.targets[0]
                value = node.value
            elif isinstance(node, ast.AnnAssign):
                target = node.target
                value = node.value
            else:
                continue
            if (
                isinstance(target, ast.Name)
                and target.id in {"revision", "down_revision"}
                and isinstance(value, ast.Constant)
            ):
                values[target.id] = str(value.value)
        docstring = ast.get_docstring(tree) or ""
        migrations.append(
            {
                "file": path.name,
                "revision": values.get("revision", "no detectada"),
                "down_revision": values.get("down_revision", "no detectada"),
                "description": docstring.splitlines()[0]
                if docstring
                else "sin descripción de módulo",
            }
        )
    return migrations


def check_status() -> tuple[str, str]:
    if not RESULTS.exists():
        return (
            "Pendiente de ejecutar",
            "Ejecute `python scripts/generate_docs.py --run-checks` para registrar resultados reproducibles.",
        )
    results = read_json(RESULTS)
    stamp = results.get("generated_at", "fecha no registrada")
    rows: list[str] = [
        f"Verificaciones ejecutadas por el generador el **{stamp}**:",
        "",
        "| Verificación | Resultado |",
        "|---|---|",
    ]
    for name, item in results.get("checks", {}).items():
        code = item.get("exit_code")
        label = (
            "Aprobada"
            if code == 0
            else ("Fallida" if code is not None else "No disponible")
        )
        rows.append(f"| `{name}` | {label} (código {code}) |")
    pytest = results.get("checks", {}).get("backend_pytest_coverage", {})
    output = pytest.get("output", "")
    summary = next(
        (
            line.strip()
            for line in output.splitlines()
            if re.search(r"\bpassed\b|\bfailed\b", line) and "pytest" not in line
        ),
        "Resumen de pytest no detectado en la salida capturada.",
    )
    coverage_match = re.search(r"^TOTAL\s+\d+\s+\d+\s+([\d.]+)%", output, re.MULTILINE)
    failures = [
        line.strip() for line in output.splitlines() if line.startswith("FAILED ")
    ]
    skipped = [
        line.strip() for line in output.splitlines() if line.startswith("SKIPPED ")
    ]
    warnings = [
        line.strip()
        for line in output.splitlines()
        if "Warning:" in line or "warning:" in line
    ]
    unavailable = [
        name
        for name, item in results.get("checks", {}).items()
        if item.get("exit_code") is None
    ]
    failed_checks = [
        name
        for name, item in results.get("checks", {}).items()
        if item.get("exit_code") not in (0, None)
    ]
    rows.extend(
        [
            "",
            f"Resumen de pytest: `{summary}`.",
            "",
            f"Cobertura de líneas: **{coverage_match.group(1)}%**."
            if coverage_match
            else "Cobertura: no disponible en la salida capturada.",
            "",
            "Pruebas fallidas: "
            + (
                "; ".join(f"`{line}`" for line in failures)
                if failures
                else "ninguna reportada por pytest."
            ),
            "Pruebas omitidas: "
            + (
                "; ".join(f"`{line}`" for line in skipped)
                if skipped
                else "ninguna reportada por pytest."
            ),
            "Advertencias relevantes: "
            + (
                "; ".join(f"`{line}`" for line in warnings)
                if warnings
                else "ninguna capturada."
            ),
            "Comprobaciones fallidas: "
            + (
                ", ".join(f"`{name}`" for name in failed_checks)
                if failed_checks
                else "ninguna."
            ),
            "Comprobaciones no disponibles: "
            + (
                ", ".join(f"`{name}`" for name in unavailable)
                if unavailable
                else "ninguna."
            ),
            "",
            "La salida completa, warnings y errores queda registrada en `docs/_generated/verification.json`.",
        ]
    )
    return ("Ejecutado", "\n".join(rows))


def replace_generated(path: Path, content: str, check_only: bool = False) -> bool:
    block = f"{START}\n{content.rstrip()}\n{END}"
    if path.exists():
        existing = path.read_text(encoding="utf-8")
        if START in existing and END in existing:
            before, tail = existing.split(START, 1)
            _, after = tail.split(END, 1)
            updated = f"{before}{block}{after}"
        else:
            updated = f"{existing.rstrip()}\n\n{block}\n"
    else:
        updated = f"{block}\n"
    if check_only:
        if not path.exists():
            return False
        normalized = lambda value: re.sub(
            r"Generado: \*\*[^*]+\*\*", "Generado: **<fecha>**", value
        )
        return normalized(updated) == normalized(existing)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(updated, encoding="utf-8")
    return True


def generate(check_only: bool = False) -> list[Path]:
    now = datetime.now().astimezone().isoformat(timespec="seconds")
    routes = discovered_routes()
    models = discovered_models()
    technologies = technology_inventory()
    status, test_content = check_status()

    technology_md = "\n".join(
        [
            f"Generado: **{now}** · Fuentes: `backend/pyproject.toml`, `frontend/package.json`, `frontend/package-lock.json`, `infrastructure/compose.yaml`.",
            "",
            "| Componente/dependencia | Versión declarada o bloqueada | Fuente |",
            "|---|---|---|",
        ]
        + [
            f"| {name} | `{version}` | `{source}` |"
            for name, version, source in technologies
        ]
    )
    route_md = "\n".join(
        [
            f"Generado: **{now}** · Fuente: routers FastAPI bajo `backend/app/` (lectura AST).",
            "",
            "| Método | Ruta | Módulo/etiqueta | Handler |",
            "|---|---|---|---|",
        ]
        + [
            f"| `{r['method']}` | `{r['path']}` | {r['tag']} | `{r['handler']}` |"
            for r in routes
        ]
    )
    tree_md = (
        f"Generado: **{now}** · Fuente: archivos versionados en Git; se excluyen artefactos de entorno, dependencias instaladas y caches.\n\n```text\n"
        + "\n".join(project_tree())
        + "\n```"
    )
    modules = sorted(
        {
            str(p.parent.relative_to(ROOT / "backend" / "app" / "modules")).split("/")[
                0
            ]
            for p in (ROOT / "backend" / "app" / "modules").rglob("router.py")
        }
    )
    module_md = (
        f"Generado: **{now}** · Fuente: routers presentes bajo `backend/app/modules/`.\n\n"
        + (
            "\n".join(f"- `{m}`: router detectado" for m in modules)
            if modules
            else "- No se detectaron routers de módulos."
        )
    )
    model_lines = [
        f"Generado: **{now}** · Fuente: clases declarativas SQLAlchemy de `backend/app/db/models/`.",
        "",
        "| Clase | Tabla | Columnas mapeadas | Relaciones ORM declaradas | Archivo |",
        "|---|---|---|---|---|",
    ]
    for model in models:
        mapped = ", ".join(
            f"`{c['name']}{' PK' if c['primary'] else ''}{' FK' if c['foreign'] else ''}`"
            for c in model["columns"]
        )
        related = ", ".join(
            "`" + rel["field"] + " → " + rel["target"] + "`"
            for rel in model["relations"]
        )
        model_lines.append(
            f"| `{model['class']}` | `{model['table']}` | {mapped or '—'} | {related or '—'} | `{model['source']}` |"
        )
    mermaid = ["```mermaid", "erDiagram"]
    for model in models:
        mermaid.append(f"  {model['table'].upper()} {{")
        for column in model["columns"]:
            marks = " PK" if column["primary"] else " FK" if column["foreign"] else ""
            mermaid.append(f"    {column['type']} {column['name']}{marks}")
        mermaid.append("  }")
    table_by_class = {model["class"]: model["table"].upper() for model in models}
    seen_edges: set[tuple[str, str, str]] = set()
    for model in models:
        source_table = model["table"].upper()
        for relation in model["relations"]:
            target_table = table_by_class.get(relation["target"])
            if not target_table or target_table == source_table:
                continue
            edge_key = tuple(sorted((source_table, target_table)) + [relation["field"]])
            if edge_key in seen_edges:
                continue
            seen_edges.add(edge_key)
            cardinality = "||--o{" if relation["collection"] else "}o--||"
            mermaid.append(
                f"  {source_table} {cardinality} {target_table} : {relation['field']}"
            )
    mermaid.extend(
        [
            "```",
            "",
            "El diagrama obtiene columnas y relaciones ORM declaradas en el código; no enumera todas las restricciones de base. La cardinalidad se representa de forma orientativa a partir de relaciones de colección y debe contrastarse con la migración.",
        ]
    )
    migration_items = discovered_migrations()
    migration_text = (
        "; ".join(
            f"`{item['revision']}` ({item['description']}; anterior `{item['down_revision']}`; archivo `{item['file']}`)"
            for item in migration_items
        )
        or "ninguna detectada"
    )
    pyproject = tomllib.loads(
        (ROOT / "backend" / "pyproject.toml").read_text(encoding="utf-8")
    )
    package = read_json(ROOT / "frontend" / "package.json")
    change_md = (
        f"Generado: **{now}** · Versiones de aplicación: API `{pyproject.get('project', {}).get('version', 'no declarada')}`, web `{package.get('version', 'no declarada')}`. Fuente: manifiestos, migración Alembic y `CHANGELOG.md`.\n\n"
        f"Migraciones detectadas: {migration_text}.\n\nCambios recientes declarados:\n"
        + "\n".join(changelog_summary())
    )
    test_md = f"Estado: **{status}**\n\n{test_content}\n\nEl contenido automatizado diferencia comprobaciones realmente ejecutadas del estado pendiente; no se infieren resultados desde archivos de prueba."

    outputs = {
        ROOT / "docs" / "05_TECNOLOGIAS" / "TECNOLOGIAS.md": technology_md,
        ROOT / "docs" / "07_API" / "ENDPOINTS.md": route_md,
        ROOT / "docs" / "06_BASE_DATOS" / "MODELO_DATOS.md": "\n".join(model_lines)
        + "\n\n"
        + "\n".join(mermaid),
        ROOT / "docs" / "09_PRUEBAS" / "PRUEBAS.md": test_md,
        ROOT / "docs" / "_generated" / "ESTRUCTURA.md": tree_md,
        ROOT / "docs" / "_generated" / "MODULOS.md": module_md,
        ROOT / "docs" / "_generated" / "VERSIONES_Y_CAMBIOS.md": change_md,
    }
    stale: list[Path] = []
    for path, content in outputs.items():
        if not replace_generated(path, content, check_only=check_only):
            stale.append(path)
    print(
        f"Documentación {'revisada' if check_only else 'generada'}: {len(outputs)} archivos; {len(routes)} rutas; {len(models)} tablas; {now}."
    )
    if check_only and stale:
        print(
            "Documentos desactualizados: "
            + ", ".join(path.relative_to(ROOT).as_posix() for path in stale)
        )
    return stale


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--run-checks",
        action="store_true",
        help="Ejecuta pytest/cobertura, Ruff, mypy y comprobaciones frontend antes de generar documentos.",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Comprueba que las secciones generadas estén sincronizadas sin modificarlas (para CI).",
    )
    args = parser.parse_args()
    if args.check and args.run_checks:
        parser.error("--check y --run-checks no se pueden combinar")
    if args.run_checks:
        results = run_checks()
        failed = [
            name for name, item in results["checks"].items() if item["exit_code"] != 0
        ]
        print(
            f"Verificaciones ejecutadas: {len(results['checks'])}; con error/no disponibles: {len(failed)}."
        )
        for name in failed:
            print(f"- {name}: código {results['checks'][name]['exit_code']}")
    stale = generate(check_only=args.check)
    if args.check and stale:
        return 1
    if args.run_checks and failed:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
