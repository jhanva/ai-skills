#!/usr/bin/env python3
"""Enlaza skills del repo en el scope personal sin duplicar su contenido."""

from __future__ import annotations

import argparse
import json
import os
import re
import stat
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

try:
    import tomllib
except ImportError:  # Python < 3.11
    tomllib = None


ROOT = Path(__file__).resolve().parents[1]
PROVIDERS = ("claude", "codex")
# Solo los marketplaces de este repo: ai-skills y sus variantes locales.
OWN_MARKETPLACE = re.compile(r"^ai-skills(-[a-z0-9]+)*$")


@dataclass(frozen=True)
class LinkItem:
    name: str
    source: Path
    destination: Path


def available_plugins(repo: Path) -> list[str]:
    return sorted(
        path.name
        for path in (repo / "plugins").iterdir()
        if path.is_dir() and (path / "skills").is_dir()
    )


def build_plan(repo: Path, target: Path, plugins: list[str]) -> list[LinkItem]:
    known = set(available_plugins(repo))
    unknown = sorted(set(plugins) - known)
    if unknown:
        raise ValueError(f"Plugins desconocidos: {', '.join(unknown)}")

    plan: list[LinkItem] = []
    seen: set[str] = set()
    for plugin in plugins:
        for source in sorted((repo / "plugins" / plugin / "skills").iterdir()):
            if not source.is_dir() or not (source / "SKILL.md").is_file():
                continue
            if source.name in seen:
                raise ValueError(f"Skill duplicada entre plugins: {source.name}")
            seen.add(source.name)
            plan.append(LinkItem(source.name, source.resolve(), target / source.name))
    return plan


def is_link_like(path: Path) -> bool:
    """Symlink o junction, aunque su destino ya no exista."""
    if path.is_symlink():
        return True
    if os.name != "nt":
        return False
    try:
        tag = getattr(os.lstat(path), "st_reparse_tag", 0)
    except OSError:
        return False
    return tag == getattr(stat, "IO_REPARSE_TAG_MOUNT_POINT", 0xA0000003)


def same_link(destination: Path, source: Path) -> bool:
    return is_link_like(destination) and destination.resolve(strict=False) == source.resolve()


def create_link(item: LinkItem, junction: bool) -> None:
    if junction:
        result = subprocess.run(
            ["cmd", "/c", "mklink", "/J", str(item.destination), str(item.source)],
            text=True,
            capture_output=True,
            check=False,
        )
        if result.returncode:
            raise OSError(result.stderr.strip() or result.stdout.strip())
        return
    item.destination.symlink_to(item.source, target_is_directory=True)


def apply_links(plan: list[LinkItem], dry_run: bool, junction: bool = False) -> list[str]:
    errors: list[str] = []
    for item in plan:
        if same_link(item.destination, item.source):
            print(f"OK      {item.name} -> {item.source}")
            continue
        if os.path.lexists(item.destination):
            errors.append(f"COLISION {item.destination}: ya existe y no apunta a {item.source}")
            continue
        if dry_run:
            action = "JUNCTION" if junction else "LINK"
            print(f"{action:8} {item.name} -> {item.source}")
            continue
        item.destination.parent.mkdir(parents=True, exist_ok=True)
        try:
            create_link(item, junction)
            action = "JUNCTION" if junction else "LINK"
            print(f"{action:8} {item.name} -> {item.source}")
        except OSError as exc:
            if os.name == "nt" and getattr(exc, "winerror", None) == 1314:
                errors.append(
                    f"PERMISO {item.destination}: activa Windows Developer Mode "
                    "o ejecuta una terminal elevada"
                )
            else:
                errors.append(f"ERROR   {item.destination}: {exc}")
    return errors


def remove_links(plan: list[LinkItem], dry_run: bool) -> list[str]:
    errors: list[str] = []
    for item in plan:
        if not os.path.lexists(item.destination):
            continue
        if not same_link(item.destination, item.source):
            errors.append(f"OMITIR  {item.destination}: no es un enlace gestionado por este repo")
            continue
        print(f"REMOVE  {item.name} -> {item.source}")
        if not dry_run:
            if item.destination.is_symlink():
                item.destination.unlink()
            else:
                os.rmdir(item.destination)
    return errors


def show_status(plan: list[LinkItem]) -> list[str]:
    errors: list[str] = []
    for item in plan:
        if same_link(item.destination, item.source):
            state = "linked"
        elif os.path.lexists(item.destination):
            state = "collision"
            errors.append(str(item.destination))
        else:
            state = "missing"
        print(f"{state:9} {item.name} -> {item.source}")
    return errors


@dataclass(frozen=True)
class Context:
    repo: Path
    home: Path
    env: dict[str, str]


def display(path: Path, ctx: Context) -> str:
    """Ruta sin datos privados: relativa al repo o al home cuando es posible."""
    for base, label in ((ctx.repo, "<repo>"), (ctx.home, "~")):
        try:
            relative = path.relative_to(base)
        except ValueError:
            continue
        return f"{label}/{relative.as_posix()}" if relative.parts else label
    return f"<externo>/{path.parent.name}/{path.name}"


def active_profile(provider: str, ctx: Context) -> Path:
    variable = "CLAUDE_CONFIG_DIR" if provider == "claude" else "CODEX_HOME"
    value = ctx.env.get(variable)
    return Path(value).expanduser() if value else ctx.home / f".{provider}"


def detect_profiles(provider: str, ctx: Context) -> list[Path]:
    """Perfil activo primero y despues los perfiles hermanos (~/.claude-*, ~/.codex-*)."""
    markers = (
        ("settings.json", "plugins", "skills")
        if provider == "claude"
        else ("config.toml", "plugins", "skills")
    )
    candidates = [active_profile(provider, ctx), ctx.home / f".{provider}"]
    candidates += sorted(
        path
        for path in ctx.home.glob(f".{provider}-*")
        if any((path / marker).exists() for marker in markers)
    )
    found: list[Path] = []
    for path in candidates:
        if path.is_dir() and path not in found:
            found.append(path)
    return found


def skill_locations(provider: str, profile: Path, ctx: Context, target: Path | None) -> list[Path]:
    """Directorios que el runtime lee. El primero es el destino de instalacion."""
    if target:
        locations = [target]
    elif provider == "claude":
        locations = [profile / "skills"]
    elif profile == active_profile(provider, ctx):
        locations = [ctx.home / ".agents" / "skills", profile / "skills"]
    else:
        locations = [profile / "skills", ctx.home / ".agents" / "skills"]
    if provider == "codex" and target:
        locations += [ctx.home / ".agents" / "skills", profile / "skills"]
    unique: list[Path] = []
    for path in locations:
        if all(path.resolve() != other.resolve() for other in unique):
            unique.append(path)
    return unique


def installed_plugins(provider: str, profile: Path) -> dict[str, str]:
    """Plugins de este repo activos en el perfil: nombre -> marketplace.

    Lanza ValueError si el estado existe y no se puede interpretar.
    """
    try:
        if provider == "claude":
            keys = _claude_plugin_keys(profile)
        else:
            keys = _codex_plugin_keys(profile)
    except (OSError, ValueError, AttributeError, TypeError) as exc:
        raise ValueError(f"estado de plugins ilegible ({type(exc).__name__})") from None
    result: dict[str, str] = {}
    for key in keys:
        name, _, marketplace = key.partition("@")
        if OWN_MARKETPLACE.match(marketplace):
            result[name] = marketplace
    return result


def _read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8-sig")) if path.is_file() else {}


def _claude_plugin_keys(profile: Path) -> list[str]:
    installed = _read_json(profile / "plugins" / "installed_plugins.json").get("plugins", {})
    enabled = _read_json(profile / "settings.json").get("enabledPlugins") or {}
    keys = []
    for key, entries in installed.items():
        entries = entries if isinstance(entries, list) else [entries]
        # Las instalaciones de scope project/local no cubren el scope personal.
        if enabled.get(key, True) and any(e.get("scope", "user") == "user" for e in entries):
            keys.append(key)
    return keys


def _codex_plugin_keys(profile: Path) -> list[str]:
    config = profile / "config.toml"
    if not config.is_file():
        return []
    if tomllib is None:
        raise ValueError("se requiere Python 3.11 para leer config.toml")
    plugins = tomllib.loads(config.read_text(encoding="utf-8-sig")).get("plugins", {})
    return [key for key, value in plugins.items() if value.get("enabled", True)]


def frontmatter(path: Path) -> str:
    try:
        text = path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeError):
        return ""
    match = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n", text, re.S)
    return match.group(1) if match else ""


def skill_name(skill: Path) -> str | None:
    match = re.search(r"^name:[ \t]*[\"']?([\w-]+)", frontmatter(skill / "SKILL.md"), re.M)
    return match.group(1) if match else None


def policy_errors(skill: Path) -> list[str]:
    """Coherencia entre el frontmatter de SKILL.md y agents/openai.yaml."""
    meta = frontmatter(skill / "SKILL.md")
    if not meta:
        return ["SKILL.md sin frontmatter"]
    errors = []
    if skill_name(skill) != skill.name:
        errors.append("name no coincide con el directorio")
    if not re.search(r"^description:", meta, re.M):
        errors.append("sin description")
    explicit_only = bool(re.search(r"^disable-model-invocation:[ \t]*true\b", meta, re.M))
    try:
        policy = (skill / "agents" / "openai.yaml").read_text(encoding="utf-8-sig")
    except (OSError, UnicodeError):
        return errors + ["falta agents/openai.yaml"]
    match = re.search(r"^[ \t]+allow_implicit_invocation:[ \t]*(true|false)\b", policy, re.M)
    if not match:
        errors.append("openai.yaml sin allow_implicit_invocation")
    elif explicit_only == (match.group(1) == "true"):
        errors.append("politica de invocacion distinta entre Claude Code y Codex")
    return errors


def same_content(entry: Path, source: Path) -> bool:
    try:
        first = (entry / "SKILL.md").read_bytes()
        second = (source / "SKILL.md").read_bytes()
    except OSError:
        return False
    return first.replace(b"\r\n", b"\n") == second.replace(b"\r\n", b"\n")


def classify(entry: Path, source: Path) -> str:
    if same_link(entry, source):
        return "enlace"
    if is_link_like(entry) and not entry.exists():
        return "roto"
    if not is_link_like(entry) and same_content(entry, source):
        return "copia"
    return "ajeno"


def scan(locations: list[Path]) -> list[Path]:
    """Entradas visibles de los directorios de skills; las ocultas son del runtime."""
    entries: list[Path] = []
    for location in locations:
        if location.is_dir():
            entries += sorted(p for p in location.iterdir() if not p.name.startswith("."))
    return entries


def inspect_profile(
    plan: list[LinkItem], locations: list[Path], plugins: dict[str, str]
) -> tuple[list[tuple[LinkItem, str, list[Path]]], list[Path]]:
    """Estado de cada skill y enlaces rotos que no corresponden al plan. Solo lee."""
    entries = scan(locations)
    names = {p: skill_name(p) for p in entries if p.is_dir()}
    states = []
    for item in plan:
        found = [p for p in entries if p.name == item.name or names.get(p) == item.name]
        kinds = [classify(p, item.source) for p in found]
        plugin = item.source.parents[1].name
        problems = policy_errors(item.source)
        if problems:
            state = f"politica ({'; '.join(problems)})"
        elif len(found) + (plugin in plugins) > 1:
            state = "duplicado"
        elif plugin in plugins:
            state = "plugin"
        elif not found:
            state = "falta"
        elif kinds[0] != "enlace":
            state = kinds[0]
        else:
            state = "ok" if found[0].parent == locations[0] else "heredado"
        states.append((item, state, found))
    planned = {p for _, _, found in states for p in found}
    broken = [p for p in entries if p not in planned and is_link_like(p) and not p.exists()]
    return states, broken


HEALTHY = {"ok", "heredado", "plugin", "falta"}


def run_provider(args: argparse.Namespace, provider: str, profile: Path, ctx: Context) -> bool:
    """Audita o modifica un perfil. Devuelve True si quedan problemas."""
    target = args.target.expanduser().absolute() if args.target else None
    locations = skill_locations(provider, profile, ctx, target)
    destination = locations[0]
    plugins_dir = available_plugins(ctx.repo) if args.all else args.plugins
    plan = build_plan(ctx.repo, destination, plugins_dir)
    print(f"== {provider} perfil={display(profile, ctx)} destino={display(destination, ctx)}")

    failed = False
    try:
        plugins = installed_plugins(provider, profile)
    except ValueError as exc:
        print(f"ERROR     {exc}")
        if not args.audit and not args.remove:
            return True
        plugins, failed = {}, True
    for name, marketplace in sorted(plugins.items()):
        print(f"INSTALADO {name}@{marketplace}")

    resolved = destination.resolve()
    writes = not args.audit and not args.dry_run
    if writes and (resolved == ctx.repo or ctx.repo in resolved.parents):
        print("ERROR     el destino apunta dentro del repo; no se escribe")
        return True

    if args.remove:
        for item in plan:
            if same_link(item.destination, item.source):
                print(f"REMOVE    {item.name}")
                if writes:
                    if item.destination.is_symlink():
                        item.destination.unlink()
                    else:
                        os.rmdir(item.destination)
            elif os.path.lexists(item.destination):
                print(f"OMITIR    {item.name}: no es un enlace gestionado por este repo")
                failed = True
        return failed

    states, broken = inspect_profile(plan, locations, plugins)
    for item, state, found in states:
        where = ", ".join(display(p, ctx) for p in found)
        if state == "falta" and not args.audit:
            action = "JUNCTION" if args.junction else "LINK"
            if writes:
                try:
                    destination.mkdir(parents=True, exist_ok=True)
                    create_link(item, args.junction)
                except OSError as exc:
                    hint = ""
                    if getattr(exc, "winerror", None) == 1314:
                        hint = ": activa Windows Developer Mode o usa junctions"
                    print(f"ERROR     {item.name}: no se pudo crear el enlace{hint}")
                    failed = True
                    continue
            else:
                action = f"PLAN-{action}"
            print(f"{action:9} {item.name}")
            continue
        print(f"{state:9} {item.name}" + (f" [{where}]" if where else ""))
        failed = failed or state not in HEALTHY
    for entry in broken:
        print(f"roto      {entry.name} [{display(entry, ctx)}]")
        failed = True
    return failed


def run_providers(args: argparse.Namespace, ctx: Context) -> int:
    requested = PROVIDERS if args.provider in (None, "all") else (args.provider,)
    jobs: list[tuple[str, Path]] = []
    for provider in requested:
        if args.profile:
            jobs.append((provider, args.profile.expanduser().absolute()))
            continue
        profiles = detect_profiles(provider, ctx)
        if not args.audit:
            # Solo se escribe en el perfil activo; los demas requieren --profile.
            active = active_profile(provider, ctx)
            if args.provider == provider:
                profiles = [active]
            else:
                profiles = [p for p in profiles if p == active]
        elif not profiles and args.provider == provider:
            profiles = [active_profile(provider, ctx)]
        jobs += [(provider, profile) for profile in profiles]
    if not jobs:
        print("ERROR: no se detectaron perfiles; indica --provider", file=sys.stderr)
        return 2
    try:
        results = [run_provider(args, provider, profile, ctx) for provider, profile in jobs]
    except (OSError, ValueError) as exc:
        message = exc.strerror if isinstance(exc, OSError) else exc
        print(f"ERROR: {message}", file=sys.stderr)
        return 2
    return 1 if any(results) else 0


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Expone skills del repo en el scope personal mediante enlaces. Sin --provider "
            "ni --audit usa ~/.agents/skills."
        )
    )
    parser.add_argument("--plugin", action="append", dest="plugins")
    parser.add_argument("--all", action="store_true", help="Incluye todos los plugins")
    parser.add_argument("--target", type=Path, help="Directorio de skills explicito")
    parser.add_argument("--provider", choices=(*PROVIDERS, "all"))
    parser.add_argument("--audit", action="store_true", help="Solo lectura")
    parser.add_argument("--profile", type=Path, help="Directorio de perfil; exige un provider")
    parser.add_argument("--home", type=Path, help="Home alternativo; ignora variables de perfil")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--status", action="store_true")
    parser.add_argument("--remove", action="store_true")
    parser.add_argument(
        "--junction",
        action="store_true",
        help="En Windows crea junctions vivas cuando los symlinks requieren privilegios",
    )
    args = parser.parse_args(argv)
    if args.all and args.plugins:
        parser.error("usa --all o --plugin, no ambos")
    if args.status and args.remove:
        parser.error("usa --status o --remove, no ambos")
    if args.audit and (args.remove or args.dry_run):
        parser.error("--audit no admite --remove ni --dry-run")
    managed = args.audit or args.provider is not None
    if not managed and (args.profile or args.home):
        parser.error("--profile y --home requieren --provider o --audit")
    if args.profile and args.provider in (None, "all"):
        parser.error("--profile requiere --provider claude o codex")
    if args.target and managed and args.provider in (None, "all"):
        parser.error("--target requiere --provider claude o codex")
    if args.junction and os.name != "nt":
        parser.error("--junction solo esta disponible en Windows")
    if managed and args.status:
        args.audit, args.status = True, False
    if not args.all and not args.plugins:
        if args.audit:
            args.all = True
        else:
            args.plugins = ["core"]
    return args


def main(argv: list[str] | None = None) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)
    if args.audit or args.provider:
        home = (args.home or Path.home()).expanduser().absolute()
        env = {} if args.home else dict(os.environ)
        return run_providers(args, Context(ROOT, home, env))
    args.target = args.target or Path.home() / ".agents" / "skills"
    plugins = available_plugins(ROOT) if args.all else args.plugins
    try:
        plan = build_plan(ROOT, args.target.expanduser(), plugins)
    except (OSError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    if args.status:
        errors = show_status(plan)
    elif args.remove:
        errors = remove_links(plan, args.dry_run)
    else:
        errors = apply_links(plan, args.dry_run, junction=args.junction)

    for error in errors:
        print(error, file=sys.stderr)
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
