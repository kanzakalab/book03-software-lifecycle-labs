"""Ch. 11, Exercise 3: which kept SBOMs contain an affected version of a package."""
def affected_releases(sboms: list[dict], package: str, versions: set[str]) -> list[str]:
    out = []
    for bom in sboms:
        if any(c["name"] == package and c["version"] in versions for c in bom["components"]):
            out.append(bom["metadata"]["component"]["version"])
    return sorted(out)
