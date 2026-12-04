"""Suggest a town's electric and gas utilities from data/utilities/towns.csv. The user confirms."""
import csv
import re
from dataclasses import dataclass, field
from pathlib import Path

from config import DATA_DIR


@dataclass
class UtilityLookup:
    found: bool
    town: str
    electric_utility: str | None = None
    electric_is_municipal: bool | None = None
    gas_utilities: list[str] = field(default_factory=list)


_SUFFIX = re.compile(r"(,\s*(ma|mass|massachusetts)|\s+(ma|massachusetts))$")


def _norm(town: str) -> str:
    t = " ".join(town.strip().casefold().split())
    t = _SUFFIX.sub("", t).strip()
    return t


class TownTable:
    def __init__(self, rows: list[dict]):
        self._rows = {_norm(r["town"]): r for r in rows}

    @classmethod
    def load(cls, path: Path = DATA_DIR / "utilities/towns.csv") -> "TownTable":
        with open(path, newline="", encoding="utf-8") as f:
            return cls(list(csv.DictReader(f)))

    def lookup(self, town: str) -> UtilityLookup:
        row = self._rows.get(_norm(town))
        if row is None:
            return UtilityLookup(found=False, town=town.strip())
        muni = {"true": True, "false": False}.get(row["electric_is_municipal"].strip().lower())
        gas = [g for g in row["gas_utilities"].split(";") if g.strip()]
        return UtilityLookup(True, row["town"], row["electric_utility"] or None, muni, gas)
