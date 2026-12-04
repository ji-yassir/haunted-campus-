"""Schematic INPT campus layout and geographic helpers.

Building positions follow the user's final text layout (north/up). Coordinates
are schematic campus metres, not surveyed GPS measurements.
"""
import math

BASE_LAT, BASE_LON = 33.9800, -6.8660  # local origin; not a surveyed campus pin
M_LAT = 111_320.0
M_LON = 111_320.0 * math.cos(math.radians(BASE_LAT))

# Campus drawing coordinate system. x increases right; y increases down.
CAMPUS_X_MAX, CAMPUS_Y_MAX = 550.0, 450.0

# name, x, y, width, depth, visual height
# The three amphitheatres are deliberately ONE reportable building/location.
BUILDINGS = [
    ("Training Ground (TG)", 112, 8, 106, 30, 8),
    ("Amphis 1-3", 122, 55, 88, 34, 8),
    ("Girls' Dorms", 18, 105, 58, 36, 8),
    ("Boys' Dorms 2", 10, 157, 58, 36, 8),
    ("Bâtiment D (BD)", 145, 151, 78, 42, 9),
    ("Refectory (R)", 48, 204, 56, 30, 7),
    ("Boys' Dorms 1", 42, 251, 60, 36, 8),
    # Isolated far-east wing, deliberately separated from the main campus.
    ("Bâtiment C (BC)", 484, 251, 60, 42, 9),
    # Zlafa + Library sit in the vertical gap between the Refectory and Boys' Dorm 1.
    ("Main Amphi (Zlafa)", 112, 220, 92, 48, 10),
    ("Library", 204, 220, 72, 48, 8),
    # A and B are intentionally larger than the other academic buildings.
    ("Bâtiment A (BA)", 62, 365, 96, 48, 10),
    ("Bâtiment B (BB)", 183, 365, 104, 48, 10),
]

# Non-reportable campus landmark: (label, center_x, top_y).
LANDMARKS = [("ENTRY", 166, 423)]

# Shared map transform; the SVG and click-to-pin JavaScript use these values.
SVG_WIDTH, SVG_HEIGHT = 1800, 1430
SVG_X0, SVG_Y0 = 55.0, 65.0
SVG_SCALE_X, SVG_SCALE_Y = 3.0, 2.95


def to_svg(x, y):
    return SVG_X0 + x * SVG_SCALE_X, SVG_Y0 + y * SVG_SCALE_Y


def from_svg(px, py):
    return (px - SVG_X0) / SVG_SCALE_X, (py - SVG_Y0) / SVG_SCALE_Y


def to_latlon(x, y):
    return BASE_LAT + y / M_LAT, BASE_LON + x / M_LON


def to_xy(lat, lon):
    return (lon - BASE_LON) * M_LON, (lat - BASE_LAT) * M_LAT


def haversine(a, b):
    """Distance in metres between two (latitude, longitude) points."""
    la1, lo1, la2, lo2 = map(math.radians, (*a, *b))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 2 * 6_371_000 * math.asin(math.sqrt(h))
