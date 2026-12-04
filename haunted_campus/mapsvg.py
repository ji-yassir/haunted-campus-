"""Responsive top-down SVG campus map based on the supplied INPT sketch."""
from collections import defaultdict
from html import escape
from math import sqrt
from urllib.parse import quote, urlencode

from campus import (BUILDINGS, CAMPUS_X_MAX, CAMPUS_Y_MAX, LANDMARKS, SVG_HEIGHT, SVG_WIDTH, SVG_X0, SVG_Y0,
                    SVG_SCALE_X, SVG_SCALE_Y, to_svg, to_xy)
from monsters import CATEGORIES, MONSTERS, icon_inner, visual_scale as monster_visual_scale


def _map_point(x, y):
    """Convert a schematic campus point into SVG coordinates."""
    px, py = to_svg(x, y)
    return f"{px:.1f},{py:.1f}"


def _map_path(points, close=False):
    """Build an SVG path from schematic campus coordinates."""
    coords = [_map_point(x, y) for x, y in points]
    if not coords:
        return ""
    return "M" + " L".join(coords) + (" Z" if close else "")


def _building_activity(incidents, building_summaries):
    if building_summaries is not None:
        return building_summaries
    grouped = defaultdict(list)
    for incident in incidents:
        if incident.get("status") != "resolved":
            grouped[incident.get("building", "")].append(incident)
    result = {}
    for name, items in grouped.items():
        families = defaultdict(list)
        for incident in items:
            families[CATEGORIES[incident["category"]]].append(incident)
        result[name] = {"count": len(items), "families": families}
    return result


def cobweb_svg(corner="top-right"):
    """Render a decorative web as a small Python-generated SVG."""
    transforms = {
        "top-left": "",
        "top-right": "translate(160 0) scale(-1 1)",
        "bottom-left": "translate(0 160) scale(1 -1)",
        "bottom-right": "translate(160 160) scale(-1 -1)",
    }
    if corner not in transforms:
        raise ValueError(f"Unknown cobweb corner: {corner}")
    spokes = [f'<path d="M0 0L{x} {y}"/>' for x, y in (
        (0, 160), (40, 160), (80, 160), (120, 160), (160, 160),
        (160, 120), (160, 80), (160, 40), (160, 0),
    )]
    arcs = [
        f'<path d="M0 {radius} Q{radius * .12:.1f} {radius * .12:.1f} {radius} 0"/>'
        for radius in (24, 48, 72, 96, 120, 144, 160)
    ]
    return (
        f'<svg class="cobweb-decoration cobweb-{corner}" viewBox="0 0 160 160" '
        f'aria-hidden="true" focusable="false" xmlns="http://www.w3.org/2000/svg">'
        f'<g transform="{transforms[corner]}" fill="none" stroke="#d3b3db" '
        f'stroke-width="1.15" stroke-opacity=".72">{"".join(spokes + arcs)}</g>'
        '<path d="M66 17v16" stroke="#d3b3db" stroke-width="1.2"/>'
        '<circle cx="66" cy="37" r="4.3" fill="#d3b3db"/>'
        '<circle cx="64.5" cy="36" r=".8" fill="#211426"/>'
        '<circle cx="67.5" cy="36" r=".8" fill="#211426"/>'
        '<path d="M63 40l-4 4m5-3-3 5m5-5 3 5m-2-6 4 4" fill="none" '
        'stroke="#d3b3db" stroke-width="1.1" stroke-linecap="round"/>'
        '</svg>'
    )


def render(incidents, zones, keep=None, building=None, building_summaries=None, pin=None):
    """Render the map and its interactions entirely on the server.

    Empty map cells are ordinary SVG links. Selecting one sends its campus
    coordinates to Flask, which redraws the map with a report pin. This keeps
    the map usable without browser-side JavaScript.
    """
    activity = _building_activity(incidents, building_summaries)
    out = [
        f'<svg viewBox="0 0 {SVG_WIDTH} {SVG_HEIGHT}" role="group" aria-label="Interactive haunted INPT campus map with isolated Bâtiment C beyond the Rift" '
        f'data-x0="{SVG_X0}" data-y0="{SVG_Y0}" data-scale-x="{SVG_SCALE_X}" data-scale-y="{SVG_SCALE_Y}" xmlns="http://www.w3.org/2000/svg">',
        '<defs>',
        '<linearGradient id="campusFloor" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#302541"/><stop offset=".48" stop-color="#21182e"/><stop offset="1" stop-color="#100d19"/></linearGradient>',
        '<linearGradient id="roofLight" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#7b668d"/><stop offset=".55" stop-color="#59466b"/><stop offset="1" stop-color="#392f49"/></linearGradient>',
        '<linearGradient id="wallLeft" x1="0" y1="0" x2="0" y2="1"><stop stop-color="#3d304d"/><stop offset="1" stop-color="#241d32"/></linearGradient>',
        '<linearGradient id="wallRight" x1="0" y1="0" x2="0" y2="1"><stop stop-color="#2f263e"/><stop offset="1" stop-color="#191522"/></linearGradient>',
        '<radialGradient id="hauntHaze"><stop stop-color="#b34279" stop-opacity=".30"/><stop offset="1" stop-color="#6b2d70" stop-opacity="0"/></radialGradient>',
        '<radialGradient id="monsterShade"><stop stop-color="#080611" stop-opacity=".92"/><stop offset=".48" stop-color="#0b0813" stop-opacity=".62"/><stop offset="1" stop-color="#0b0813" stop-opacity="0"/></radialGradient>',
        '<linearGradient id="riftInk" x1="0" y1="0" x2="1" y2="0"><stop stop-color="#210f2d"/><stop offset=".5" stop-color="#090711"/><stop offset="1" stop-color="#411332"/></linearGradient>',
        '<pattern id="campusGrid" width="34" height="34" patternUnits="userSpaceOnUse"><path d="M34 0H0V34" fill="none" stroke="#8d78a9" stroke-width=".65" opacity=".12"/></pattern>',
        '<filter id="softGlow" x="-80%" y="-80%" width="260%" height="260%"><feGaussianBlur stdDeviation="5" result="blur"/><feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge></filter>',
        '<filter id="wideGlow" x="-120%" y="-120%" width="340%" height="340%"><feGaussianBlur stdDeviation="13"/></filter>',
        '<style>.building{cursor:pointer}.building-shadow{fill:#090711;opacity:.66}.building-shell{fill:#453653;stroke:#9881a8;stroke-width:2.2}.building.quiet .building-shell{fill:#342b43;stroke:#706080}.building.has-activity .building-shell{fill:#58415c;stroke:#c19a6d}.building.selected .building-shell{fill:#755a7e;stroke:#f1c27b;stroke-width:3}.building-roofline{stroke:#c7b2d2;stroke-width:2;opacity:.35}.building-door{fill:#17111f;stroke:#a48ab0;stroke-width:1.2}.building text.building-name{fill:#fff0dc;font-size:14px;font-weight:800;text-anchor:middle;paint-order:stroke;stroke:#21182c;stroke-width:1.2px;stroke-linejoin:round}.building text.building-count{fill:#e3d5ec;font-size:10px;text-anchor:middle;stroke:none}.building.isolated-wing .building-shell{fill:#302031;stroke:#df719e;stroke-width:3;stroke-dasharray:7 3}.building.isolated-wing:hover .building-shell,.building.isolated-wing.selected .building-shell{fill:#573044;stroke:#ffd0a3;filter:url(#softGlow)}.map-area-label{fill:#d5bf9a;font-size:15px;font-weight:800;letter-spacing:3px;opacity:.78}.map-label{fill:#d6c6e8;font-size:15px;font-weight:800}.map-north{text-anchor:middle}.map-tree{opacity:.88;pointer-events:none}.haunt-zone{cursor:pointer}.map-monster{cursor:pointer;animation:burst .58s cubic-bezier(.15,.85,.25,1.3) both}.monster-count{fill:#fff;font-size:10px;font-weight:900;text-anchor:middle}.monster-overflow{fill:#f2d6a3;font-size:11px;font-weight:800;text-anchor:middle}.incident-dot{cursor:pointer}.dim{opacity:.12}.terrain-line{fill:none;stroke:#a785b9;stroke-width=1.5;opacity:.13}.haunt-mist{fill:url(#hauntHaze);filter:url(#wideGlow);pointer-events:none}.causeway{fill:none;stroke-linecap:round;stroke-linejoin:round}.causeway-shadow{stroke:#090711;stroke-width=32;opacity:.78}.causeway-stone{stroke:#716080;stroke-width=22}.causeway-edge{stroke:#d0ae83;stroke-width=2.2;stroke-dasharray:8 9;opacity:.82}.rift-label{fill:#f19ac2;font-size:11px;font-weight:900;letter-spacing:3px;text-anchor:middle}.wing-label{fill:#ffb4c8;font-size:12px;font-weight:900;letter-spacing:3px;text-anchor:middle}.danger-mark{fill:#ffb7a5;font-size:17px;font-weight:900;text-anchor:middle}.map-flare{fill:#a9e1c8;filter:url(#softGlow)}.map-rune{fill:#bd8bc9;font-size:12px;opacity:.6;font-family:serif}.incident-dot{cursor:pointer}@keyframes burst{0%{opacity:0;transform:translateY(30px) scale(.18)}65%{opacity:1;transform:translateY(-5px) scale(1.12)}100%{opacity:1;transform:translateY(0) scale(1)}}</style>',
        '</defs>',
        f'<rect x="10" y="10" width="{SVG_WIDTH-20}" height="{SVG_HEIGHT-20}" rx="28" fill="url(#campusFloor)" stroke="#765b83" stroke-width="2.5"/>',
        f'<rect x="10" y="10" width="{SVG_WIDTH-20}" height="{SVG_HEIGHT-20}" rx="28" fill="url(#campusGrid)"/>',
        f'<text class="map-label map-north" x="{SVG_WIDTH-90}" y="62">N</text><path d="M{SVG_WIDTH-90} 70v24m-7-15 7-9 7 9" fill="none" stroke="#d6c6e8" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>',
        '<text class="map-area-label" x="90" y="42">INPT · CAMPUS PLAN</text>',
    ]

    # Eerie terrain: topographic traces, fog banks and a broken path network.
    out.extend([
        f'<path class="terrain-line" d="{_map_path([(20,70),(65,48),(108,62),(150,42),(207,55),(260,38),(310,62)])}"/>',
        f'<path class="terrain-line" d="{_map_path([(8,330),(40,315),(86,326),(130,305),(178,321),(225,303),(292,326)])}"/>',
        f'<path class="terrain-line" d="{_map_path([(24,390),(72,374),(118,390),(165,370),(220,390),(300,370)])}"/>',
        f'<ellipse class="haunt-mist" cx="{to_svg(330,110)[0]:.1f}" cy="{to_svg(330,110)[1]:.1f}" rx="250" ry="105"/>',
        f'<ellipse class="haunt-mist" cx="{to_svg(125,310)[0]:.1f}" cy="{to_svg(125,310)[1]:.1f}" rx="260" ry="95"/>',
        # Winding footpaths are decorative only; report pins still use the grid below.
        f'<path d="{_map_path([(160,38),(164,95),(191,145),(165,190),(172,244),(155,302),(168,360),(174,423)])}" fill="none" stroke="#a28a9b" stroke-width="16" stroke-opacity=".10" stroke-linecap="round"/>',
        f'<path d="{_map_path([(160,38),(164,95),(191,145),(165,190),(172,244),(155,302),(168,360),(174,423)])}" fill="none" stroke="#d4b78c" stroke-width="1.5" stroke-opacity=".28" stroke-dasharray="5 13" stroke-linecap="round"/>',
    ])

    # Bâtiment C is deliberately marooned in a separate quarantine yard.
    island = [(449,207),(475,190),(526,197),(548,225),(548,291),(526,326),(470,333),(440,305),(434,247)]
    out.extend([
        f'<path d="{_map_path(island, close=True)}" fill="#130f1c" stroke="#8d3b70" stroke-width="17" stroke-opacity=".20" filter="url(#wideGlow)"/>',
        f'<path d="{_map_path(island, close=True)}" fill="#211624" stroke="#bd5c8e" stroke-width="3" stroke-dasharray="11 8"/>',
        f'<path d="{_map_path([(455,214),(479,201),(522,207),(538,230),(539,286),(519,315),(475,321),(450,299),(444,249)], close=True)}" fill="none" stroke="#6c426f" stroke-width="2" stroke-dasharray="3 9" opacity=".9"/>',
        # A rift separates the forgotten wing from the rest of the campus.
        f'<path d="{_map_path([(433,178),(420,205),(435,226),(420,248),(434,265)])}" class="causeway" stroke="#8f286a" stroke-width="20" opacity=".28" filter="url(#wideGlow)"/>',
        f'<path d="{_map_path([(433,178),(420,205),(435,226),(420,248),(434,265)])}" class="causeway" stroke="url(#riftInk)" stroke-width="14"/>',
        f'<path d="{_map_path([(433,178),(420,205),(435,226),(420,248),(434,265)])}" fill="none" stroke="#d84f9c" stroke-width="2.5" stroke-dasharray="3 7"/>',
        f'<path d="{_map_path([(434,294),(419,316),(435,336),(421,359),(435,382)])}" class="causeway" stroke="#8f286a" stroke-width="20" opacity=".28" filter="url(#wideGlow)"/>',
        f'<path d="{_map_path([(434,294),(419,316),(435,336),(421,359),(435,382)])}" class="causeway" stroke="url(#riftInk)" stroke-width="14"/>',
        f'<path d="{_map_path([(434,294),(419,316),(435,336),(421,359),(435,382)])}" fill="none" stroke="#d84f9c" stroke-width="2.5" stroke-dasharray="3 7"/>',
        # Narrow causeway crosses the gap and the rift; the detached building is beyond it.
        f'<path d="{_map_path([(296,272),(330,269),(365,274),(400,270),(455,270)])}" class="causeway causeway-shadow"/>',
        f'<path d="{_map_path([(296,272),(330,269),(365,274),(400,270),(455,270)])}" class="causeway causeway-stone"/>',
        f'<path d="{_map_path([(296,272),(330,269),(365,274),(400,270),(455,270)])}" class="causeway causeway-edge"/>',
        f'<text class="rift-label" x="{to_svg(424,190)[0]:.1f}" y="{to_svg(424,190)[1]:.1f}">THE RIFT</text>',
        f'<text class="wing-label" x="{to_svg(493,220)[0]:.1f}" y="{to_svg(493,220)[1]:.1f}">FORGOTTEN WING</text>',
        f'<text class="danger-mark" x="{to_svg(449,286)[0]:.1f}" y="{to_svg(449,286)[1]:.1f}">⚠</text>',
        f'<text class="map-rune" x="{to_svg(516,307)[0]:.1f}" y="{to_svg(516,307)[1]:.1f}">ᚷ ᛟ ᚦ</text>',
    ])

    # Strange lights and dead trees frame the isolated area without covering the building.
    for fx, fy, radius in [(448,225,4),(535,237,5),(454,307,3),(533,306,4),(470,190,3),(524,326,3)]:
        fpx, fpy = to_svg(fx, fy)
        out.append(f'<circle class="map-flare" cx="{fpx:.1f}" cy="{fpy:.1f}" r="{radius}"/>')
    for tx, ty, scale in [(452,204,.9),(542,313,.85),(461,326,.7),(535,202,.7)]:
        tpx, tpy = to_svg(tx, ty)
        out.append(f'<g class="map-tree" transform="translate({tpx:.1f} {tpy:.1f}) scale({scale})"><path d="M0 14V-7M0 0L-9 -9M0 -3L8 -13M0 4L10 -2M0 2L-8 -2" stroke="#557466" stroke-width="4" stroke-linecap="round"/><circle cy="-10" r="5" fill="#263e37" stroke="#66866e" stroke-width="1"/></g>')

    # Server-side click-to-pin grid. Building, incident and hotspot links are
    # drawn later, so they remain clickable above these transparent cells.
    # A 10 m grid keeps the report location reasonably precise without JS.
    cell_size = 10
    for gy in range(0, int(CAMPUS_Y_MAX), cell_size):
        for gx in range(0, int(CAMPUS_X_MAX), cell_size):
            cx = min(gx + cell_size / 2, CAMPUS_X_MAX)
            cy = min(gy + cell_size / 2, CAMPUS_Y_MAX)
            px, py = to_svg(gx, gy)
            pw = min(cell_size, CAMPUS_X_MAX - gx) * SVG_SCALE_X
            ph = min(cell_size, CAMPUS_Y_MAX - gy) * SVG_SCALE_Y
            query = {"pin_x": f"{cx:.1f}", "pin_y": f"{cy:.1f}"}
            if building:
                query["b"] = building
            query["report"] = "1"
            href = escape("/?" + urlencode(query), quote=True)

            out.append(
              f'<a class="map-pin-cell" href="{href}#report-form" '
              f'aria-label="Pin incident near campus coordinates {cx:.0f}, {cy:.0f}">'
              f'<title>Choose this map area · X {cx:.0f} m, Y {cy:.0f} m</title>'
              f'<rect x="{px:.1f}" y="{py:.1f}" width="{pw:.1f}" height="{ph:.1f}" '
              f'fill="transparent" stroke="none" pointer-events="all"/></a>'
            )

    # More active reports at a location cast a stronger patch of shadow.
    max_density = max(
        (activity.get(name, {}).get("count", 0) for name, *_ in BUILDINGS),
        default=0,
    )
    for name, x, y, width, depth, _ in BUILDINGS:
        count = activity.get(name, {}).get("count", 0)
        if count < 2:
            continue
        density = count / max_density
        cx, cy = to_svg(x + width / 2, y + depth / 2)
        rx = max(58, width * SVG_SCALE_X * .95) * (.9 + density * .2)
        ry = max(45, depth * SVG_SCALE_Y * 1.45) * (.9 + density * .2)
        opacity = .12 + density * .56
        out.append(
            f'<ellipse class="monster-density-shade" data-building="{escape(name, quote=True)}" '
            f'data-active-count="{count}" cx="{cx:.1f}" cy="{cy:.1f}" rx="{rx:.1f}" ry="{ry:.1f}" '
            f'fill="url(#monsterShade)" opacity="{opacity:.2f}" pointer-events="none"/>'
        )

    # DBSCAN circles are rendered beneath the building markers.
    for index, zone in enumerate(zones):
        cx_m, cy_m = to_xy(zone["lat"], zone["lon"])
        cx, cy = to_svg(cx_m, cy_m)
        monster_name, _, color = MONSTERS[zone["monster"]]
        radius = min(95, 25 + 8 * sqrt(zone["count"]))
        dim = " dim" if keep is not None and not keep.intersection(zone["ids"]) else ""
        out.append(
            f'<a href="/?z={index}" class="haunt-zone{dim}" aria-label="{escape(monster_name)} zone with {zone["count"]} incidents">'
            f'<title>{escape(monster_name)} zone · {zone["count"]} incidents · priority {zone["score"]}</title>'
            f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{radius:.1f}" fill="{color}" fill-opacity=".10" stroke="{color}" stroke-width="2" stroke-dasharray="8 7"/>'
            f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{radius*.58:.1f}" fill="{color}" fill-opacity=".07"/>'
            '</a>'
        )

    # Individual unresolved reports are small, clickable points; resolved cases stay in the database, not the live map.
    for incident in incidents:
        if incident.get("status") == "resolved":
            continue
        xm, ym = to_xy(incident["lat"], incident["lon"])
        cx, cy = to_svg(xm, ym)
        dim = " dim" if keep is not None and incident["id"] not in keep else ""
        color = MONSTERS[CATEGORIES[incident["category"]]][2]
        r = 2.4 + incident["severity"] * .55
        out.append(
            f'<a href="/incident/{incident["id"]}" class="incident-dot{dim}" aria-label="Open incident: {escape(incident["title"])}">'
            f'<title>{escape(incident["title"])} · severity {incident["severity"]}/3</title>'
            f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r+3:.1f}" fill="{color}" opacity=".10"/>'
            f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="{color}" stroke="#120d1b" stroke-width="1.2"/>'
            '</a>'
        )

    # Disturbed courtyards and old trees add texture between the buildings.
    for tx, ty, scale in [(88,80,.9),(245,105,1.1),(285,145,.8),(120,190,.95),(235,315,1.0),(305,345,.9),(35,330,.8),(330,90,.75),(355,350,.85),(395,215,.75)]:
        tpx, tpy = to_svg(tx, ty)
        out.append(f'<g class="map-tree" transform="translate({tpx:.1f} {tpy:.1f}) scale({scale})"><circle r="12" fill="#203e36" stroke="#4f806d" stroke-width="2"/><circle cx="-3" cy="-4" r="3" fill="#83aa83" opacity=".55"/><path d="M0 10v7" stroke="#6f5543" stroke-width="3"/></g>')

    # Buildings are elevated blocks with offset roofs and visible wall faces.
    for name, x, y, width, depth, height in BUILDINGS:
        px, py = to_svg(x, y)
        pw, ph = width * SVG_SCALE_X, depth * SVG_SCALE_Y
        info = activity.get(name, {})
        count = info.get("count", 0)
        selected = " selected" if name == building else ""
        active_class = " has-activity" if count else " quiet"
        isolated_class = " isolated-wing" if name == "Bâtiment C (BC)" else ""
        safe_name = escape(name)
        href = quote(name, safe="")
        extrusion = min(38.0, max(20.0, height * 2.8))
        roof_x, roof_y = px - extrusion * .38, py - extrusion * .62

        out.append(
            f'<a href="/?b={href}&amp;report=1#report-form" class="building{selected}{active_class}{isolated_class}" aria-label="Report an incident at {safe_name}; {count} active incidents">'
            f'<title>{safe_name} · {count} active incidents. Click to report an incident here.</title>'
            f'<ellipse class="building-shadow" cx="{px+pw*.54:.1f}" cy="{py+ph*.70:.1f}" rx="{pw*.54:.1f}" ry="{ph*.58:.1f}" fill="#08060d" fill-opacity=".72" filter="url(#wideGlow)"/> '
            f'<path d="M{px:.1f} {py:.1f}L{roof_x:.1f} {roof_y:.1f}L{roof_x+pw:.1f} {roof_y:.1f}L{px+pw:.1f} {py:.1f}Z" fill="url(#wallLeft)" stroke="#2a2137" stroke-width="1.4"/> '
            f'<path d="M{px+pw:.1f} {py:.1f}L{roof_x+pw:.1f} {roof_y:.1f}L{roof_x+pw:.1f} {roof_y+ph:.1f}L{px+pw:.1f} {py+ph:.1f}Z" fill="url(#wallRight)" stroke="#17121f" stroke-width="1.4"/> '
            f'<rect class="building-roof" x="{roof_x:.1f}" y="{roof_y:.1f}" width="{pw:.1f}" height="{ph:.1f}" rx="12" fill="url(#roofLight)" stroke="#a88db7" stroke-width="2"/> '
            f'<path d="M{roof_x+13:.1f} {roof_y+14:.1f}H{roof_x+pw-13:.1f}M{roof_x+13:.1f} {roof_y+ph-13:.1f}H{roof_x+pw-13:.1f}" class="building-roofline" fill="none"/> '
            f'<rect x="{roof_x+pw*.18:.1f}" y="{roof_y+ph*.18:.1f}" width="{pw*.14:.1f}" height="{ph*.11:.1f}" rx="3" fill="#dac48e" fill-opacity=".32" stroke="#c6a968" stroke-width="1"/> '
            f'<rect x="{roof_x+pw*.68:.1f}" y="{roof_y+ph*.18:.1f}" width="{pw*.14:.1f}" height="{ph*.11:.1f}" rx="3" fill="#dac48e" fill-opacity=".32" stroke="#c6a968" stroke-width="1"/> '
            f'<rect class="building-door" x="{px+pw/2-9:.1f}" y="{py+ph-20:.1f}" width="18" height="20" rx="4"/> '
            f'<text class="building-name" x="{px+pw/2:.1f}" y="{py+ph-29:.1f}">{safe_name}</text> '
            f'<text class="building-count" x="{px+pw/2:.1f}" y="{py+ph-13:.1f}">{count} active {"incident" if count == 1 else "incidents"}</text>'
            '</a>'
        )

        if name == "Amphis 1-3":
            for divider_x in (px + pw / 3, px + 2 * pw / 3):
                out.append(f'<path d="M{divider_x:.1f} {py+10:.1f}V{py+ph-10:.1f}" stroke="#bba7c8" stroke-width="2" stroke-dasharray="5 5" opacity=".7" pointer-events="none"/>')
            for hall_index in range(3):
                hall_x = px + pw * (hall_index + .5) / 3
                out.append(f'<text x="{hall_x:.1f}" y="{py+19:.1f}" fill="#d9c9e4" font-size="10" text-anchor="middle" pointer-events="none">AMPHI {hall_index+1}</text>')

        if count and name != building:
            family_groups = list(info.get("families", {}).items())
            family_groups.sort(key=lambda pair: (-len(pair[1]), -sum(i["severity"] for i in pair[1]) / max(1, len(pair[1]))))
            for monster_index, (monster, items) in enumerate(family_groups[:3]):
                number = len(items)
                avg_severity = sum(item["severity"] for item in items) / number
                visual_scale = monster_visual_scale(number, avg_severity, ceiling=1.28)
                mx = px + pw * (.12 + (monster_index % 3) * .38)
                my = py - 12 + (monster_index % 2) * (ph + 24)
                color = MONSTERS[monster][2]
                out.append(
                    f'<a href="/?b={href}" class="map-monster roaming" style="--monster-color:{color}" aria-label="{MONSTERS[monster][0]} roaming around {safe_name}: {number} incidents, average severity {avg_severity:.1f} of 3">'
                    f'<title>{MONSTERS[monster][0]} at {safe_name} · {number} incidents · severity {avg_severity:.1f}/3</title>'
                    f'<circle cx="{mx:.1f}" cy="{my:.1f}" r="{12*visual_scale:.1f}" fill="{color}" fill-opacity=".12" stroke="{color}" stroke-opacity=".72" stroke-width="1.5" filter="url(#softGlow)"/> '
                    f'<g transform="translate({mx:.1f} {my:.1f}) scale({visual_scale:.2f})">{icon_inner(monster)}</g> '
                    f'<circle cx="{mx+10:.1f}" cy="{my-10:.1f}" r="7" fill="#171323" stroke="{color}" stroke-width="1.2"/> '
                    f'<text class="monster-count" x="{mx+10:.1f}" y="{my-7:.1f}" style="font-size:8px">{number}</text>'
                    '</a>'
                )

        if name == building:
            family_groups = list(info.get("families", {}).items())
            family_groups.sort(key=lambda pair: (-len(pair[1]), -sum(i["severity"] for i in pair[1]) / max(1, len(pair[1]))))
            show = family_groups[:3]
            center_x = px + pw / 2
            gap = 38
            start_x = center_x - (len(show) - 1) * gap / 2
            for index, (monster, items) in enumerate(show):
                number = len(items)
                avg_severity = sum(item["severity"] for item in items) / number
                visual_scale = monster_visual_scale(number, avg_severity, ceiling=1.45)
                mx = start_x + index * gap
                my = py + 24
                color = MONSTERS[monster][2]
                opacity = .48 + .16 * avg_severity
                out.append(
                    f'<a href="/?b={href}" class="map-monster pop-in" style="--monster-color:{color}" aria-label="{MONSTERS[monster][0]}: {number} incidents, average severity {avg_severity:.1f} of 3">'
                    f'<title>{MONSTERS[monster][0]} · {number} incidents · average severity {avg_severity:.1f}/3</title>'
                    f'<circle cx="{mx:.1f}" cy="{my:.1f}" r="{18*visual_scale:.1f}" fill="{color}" fill-opacity=".13" stroke="{color}" stroke-opacity="{opacity:.2f}" stroke-width="2" filter="url(#softGlow)"/> '
                    f'<g transform="translate({mx:.1f} {my:.1f}) scale({visual_scale:.2f})">{icon_inner(monster)}</g> '
                    f'<circle cx="{mx+13:.1f}" cy="{my-13:.1f}" r="9" fill="#171323" stroke="{color}" stroke-width="1.5"/> '
                    f'<text class="monster-count" x="{mx+13:.1f}" y="{my-10:.1f}">{number}</text>'
                    '</a>'
                )

    if pin is not None:
        pin_x, pin_y = pin
        pin_px, pin_py = to_svg(pin_x, pin_y)
        out.append(
            f'<g class="report-map-pin" transform="translate({pin_px:.1f} {pin_py:.1f})" aria-label="Selected report location">'
            '<circle r="19" fill="#f4bf68" fill-opacity=".22" stroke="#ffe0a6" stroke-width="2"/>'
            '<circle r="6" fill="#ffe0a6" stroke="#100d19" stroke-width="2"/> '
            '<path d="M0 -25V-37" stroke="#ffe0a6" stroke-width="3" stroke-linecap="round"/>'
            '</g>'
        )

    for label, lx, ly in LANDMARKS:
        ex, ey = to_svg(lx, ly)
        out.append(f'<g class="campus-entry" aria-label="Campus {escape(label.lower())}"><path d="M{ex-48:.1f} {ey-18:.1f}h96l-12 28h-72z" fill="#8d7048" stroke="#e4c48b" stroke-width="2"/><path d="M{ex-22:.1f} {ey-10:.1f}h44" stroke="#241a2d" stroke-width="3"/><text x="{ex:.1f}" y="{ey+30:.1f}" text-anchor="middle" fill="#f4d9a7" font-size="15" font-weight="900" letter-spacing="3">{escape(label)}</text></g>')

    out.append('</svg>')
    return "".join(out)
