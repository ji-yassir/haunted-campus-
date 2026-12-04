"""Pure-Python DBSCAN (Haversine metric) and incident priority scoring."""
from collections import Counter
from datetime import datetime
from campus import haversine
from monsters import CATEGORIES


def dbscan(points, eps_m=35, min_pts=3):
    """Return one DBSCAN label per (lat, lon); -1 means noise."""
    if eps_m <= 0 or min_pts < 1:
        raise ValueError("eps_m must be positive and min_pts must be at least one")
    n, labels, cid = len(points), [None] * len(points), 0
    # The simple O(n²) neighborhood search is intentional for the small local demo dataset.
    def near(index):
        return [j for j in range(n) if haversine(points[index], points[j]) <= eps_m]

    for i in range(n):
        if labels[i] is not None:
            continue
        neighbors = near(i)
        if len(neighbors) < min_pts:
            labels[i] = -1
            continue
        labels[i] = cid
        queue = [j for j in neighbors if j != i]
        queued = set(queue)
        while queue:
            j = queue.pop()
            if labels[j] == -1:
                labels[j] = cid  # previously marked noise is a border point
            if labels[j] is not None:
                continue
            labels[j] = cid
            neighbors_j = near(j)
            if len(neighbors_j) >= min_pts:
                for candidate in neighbors_j:
                    if candidate not in queued:
                        queue.append(candidate)
                        queued.add(candidate)
        cid += 1
    return labels


def priority(inc, now=None):
    """Explainable score: severity, age (capped), and work already in progress."""
    created = datetime.fromisoformat(inc["created"])
    age = ((now or datetime.now()) - created).days
    severity_points = inc["severity"] * 10
    age_points = min(max(age, 0), 14) * 2
    progress_adjustment = -15 if inc["status"] == "in_progress" else 0
    return severity_points + age_points + progress_adjustment


def zones(incidents, eps_m=35, min_pts=3):
    """Cluster unresolved incidents into Haunted Zones, ordered by total priority."""
    live = [i for i in incidents if i["status"] != "resolved"]
    labels = dbscan([(i["lat"], i["lon"]) for i in live], eps_m, min_pts)
    groups = {}
    for incident, label in zip(live, labels):
        if label >= 0:
            groups.setdefault(label, []).append(incident)
    result = []
    for members in groups.values():
        families = Counter(CATEGORIES[i["category"]] for i in members)
        dominant, amount = families.most_common(1)[0]
        result.append({
            "monster": dominant if amount / len(members) >= 0.5 else "ghost",
            "count": len(members),
            "score": sum(priority(i) for i in members),
            "ids": [i["id"] for i in members],
            "lat": sum(i["lat"] for i in members) / len(members),
            "lon": sum(i["lon"] for i in members) / len(members),
            "families": dict(families),
            "buildings": dict(Counter(i.get("building", "Unknown area") for i in members)),
            "urgent": sum(1 for i in members if i["severity"] == 3),
        })
    return sorted(result, key=lambda zone: (-zone["score"], -zone["count"]))
