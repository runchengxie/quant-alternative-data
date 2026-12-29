"""Release only the aggregate counts used on the R&D screen page."""

import json

from .revenue_continuations import locked

VENUES = ("SH", "SZ")
HEADERS = ("read", "expense", "heading", "hit", "extended")
SPLITS = ("change", "change_registration", "five", "five_registration")


def integer(x):
    if type(x) is not int or x < 0:
        raise ValueError("Expected a public count")
    return x


def counts(row, fields):
    return [integer(row[k]) for k in fields]


def release(data):
    result = {}
    result["archive"] = counts(data["all"], ("files", "read", "thin", "registered"))
    result["industries"] = [integer(data["industries"]), integer(data["unknown"]["files"])]
    result["pilot"] = counts(data["assignment"]["pilot"], (*HEADERS, "nearby"))
    result["otherYears"] = integer(data["assignment"]["other_pilot_year"]["files"])
    result["expansion"] = counts(
        data["assignment"]["expansion"], ("files", *HEADERS, "expense_no_hit", "expense_no_either")
    )
    result["draw"] = counts(data["draw"], ("reports", "pages"))
    result["boards"] = {
        prefix: counts(data["recent_boards"][prefix], HEADERS) for prefix in ("00", "30", "60", "68")
    }
    result["recent"] = counts(data["recent"], HEADERS)
    result["withoutExample"] = counts(data["without_example"], HEADERS)
    result["failures"] = [
        integer(data["all"]["failures"].get(k, 0)) for k in ("timeout", "blank", "reader_error", "oversize")
    ]
    result["annual"] = {}
    result["panels"] = {}
    matched = data["recent_sectors"]
    result["paired"] = {"cells": integer(matched["cells"])}
    for market in VENUES:
        section = data["exchanges"][market]
        result["annual"][market] = [
            [int(y), *counts(section["annual"][y], HEADERS)]
            for y in map(str, range(2015, 2026))
            if y in section["annual"]
        ]
        result["panels"][market] = {}
        for key in SPLITS:
            r = section["panels"][key]
            years = sorted(r["years"])
            result["panels"][market][key] = [
                *counts(r, ("codes", "always", "always_extended", "gain", "loss")),
                integer(r["years"][years[0]]["hit"]),
                integer(r["years"][years[-1]]["hit"]),
            ]
        section = matched[market]
        shares = [section[k] for k in ("hit", "extended")]
        if any(type(share) is not float or not 0 <= share <= 1 for share in shares):
            raise ValueError("Invalid industry match")
        result["paired"][market] = [integer(section["read"]), *shares]
    return result


def render(source, proof):
    data = release(locked(source, proof["counts"]))
    return "export const coverage=" + json.dumps(data, indent=2) + ";\n"
