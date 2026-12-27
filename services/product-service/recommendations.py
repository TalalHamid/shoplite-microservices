"""Find products that go well together."""
from itertools import combinations


def similarity(first, second):
    """Score two products from 0 to 1 by shared tags and similar price."""
    tags_a, tags_b = set(first["tags"].split(",")), set(second["tags"].split(","))
    tag_score = len(tags_a & tags_b) / len(tags_a | tags_b)
    price_score = min(first["price"], second["price"]) / max(first["price"], second["price"])
    return 0.7 * tag_score + 0.3 * price_score


def base_name(product):
    """Return the name without its colour."""
    return product["name"].split(" (")[0]


def top_pairs(products, count=3):
    """Compare every pair of different products and return the best ones."""
    scored = [
        (similarity(a, b), a, b)
        for a, b in combinations(products, 2)
        if base_name(a) != base_name(b)
    ]
    scored.sort(key=lambda item: (-item[0], item[1]["id"], item[2]["id"]))
    result, seen = [], set()
    for score, a, b in scored:
        key = (base_name(a), base_name(b))
        if key not in seen:
            seen.add(key)
            result.append({"first": a["name"], "second": b["name"], "score": round(score, 2)})
        if len(result) == count:
            break
    return result
