import json
import statistics
import urllib.parse
import urllib.request
from datetime import datetime, timezone

BASE = "https://poe.ninja/poe2/api"
HEAD = {"User-Agent": "poe2-atlas-trees price updater (github.com/LuaXII/poe2-atlas-trees)"}


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=HEAD), timeout=30) as r:
        return json.load(r)


def overview(league, kind):
    data = get(BASE + "/economy/exchange/current/overview?league=" + urllib.parse.quote_plus(league) + "&type=" + kind)
    names = {i["id"]: i["name"] for i in data["items"]}
    prices = {names[l["id"]]: l["primaryValue"] for l in data["lines"] if l["id"] in names and l.get("primaryValue") is not None}
    return data, prices


def median(values):
    return round(statistics.median(values), 6) if values else 0


state = get(BASE + "/data/index-state")
league = next(l for l in state["economyLeagues"] if not l["hardcore"] and l["indexed"])["name"]
essences_data, essences = overview(league, "Essences")
_, currency = overview(league, "Currency")
_, abyss = overview(league, "Abyss")
_, omens = overview(league, "Ritual")
_, lineage = overview(league, "LineageSupportGems")
eyes = [v for k, v in abyss.items() if k.endswith("Gaze")]

# Every exchange group the income panels use: name -> [price in Divine, trade volume in Divine]
GROUPS = ["Currency", "Fragments", "Abyss", "Essences", "SoulCores", "Idols", "Runes", "Ritual",
          "Expedition", "Delirium", "Breach", "LineageSupportGems", "UncutGems"]
items = {}
for kind in GROUPS:
    data = get(BASE + "/economy/exchange/current/overview?league=" + urllib.parse.quote_plus(league) + "&type=" + kind)
    names = {i["id"]: i["name"] for i in data["items"]}
    items[kind] = {names[l["id"]]: [l["primaryValue"], round(l.get("volumePrimaryValue") or 0, 2)]
                   for l in data["lines"] if l["id"] in names and l.get("primaryValue") is not None}
out = {
    "t": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    "league": league,
    "ex": essences_data["core"]["rates"]["exalted"],
    "p": dict(sorted((k, v) for k, v in essences.items() if k.startswith(("Greater ", "Perfect ")))),
    "c": {k: currency[k] for k in ("Chaos Orb", "Exalted Orb", "Regal Orb", "Orb of Alchemy") if k in currency},
    "g": {"Abyssal Eyes": median(eyes), "Omens": median(list(omens.values())), "Lineage Supports": median(list(lineage.values()))},
    "n": {"Abyssal Eyes": len(eyes), "Omens": len(omens), "Lineage Supports": len(lineage)},
    "i": items,
}
with open("prices.json", "w") as f:
    json.dump(out, f, separators=(",", ":"))
print(league, len(out["p"]), "essences", len(out["c"]), "currencies")
