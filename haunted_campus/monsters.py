"""Monster canon: single source of truth. name, emoji, colour."""
MONSTERS = {
    "frankenstein": ("Frankenstein", "⚡", "#7dd3fc"),
    "gremlin": ("Gremlin", "👾", "#86efac"),
    "mummy": ("Mummy", "🩹", "#e7c9a5"),
    "dracula": ("Dracula", "🦇", "#f87171"),
    "kraken": ("Kraken", "🐙", "#5eead4"),
    "zombie": ("Zombie", "🧟", "#bef264"),
    "ghost": ("Ghost", "👻", "#c4b5fd"),  # mixed zones, no dominant family
    "chimera": ("Chimera", "🐉", "#fbbf24"),
}
CATEGORIES = {  # incident category -> monster family
    "electricity": "frankenstein", "wifi": "gremlin", "equipment": "gremlin",
    "structure": "mummy", "plumbing": "kraken", "lighting": "dracula",
    "security": "dracula", "cleanliness": "zombie", "mixed": "ghost",
    "unclassified": "chimera",
}

DARK = "#1d1630"
ICONS = {  # original vector monsters in a 32x32 box centred on 0,0 ({c} body colour, {d} dark detail)
    "frankenstein": '<rect x="-9" y="-12" width="18" height="23" rx="3" fill="{c}"/><rect x="-9" y="-12" width="18" height="6" rx="2" fill="{d}"/><path d="M-6-1h4M2-1h4" stroke="{d}" stroke-width="2.4"/><path d="M-6 6h12M-4 4v4M0 4v4M4 4v4" stroke="{d}" stroke-width="1.3"/><path d="M5-6l-3 3 4 2-3 3" stroke="{d}" stroke-width="1.4" fill="none"/>',
    "gremlin": '<path d="M-7-3L-16-11L-5-8ZM7-3L16-11L5-8Z" fill="{c}"/><circle cx="0" cy="1" r="9" fill="{c}"/><path d="M-6-3l4 2M6-3l-4 2" stroke="{d}" stroke-width="2"/><path d="M-5 5l2 2 2-2 2 2 2-2 2 2" stroke="{d}" stroke-width="1.4" fill="none"/>',
    "mummy": '<rect x="-9" y="-11" width="18" height="22" rx="8" fill="{c}"/><path d="M-9-6h18M-8 4h16M-6 9h12" stroke="{d}" stroke-width="1.4"/><rect x="-7" y="-3" width="14" height="5" fill="{d}"/><circle cx="-3.5" cy="-0.5" r="1.6" fill="#fff"/><circle cx="3.5" cy="-0.5" r="1.6" fill="#fff"/>',
    "dracula": '<path d="M-15 14L-8 3L0 9L8 3L15 14Z" fill="#b91c3c"/><circle cx="0" cy="-2" r="8" fill="{c}"/><path d="M-8-4Q-8-13 0-12Q8-13 8-4L0-8Z" fill="{d}"/><circle cx="-3" cy="-2" r="1.3" fill="{d}"/><circle cx="3" cy="-2" r="1.3" fill="{d}"/><path d="M-3 3l1.5 4 1.5-4ZM1.5 3l1.5 4 1.5-4Z" fill="#fff"/>',
    "kraken": '<path d="M-10 1A10 10 0 0 1 10 1Z" fill="{c}"/><path d="M-8 1q-3 7 1 9M-3 1q-1 8 2 11M3 1q1 8-2 11M8 1q3 7-1 9" stroke="{c}" stroke-width="2.6" fill="none" stroke-linecap="round"/><circle cx="-3.5" cy="-3" r="2" fill="#fff"/><circle cx="3.5" cy="-3" r="2" fill="#fff"/><circle cx="-3.5" cy="-3" r=".9" fill="{d}"/><circle cx="3.5" cy="-3" r=".9" fill="{d}"/>',
    "zombie": '<rect x="-9" y="-11" width="18" height="22" rx="5" fill="{c}"/><circle cx="-3.5" cy="-3" r="3" fill="#fff"/><circle cx="-3.5" cy="-3" r="1.2" fill="{d}"/><path d="M2-6l5 5M7-6l-5 5" stroke="{d}" stroke-width="1.6"/><path d="M-6 5l2-2 2 2 2-2 2 2 2-2 2 2" stroke="{d}" stroke-width="1.4" fill="none"/>',
    "ghost": '<path d="M-9 12V-2a9 9 0 0 1 18 0V12l-3-3-3 3-3-3-3 3-3-3Z" fill="{c}"/><ellipse cx="-3.2" cy="-3" rx="1.8" ry="2.6" fill="{d}"/><ellipse cx="3.2" cy="-3" rx="1.8" ry="2.6" fill="{d}"/><ellipse cx="0" cy="3" rx="2" ry="2.4" fill="{d}"/>',
    "chimera": '<path d="M-9 5L-9-3M0 5V-5M9 5L9-3" stroke="{c}" stroke-width="4" stroke-linecap="round"/><circle cx="-9" cy="-7" r="4" fill="{c}"/><circle cx="0" cy="-9" r="4" fill="{c}"/><circle cx="9" cy="-7" r="4" fill="{c}"/><path d="M-11-8l-3-4 5 1M-2-10l-2-5 5 3M11-8l3-4-5 1M-7 3Q0-1 7 3L11 7 7 12H-7L-11 7Z" fill="{c}"/><path d="M-5 3L-9 0-7 7M5 3L9 0 7 7M-6 12v3M6 12v3M7 5q9-2 8-7" stroke="{d}" stroke-width="1.5" fill="none" stroke-linecap="round"/><circle cx="-10" cy="-7" r="1" fill="{d}"/><circle cx="0" cy="-9" r="1" fill="{d}"/><circle cx="8" cy="-7" r="1" fill="{d}"/>',
}

def icon_inner(key):
    return ICONS[key].format(c=MONSTERS[key][2], d=DARK)

def icon_svg(key, size=20):
    return (f'<svg class="mi" viewBox="-16 -16 32 32" width="{size}" height="{size}" role="img" '
            f'aria-label="{MONSTERS[key][0]}">{icon_inner(key)}</svg>')


def visual_scale(count, average_severity, ceiling=1.75):
    """Visual size from incident volume and severity (gravity 1–3)."""
    count = max(0, int(count))
    severity = min(3.0, max(1.0, float(average_severity)))
    return round(min(ceiling, 0.66 + min(count, 8) * 0.085 + (severity - 1) * 0.19), 2)

