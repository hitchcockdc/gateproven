"""Exceptions to a rule: written down, approved, and never open-ended."""

from datetime import date
from pathlib import Path

import yaml

from .policy import PolicyError, _Loader, _names, _same_keys

FIELDS = {"app", "rule", "reason", "risk", "approved_by", "starts", "ends"}
LONGEST_DAYS = 180


def load_exceptions(folder):
    """Read every exception file, refusing one that is incomplete or has no end."""
    found = []
    for path in sorted(Path(folder).glob("*.yaml")):
        data = yaml.load(path.read_text(), _Loader)
        _same_keys(data, FIELDS, path.name)
        for name in ("app", "rule", "reason", "risk"):
            if not isinstance(data[name], str) or not data[name].strip():
                raise PolicyError(f"{path.name}: {name} must not be blank")
        if not _names(data["approved_by"]) or not data["approved_by"]:
            raise PolicyError(f"{path.name}: approved_by must name at least one person or team")
        if type(data["starts"]) is not date or type(data["ends"]) is not date:
            raise PolicyError(f"{path.name}: starts and ends must be dates, such as 2027-03-31")
        if not 0 < (data["ends"] - data["starts"]).days <= LONGEST_DAYS:
            raise PolicyError(f"{path.name}: must end after it starts, within {LONGEST_DAYS} days")
        found.append(data | {"file": path.name})
    return found


def state(exception, today):
    if today < exception["starts"]:
        return "not started"
    return "open" if today <= exception["ends"] else "EXPIRED"
