"""Load a city's configuration.

Everything that differs between cities lives in pipeline/cities/<id>.toml:
where the data is, what each field is called, and what each status, outcome
and request type means. Adding a city should mean adding a file here, not code.
"""
from __future__ import annotations

import tomllib
from dataclasses import dataclass, field
from pathlib import Path

CITIES_DIR = Path(__file__).resolve().parent.parent / "cities"

# What a ticket's status means for timing.
STATES = {"open", "closed", "duplicate", "transferred"}
# What a closed ticket's recorded outcome means.
OUTCOMES = {"fixed", "no_action", "unspecified", "in_progress"}


class ConfigError(ValueError):
    """The city file is wrong in a way a person has to fix."""


@dataclass(frozen=True)
class Service:
    slug: str
    label: str
    label_es: str
    types: tuple[str, ...]


@dataclass(frozen=True)
class CityConfig:
    id: str
    name: str
    timezone: str
    area_kind: str  # "neighborhood" or "ward": what the city's own area field holds
    layers: tuple[str, ...]
    page_size: int
    where: str
    fields: dict[str, str]
    status: dict[str, str]
    outcome: dict[str, str]
    services: tuple[Service, ...]
    source_name: str
    source_url: str
    area_aliases: dict[str, str] = field(default_factory=dict)
    # For cities with no outcome column: what a status itself tells us (e.g. "Canceled").
    status_outcome: dict[str, str] = field(default_factory=dict)
    # Optional: the city's boundary layer with resident counts. Empty means no equity view.
    people: dict = field(default_factory=dict)

    @property
    def type_to_service(self) -> dict[str, str]:
        return {t: s.slug for s in self.services for t in s.types}


REQUIRED_FIELDS = ("id", "type", "created", "closed", "status", "status_date", "area")


def load_city(city_id: str, cities_dir: Path = CITIES_DIR) -> CityConfig:
    path = cities_dir / f"{city_id}.toml"
    if not path.exists():
        known = sorted(p.stem for p in cities_dir.glob("*.toml"))
        raise ConfigError(f"No city file at {path}. Known cities: {', '.join(known) or 'none'}.")
    raw = tomllib.loads(path.read_text(encoding="utf-8"))
    src = raw["source"]

    missing = [f for f in REQUIRED_FIELDS if f not in raw["fields"]]
    if missing:
        raise ConfigError(f"{path.name}: [fields] is missing {', '.join(missing)}.")
    bad = {k: v for k, v in raw["status"].items() if v not in STATES}
    if bad:
        raise ConfigError(f"{path.name}: [status] values must be one of {sorted(STATES)}; got {bad}.")
    bad = {k: v for k, v in raw.get("outcome", {}).items() if v not in OUTCOMES}
    if bad:
        raise ConfigError(f"{path.name}: [outcome] values must be one of {sorted(OUTCOMES)}; got {bad}.")

    bad = {k: v for k, v in raw.get("status_outcome", {}).items() if v not in OUTCOMES or k not in raw["status"]}
    if bad:
        raise ConfigError(f"{path.name}: [status_outcome] must name statuses from [status] and outcomes from {sorted(OUTCOMES)}; got {bad}.")

    services = tuple(
        Service(slug=slug, label=s["label"], label_es=s["label_es"], types=tuple(s["types"]))
        for slug, s in raw["services"].items()
    )
    seen: dict[str, str] = {}
    for s in services:
        for t in s.types:
            if t in seen:
                raise ConfigError(f"{path.name}: request type {t!r} is in both {seen[t]!r} and {s.slug!r}.")
            seen[t] = s.slug

    return CityConfig(
        id=raw["id"],
        name=raw["name"],
        timezone=raw["timezone"],
        area_kind=raw["area_kind"],
        layers=tuple(src["layers"]),
        page_size=int(src["page_size"]),
        where=src.get("where", "1=1"),
        fields=dict(raw["fields"]),
        status=dict(raw["status"]),
        outcome=dict(raw.get("outcome", {})),
        services=services,
        source_name=src["name"],
        source_url=src["url"],
        area_aliases=dict(raw.get("area_aliases", {})),
        status_outcome=dict(raw.get("status_outcome", {})),
        people=dict(raw.get("people", {})),
    )


def list_cities(cities_dir: Path = CITIES_DIR) -> list[str]:
    return sorted(p.stem for p in cities_dir.glob("*.toml"))
