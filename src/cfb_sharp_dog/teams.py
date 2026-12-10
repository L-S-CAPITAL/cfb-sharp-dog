"""Blue-blood team sets, keyed by ESPN team id (the id used by every data source in this repo)."""

# The rule Toby specified. Notre Dame is an independent: it has no conference, so it can only
# qualify in a game ESPN flags as a conference game (e.g. its scheduled ACC games), which is
# rare to never. It is kept in the list on purpose; see README.
CORE8 = {
    "333": "Alabama",
    "194": "Ohio State",
    "130": "Michigan",
    "251": "Texas",
    "201": "Oklahoma",
    "30": "USC",
    "87": "Notre Dame",
    "61": "Georgia",
}

# Wider list used in the first backtest (core 8 + 9 more traditional powers).
ALL17 = {
    **CORE8,
    "99": "LSU",
    "57": "Florida",
    "213": "Penn State",
    "158": "Nebraska",
    "2633": "Tennessee",
    "2": "Auburn",
    "228": "Clemson",
    "52": "Florida State",
    "2390": "Miami",
}

PRESETS = {"core8": CORE8, "all17": ALL17}


def resolve_teams(spec: str) -> dict:
    """'core8' | 'all17' | comma-separated ESPN team ids / names (e.g. '333,194' or 'Alabama,Georgia')."""
    key = spec.strip().lower()
    if key in PRESETS:
        return dict(PRESETS[key])
    out = {}
    by_name = {v.lower(): k for k, v in ALL17.items()}
    for tok in spec.split(","):
        tok = tok.strip()
        if not tok:
            continue
        if tok in ALL17:
            out[tok] = ALL17[tok]
        elif tok.lower() in by_name:
            tid = by_name[tok.lower()]
            out[tid] = ALL17[tid]
        elif tok.isdigit():
            out[tok] = tok  # unknown id: allowed, labelled by id
        else:
            raise ValueError(f"unknown team {tok!r}; use ids, a name from the 17-team list, or core8/all17")
    if not out:
        raise ValueError("empty team set")
    return out
