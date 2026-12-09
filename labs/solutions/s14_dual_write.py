"""Ch. 14, Exercise 3: reconcile credit notes written to the new store and to the legacy table."""
def reconcile_copies(new: list[dict], legacy: list[dict]) -> dict[str, list[str]]:
    a = {r["number"]: r["total"] for r in new}
    b = {r["number"]: r["total"] for r in legacy}
    return {"missing in legacy": sorted(a.keys() - b.keys()), "missing in new": sorted(b.keys() - a.keys()),
            "different": sorted(n for n in a.keys() & b.keys() if a[n] != b[n])}
