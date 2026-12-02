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
    what: str = ""      # one sentence on what counts as this service
    what_es: str = ""
    funding: str = ""   # funding-atlas category of grants that could pay for the work, or ""


@dataclass(frozen=True)
class CityConfig:
    id: str
    name: str
    timezone: str
    area_kind: str  # what the city's own area field holds; one of AREA_KINDS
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
    state: str = ""  # two-letter state, for grouping cities and for state funding programs
    source_kind: str = "arcgis"  # which reader in readers.py talks to this city
    # Only read requests filed in the last N days. Needed where one dataset holds every year.
    since_days: int | None = None
    # Socrata only: read the first full window this many days at a time. One huge result set gets
    # slower with every page; many small ones do not.
    chunk_days: int | None = None
    # Closures with an outcome the city file does not explain are tolerated up to this share, then the run stops.
    max_unmapped_outcome_share: float = 0.005
    # The city publishes dates without a time of day, so waits are whole days.
    day_precision: bool = False
    # What sits between date and time in a Socrata text date: "T", or " " for a few portals.
    date_sep: str = "T"
    # Where a closed request has no close date, use its last status change (never earlier than the truth).
    closed_fallback: bool = False
    # Write "WESTWOOD" as "Westwood" unless [area_aliases] names the area.
    area_title_case: bool = False
    # Turn a bare district number into a name, e.g. "District {}". Aliases are applied first.
    area_format: str = ""
    # Keep only areas named in [area_aliases]; anything else (parks, airports, "Unspecified") is no area.
    area_strict: bool = False
    # How many days old the newest request may be before the feed is called stalled.
    stale_after_days: int = 3
    # Optional: the official boundary layer for the city's areas (map and find-my-area).
    boundaries: dict = field(default_factory=dict)
    # Optional: how a resident reports a problem (phone, web, app), checked by hand.
    report: dict = field(default_factory=dict)
    # Optional: caveats a reader must see beside the figures, in both languages.
    # {"city": ..., "city_es": ..., "services": {slug: {"en": ..., "es": ...}}}
    notes: dict = field(default_factory=dict)
    # Socrata only: a [fields] name that stands for an expression over the city's columns.
    computed: dict[str, str] = field(default_factory=dict)
    # An outcome value that changes what the request counts as (a duplicate, a hand-off).
    outcome_state: dict[str, str] = field(default_factory=dict)

    @property
    def type_to_service(self) -> dict[str, str]:
        return {t: s.slug for s in self.services for t in s.types}


# status_date is optional: without it every run re-reads the whole window.
REQUIRED_FIELDS = ("id", "type", "created", "closed", "status", "area")
AREA_KINDS = {"neighborhood", "ward", "council_district"}
SOURCE_KINDS = {"arcgis", "socrata", "ckan", "opendatasoft"}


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
    if raw["area_kind"] not in AREA_KINDS:
        raise ConfigError(f"{path.name}: area_kind must be one of {sorted(AREA_KINDS)}; got {raw['area_kind']!r}.")
    kind = src.get("kind", "arcgis")
    if kind not in SOURCE_KINDS:
        raise ConfigError(f"{path.name}: [source] kind must be one of {sorted(SOURCE_KINDS)}; got {kind!r}.")
    if kind in ("socrata", "ckan", "opendatasoft") and not src.get("since_days"):
        raise ConfigError(f"{path.name}: a Socrata or CKAN source needs since_days, or the first run downloads every year the city has.")
    bad = {k: v for k, v in raw["status"].items() if v not in STATES}
    if bad:
        raise ConfigError(f"{path.name}: [status] values must be one of {sorted(STATES)}; got {bad}.")
    bad = {k: v for k, v in raw.get("outcome", {}).items() if v not in OUTCOMES}
    if bad:
        raise ConfigError(f"{path.name}: [outcome] values must be one of {sorted(OUTCOMES)}; got {bad}.")

    bad = {k: v for k, v in raw.get("status_outcome", {}).items() if v not in OUTCOMES or k not in raw["status"]}
    if bad:
        raise ConfigError(f"{path.name}: [status_outcome] must name statuses from [status] and outcomes from {sorted(OUTCOMES)}; got {bad}.")

    shared = shared_services()
    unknown = [slug for slug, s in raw["services"].items() if slug not in shared and "label" not in s]
    if unknown:
        raise ConfigError(f"{path.name}: services {unknown} are not in pipeline/services.toml and carry no label of their own.")
    services = tuple(
        Service(slug=slug, types=tuple(s["types"]), **{
            k: s.get(k, shared.get(slug, {}).get(k, "")) for k in ("label", "label_es", "what", "what_es", "funding")
        })
        for slug, s in raw["services"].items()
    )
    # A city with hundreds of outcome phrases keeps them in a file of their own, beside the city file:
    # [outcome] maps a phrase to an outcome, [outcome_state] maps a phrase to a state.
    if src.get("outcome_file"):
        extra = tomllib.loads((cities_dir / src["outcome_file"]).read_text(encoding="utf-8"))
        raw["outcome"] = {**extra.get("outcome", {}), **raw.get("outcome", {})}
        raw["outcome_state"] = {**extra.get("outcome_state", {}), **raw.get("outcome_state", {})}
        bad = {k: v for k, v in raw["outcome"].items() if v not in OUTCOMES}
        if bad:
            raise ConfigError(f"{src['outcome_file']}: [outcome] values must be one of {sorted(OUTCOMES)}; got {bad}.")
    notes = dict(raw.get("notes", {}))
    if bool(notes.get("city")) != bool(notes.get("city_es")):
        raise ConfigError(f"{path.name}: [notes] needs both city and city_es, or neither.")
    for slug, note in notes.get("services", {}).items():
        if slug not in raw["services"] or not note.get("en") or not note.get("es"):
            raise ConfigError(f"{path.name}: [notes.services.{slug}] must name a service in this file and carry both en and es.")
    bad = {k: v for k, v in raw.get("outcome_state", {}).items() if v not in STATES}
    if bad:
        raise ConfigError(f"{path.name}: [outcome_state] values must be one of {sorted(STATES)}; got {bad}.")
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
        state=raw.get("state", ""),
        source_kind=kind,
        since_days=int(src["since_days"]) if src.get("since_days") else None,
        chunk_days=int(src["chunk_days"]) if src.get("chunk_days") else None,
        max_unmapped_outcome_share=float(src.get("max_unmapped_outcome_share", 0.005)),
        day_precision=bool(src.get("day_precision", False)),
        date_sep=src.get("date_sep", "T"),
        closed_fallback=bool(src.get("closed_fallback", False)),
        area_title_case=bool(raw.get("area_title_case", False)),
        area_format=raw.get("area_format", ""),
        area_strict=bool(raw.get("area_strict", False)),
        stale_after_days=int(raw.get("stale_after_days", 3)),
        boundaries=dict(raw.get("boundaries", {})),
        report=dict(raw.get("report", {})),
        notes=notes,
        computed=dict(src.get("computed", {})),
        outcome_state=dict(raw.get("outcome_state", {})),
    )


def shared_services(path: Path = CITIES_DIR.parent / "services.toml") -> dict[str, dict]:
    return tomllib.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def list_cities(cities_dir: Path = CITIES_DIR) -> list[str]:
    # A file named "<city>-outcomes.toml" is a phrase list belonging to a city, not a city.
    return sorted(p.stem for p in cities_dir.glob("*.toml") if not p.stem.endswith("-outcomes"))
