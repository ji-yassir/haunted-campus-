import datetime as dt
import os
import re
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import store
from campus import BASE_LAT, BASE_LON, haversine, to_latlon, to_xy
from cluster import dbscan, priority, zones

try:
    from app import create_app
except ImportError:
    create_app = None


def inc(i, cat, dlat=0.0, dlon=0.0, sev=2, status="open", age=0, building="Library"):
    return dict(id=i, category=cat, lat=BASE_LAT + dlat, lon=BASE_LON + dlon, severity=sev,
                status=status, building=building,
                created=(dt.datetime.now() - dt.timedelta(days=age)).isoformat())


class Core(unittest.TestCase):
    def test_haversine(self):
        self.assertEqual(haversine((1, 1), (1, 1)), 0)
        self.assertAlmostEqual(haversine((BASE_LAT, BASE_LON), (BASE_LAT + .001, BASE_LON)),
                               111.2, delta=1)

    def test_inpt_layout_positions_and_svg_transform(self):
        from campus import BUILDINGS, CAMPUS_X_MAX, LANDMARKS, from_svg, to_svg
        locations = {item[0]: item for item in BUILDINGS}
        self.assertEqual(len(locations), 12)
        self.assertIn("Amphis 1-3", locations)  # one reportable building for all three halls
        self.assertNotIn("Amphi 3", locations)
        self.assertIn("Bâtiment C (BC)", locations)
        self.assertIn("Girls' Dorms", locations)

        # The text layout: dormitory/refectory sequence at left, then main amphitheatre.
        girls = locations["Girls' Dorms"]
        dorm_two = locations["Boys' Dorms 2"]
        refectory = locations["Refectory (R)"]
        dorm_one = locations["Boys' Dorms 1"]
        main_amphi = locations["Main Amphi (Zlafa)"]
        library = locations["Library"]
        building_c = locations["Bâtiment C (BC)"]
        building_a = locations["Bâtiment A (BA)"]
        building_b = locations["Bâtiment B (BB)"]

        self.assertLess(dorm_two[2], refectory[2])
        self.assertLess(refectory[2], dorm_one[2])
        self.assertLess(dorm_one[1], building_c[1])
        self.assertLess(main_amphi[2], building_a[2])
        self.assertLess(main_amphi[2], building_b[2])
        self.assertEqual(library[1], main_amphi[1] + main_amphi[3])  # Library attached on the right
        self.assertEqual(library[2], main_amphi[2])  # Same horizontal row
        gap_midpoint = (refectory[2] + refectory[4] + dorm_one[2]) / 2
        main_pair_center = main_amphi[2] + main_amphi[4] / 2
        self.assertAlmostEqual(main_pair_center, gap_midpoint, delta=2)
        # Bâtiment C is deliberately detached in its own far-east quarantine yard.
        self.assertGreater(building_c[1], library[1] + library[3] + 180)
        self.assertEqual(building_c[1] + building_c[3], CAMPUS_X_MAX - 6)
        self.assertGreater(building_a[3] * building_a[4], 4000)
        self.assertGreater(building_b[3] * building_b[4], 4000)
        self.assertLess(girls[1], dorm_two[1] + 10)
        self.assertEqual(LANDMARKS[0][0], "ENTRY")

        for x, y in ((0, 0), (130, 100), (CAMPUS_X_MAX, 450)):
            px, py = to_svg(x, y)
            back_x, back_y = from_svg(px, py)
            self.assertAlmostEqual(back_x, x)
            self.assertAlmostEqual(back_y, y)

    def test_dbscan_two_clusters_and_noise(self):
        points = ([(BASE_LAT + k * 1e-4, BASE_LON) for k in range(3)] +
                  [(BASE_LAT + .002 + k * 1e-4, BASE_LON) for k in range(3)] +
                  [(BASE_LAT + .01, BASE_LON)])
        labels = dbscan(points)
        self.assertEqual(len(set(labels[:3])), 1)
        self.assertEqual(len(set(labels[3:6])), 1)
        self.assertNotEqual(labels[0], labels[3])
        self.assertEqual(labels[6], -1)

    def test_dbscan_validates_parameters(self):
        with self.assertRaises(ValueError):
            dbscan([], eps_m=0)
        with self.assertRaises(ValueError):
            dbscan([], min_pts=0)

    def test_dominant_family_and_ghost(self):
        group = [inc(i, "electricity", i * 1e-4) for i in range(3)] + [inc(9, "wifi", 5e-5)]
        self.assertEqual(zones(group)[0]["monster"], "frankenstein")
        mixed = [inc(1, "electricity"), inc(2, "plumbing", 1e-4), inc(3, "security", 2e-4)]
        self.assertEqual(zones(mixed)[0]["monster"], "ghost")

    def test_resolved_never_haunts(self):
        self.assertEqual(zones([inc(i, "wifi", i * 1e-4, status="resolved") for i in range(4)]), [])

    def test_zone_reports_buildings_and_urgent_count(self):
        items = [inc(1, "wifi", sev=3), inc(2, "wifi", dlat=1e-4),
                 inc(3, "wifi", dlat=2e-4, building="Admin")]
        zone = zones(items)[0]
        self.assertEqual(zone["urgent"], 1)
        self.assertEqual(zone["buildings"], {"Library": 2, "Admin": 1})

    def test_monster_size_uses_count_and_severity(self):
        from monsters import visual_scale
        one_minor = visual_scale(1, 1)
        many_minor = visual_scale(6, 1)
        one_urgent = visual_scale(1, 3)
        self.assertGreater(many_minor, one_minor)
        self.assertGreater(one_urgent, one_minor)
        self.assertLessEqual(visual_scale(100, 3), 1.75)

    def test_map_pin_is_generated_server_side(self):
        import xml.etree.ElementTree as ET
        import mapsvg
        from campus import CAMPUS_X_MAX, CAMPUS_Y_MAX
        svg = mapsvg.render([], [], pin=(120.0, 230.0))
        self.assertIn('class="map-pin-cell"', svg)
        self.assertIn('class="report-map-pin"', svg)
        self.assertIn('FORGOTTEN WING', svg)
        self.assertIn('THE RIFT', svg)
        self.assertIn('class="building quiet isolated-wing"', svg)
        self.assertIn('causeway-edge', svg)
        self.assertIn('href="/?b=Library&amp;report=1#report-form"', svg)
        self.assertIn('Click to report an incident here.', svg)
        self.assertIn('pin_x=125.0', svg)
        self.assertLessEqual(svg.count('class="map-pin-cell"'),
                             int(CAMPUS_X_MAX / 10 + 1) * int(CAMPUS_Y_MAX / 10 + 1))
        ET.fromstring(svg)  # the generated map must remain valid XML/SVG

    def test_map_shading_increases_with_monster_density(self):
        import mapsvg
        from campus import to_latlon
        lat, lon = to_latlon(180, 170)
        items = [
            dict(id=i, title=f"Issue {i}", category="electricity", severity=2,
                 status="open", building=building, lat=lat, lon=lon)
            for building, start, end in (("Bâtiment D (BD)", 1, 7), ("Library", 7, 15))
            for i in range(start, end)
        ]
        quiet_svg = mapsvg.render([], [])
        low_svg = mapsvg.render(items[:2] + items[6:], [])
        high_svg = mapsvg.render(items, [])
        self.assertNotIn('class="monster-density-shade"', quiet_svg)
        low_opacity = float(re.search(
            r'class="monster-density-shade" data-building="Bâtiment D \(BD\)"[^>]*opacity="([^"]+)"',
            low_svg
        ).group(1))
        high_opacity = float(re.search(
            r'class="monster-density-shade" data-building="Bâtiment D \(BD\)"[^>]*opacity="([^"]+)"',
            high_svg
        ).group(1))
        self.assertGreater(high_opacity, low_opacity)

    def test_cobweb_svg_is_python_generated_and_valid(self):
        import xml.etree.ElementTree as ET
        import mapsvg
        web = mapsvg.cobweb_svg("top-right")
        self.assertIn('class="cobweb-decoration cobweb-top-right"', web)
        self.assertIn("<circle", web)
        ET.fromstring(web)

    def test_map_interactions_need_no_javascript(self):
        from pathlib import Path
        template = Path(__file__).resolve().parents[1] / "templates" / "index.html"
        self.assertNotIn("<script", template.read_text(encoding="utf-8").lower())

    def test_map_only_emits_monsters_for_selected_location(self):
        from campus import to_latlon
        import mapsvg
        lat, lon = to_latlon(180, 170)
        items = [dict(id=i, title=f"Issue {i}", category="electricity", severity=3,
                      status="open", building="Bâtiment D (BD)", lat=lat, lon=lon)
                 for i in range(1, 4)]
        quiet_map = mapsvg.render(items, [], building=None)
        active_map = mapsvg.render(items, [], building="Bâtiment D (BD)")
        self.assertNotIn('class="map-monster pop-in"', quiet_map)
        self.assertIn('class="map-monster pop-in"', active_map)
        self.assertIn('average severity 3.0 of 3', active_map)

    def test_every_monster_has_a_drawn_icon(self):
        from monsters import MONSTERS, icon_svg
        for key in MONSTERS:
            svg = icon_svg(key)
            self.assertIn("<svg", svg)
            self.assertNotIn("{", svg)

    def test_priority(self):
        self.assertGreater(priority(inc(1, "wifi", sev=3)), priority(inc(2, "wifi", sev=1)))
        self.assertGreater(priority(inc(1, "wifi", age=10)), priority(inc(2, "wifi", age=1)))
        self.assertGreater(priority(inc(1, "wifi", status="open")),
                           priority(inc(2, "wifi", status="in_progress")))

    def test_seed_is_valid_and_deterministic(self):
        with tempfile.TemporaryDirectory() as directory:
            runs = []
            for index in range(2):
                connection = store.connect(os.path.join(directory, f"{index}.db"))
                store.seed(connection)
                rows = store.all_incidents(connection)
                runs.append([(row["category"], row["severity"], row["building"]) for row in rows])
                self.assertTrue(all(row["description"] for row in rows))
                from campus import BUILDINGS
                self.assertTrue({row["building"] for row in rows}.issubset({b[0] for b in BUILDINGS}))
                connection.close()
            self.assertEqual(len(runs[0]), 150)
            self.assertEqual(runs[0], runs[1])

    def test_store_writes_event_history(self):
        with tempfile.TemporaryDirectory() as directory:
            connection = store.connect(os.path.join(directory, "events.db"))
            incident_id = store.add(connection, "Broken lamp", "lighting", 2, "Library", 30, 30,
                                    description="It flickers", reporter="Alex")
            self.assertTrue(store.set_status(connection, incident_id, "in_progress", "Admin"))
            history = store.events_for(connection, incident_id)
            self.assertEqual(len(history), 2)
            self.assertIn("In progress", history[0]["message"])
            self.assertEqual(store.get_incident(connection, incident_id)["reporter"], "Alex")
            connection.close()

    def test_old_database_is_migrated(self):
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "old.db")
            connection = __import__("sqlite3").connect(path)
            connection.execute("CREATE TABLE incidents(id INTEGER PRIMARY KEY, title TEXT NOT NULL, "
                               "category TEXT NOT NULL, severity INTEGER NOT NULL, status TEXT NOT NULL, "
                               "building TEXT, lat REAL NOT NULL, lon REAL NOT NULL, created TEXT NOT NULL)")
            connection.execute("INSERT INTO incidents VALUES(1,'Old report','wifi',2,'open','Library',33.98,-6.86,'2026-01-01T10:00:00')")
            connection.commit()
            connection.close()
            migrated = store.connect(path)
            row = store.get_incident(migrated, 1)
            self.assertEqual(row["reporter"], "Anonymous")
            self.assertEqual(row["updated"], row["created"])
            self.assertEqual(migrated.execute("SELECT COUNT(*) FROM incident_events").fetchone()[0], 0)
            migrated.close()

    def test_mixed_category_migration_preserves_incident_history(self):
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "legacy.db")
            connection = __import__("sqlite3").connect(path)
            legacy_schema = store.SCHEMA.replace(",'mixed','unclassified'", "")
            connection.execute(legacy_schema)
            connection.execute(store.EVENT_SCHEMA)
            connection.execute(
                "INSERT INTO incidents VALUES(1,'Old report','wifi',2,'open','Library',"
                "33.98,-6.86,'2026-01-01T10:00:00','','Anonymous','2026-01-01T10:00:00')"
            )
            connection.execute(
                "INSERT INTO incident_events(incident_id,event_type,message,actor,created) "
                "VALUES(1,'reported','Incident reported','Student','2026-01-01T10:00:00')"
            )
            connection.commit()
            connection.close()

            migrated = store.connect(path)
            incident_id = store.add(migrated, "Unidentified presence", "mixed", 2, "Library", 30, 30)
            migrated.commit()
            self.assertEqual(store.get_incident(migrated, 1)["category"], "wifi")
            self.assertEqual(len(store.events_for(migrated, 1)), 1)
            self.assertEqual(store.get_incident(migrated, incident_id)["category"], "mixed")
            self.assertEqual(migrated.execute("PRAGMA foreign_key_check").fetchall(), [])
            migrated.close()

    def test_unclassified_category_migration_preserves_incident_history(self):
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "pre_chimera.db")
            connection = __import__("sqlite3").connect(path)
            connection.execute(store.SCHEMA.replace(",'unclassified'", ""))
            connection.execute(store.EVENT_SCHEMA)
            connection.execute(
                "INSERT INTO incidents VALUES(1,'Old report','wifi',2,'open','Library',"
                "33.98,-6.86,'2026-01-01T10:00:00','','Anonymous','2026-01-01T10:00:00')"
            )
            connection.execute(
                "INSERT INTO incident_events(incident_id,event_type,message,actor,created) "
                "VALUES(1,'reported','Incident reported','Student','2026-01-01T10:00:00')"
            )
            connection.commit()
            connection.close()

            migrated = store.connect(path)
            incident_id = store.add(migrated, "Unclassified problem", "unclassified", 2,
                                    "Library", 30, 30)
            migrated.commit()
            self.assertEqual(store.get_incident(migrated, 1)["category"], "wifi")
            self.assertEqual(store.get_incident(migrated, incident_id)["category"], "unclassified")
            self.assertEqual(len(store.events_for(migrated, 1)), 1)
            self.assertEqual(migrated.execute("PRAGMA foreign_key_check").fetchall(), [])
            migrated.close()


@unittest.skipUnless(create_app, "Flask not installed")
class Web(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = os.path.join(directory.name, "test.db")
        self.app = create_app(self.path)
        self.app.config["TESTING"] = True
        self.app.config["ADMIN_PASSWORD"] = "test-secret"
        self.client = self.app.test_client()

    def token(self, path="/"):
        response = self.client.get(path)
        self.assertEqual(response.status_code, 200)
        match = re.search(rb'name="csrf_token" value="([^"]+)"', response.data)
        self.assertIsNotNone(match, "Expected a CSRF token on the page")
        return match.group(1).decode()

    def login_as_admin(self):
        token = self.token("/login")
        response = self.client.post("/login", data={"csrf_token": token, "password": "test-secret"})
        self.assertEqual(response.status_code, 302)

    def test_pages_and_api(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"<svg", response.data)
        self.assertIn(b'class="cobweb-decoration cobweb-top-right"', response.data)
        self.assertIn(b"Report an incident", response.data)
        self.assertEqual(self.client.get("/dashboard").status_code, 200)
        self.assertIsInstance(self.client.get("/api/zones").get_json(), list)

    def test_server_side_map_pin(self):
        response = self.client.get("/?pin_x=125&pin_y=235")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'class="report-map-pin"', response.data)
        self.assertIn(b'name="map_x" value="125.0"', response.data)
        self.assertIn(b'name="map_y" value="235.0"', response.data)
        self.assertNotIn(b'<script>', response.data)
        invalid = self.client.get("/?pin_x=9999&pin_y=235")
        self.assertEqual(invalid.status_code, 200)
        self.assertNotIn(b'class="report-map-pin"', invalid.data)

    def test_building_click_opens_report_dialog_with_location_selected(self):
        response = self.client.get("/?b=Refectory%20%28R%29&report=1")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'role="dialog" aria-modal="true"', response.data)
        self.assertIn(b"Something escaped from <span>Refectory (R)</span>.", response.data)
        self.assertIn(b'<input type="hidden" id="building" name="building" value="Refectory (R)">', response.data)
        self.assertIn(b'id="monster-ghost" type="radio" name="category" value="mixed"', response.data)
        self.assertIn(b'value="3"', response.data)
        self.assertRegex(response.data, rb'href="/\?b=Refectory[^"]*#campus-map"')

    def test_ghost_family_can_be_reported(self):
        token = self.token()
        response = self.client.post("/report", data={
            "csrf_token": token, "title": "Unfamiliar presence", "category": "mixed",
            "building": "Library", "severity": "2",
        })
        self.assertEqual(response.status_code, 302)
        connection = store.connect(self.path)
        category = connection.execute(
            "SELECT category FROM incidents WHERE title = ?", ("Unfamiliar presence",)
        ).fetchone()["category"]
        connection.close()
        self.assertEqual(category, "mixed")

    def test_unclassified_report_uses_chimera(self):
        token = self.token("/?report=1")
        page = self.client.get("/?report=1")
        self.assertIn(b'id="monster-chimera" type="radio" name="category" value="unclassified"', page.data)
        self.assertIn(b".report-form:has(#monster-chimera:checked) .creature-chimera{display:flex}", page.data)
        response = self.client.post("/report", data={
            "csrf_token": token, "title": "Unclassified problem", "category": "unclassified",
            "building": "Library", "severity": "2",
        })
        self.assertEqual(response.status_code, 302)
        detail = self.client.get(response.location)
        self.assertEqual(detail.status_code, 200)
        self.assertIn(b"Unclassified", detail.data)
        self.assertIn(b"Chimera", detail.data)

    def test_report_validation_and_activity_detail(self):
        token = self.token()
        form = dict(csrf_token=token, title="Sparks", category="electricity", building="Bâtiment D (BD)",
                    severity="3", description="Small sparks from a socket", reporter="Test Student",
                    map_x="51.5", map_y="73.2")
        response = self.client.post("/report", data=form)
        self.assertEqual(response.status_code, 302)
        detail = self.client.get(response.location)
        self.assertEqual(detail.status_code, 200)
        self.assertIn(b"Small sparks from a socket", detail.data)
        self.assertIn(b"Test Student", detail.data)
        bad = self.client.post("/report", data={**form, "category": "nope"})
        self.assertEqual(bad.status_code, 400)
        connection = store.connect(self.path)
        rows = store.all_incidents(connection)
        self.assertEqual(len(rows), 151)
        self.assertEqual(rows[0]["reporter"], "Test Student")
        recovered_x, recovered_y = to_xy(rows[0]["lat"], rows[0]["lon"])
        self.assertAlmostEqual(recovered_x, 51.5, places=5)
        self.assertAlmostEqual(recovered_y, 73.2, places=5)
        connection.close()
        invalid = self.client.post("/report", data={**form, "map_x": "9999"})
        self.assertEqual(invalid.status_code, 400)

    def test_status_requires_admin_and_creates_history(self):
        token = self.token()
        data = {"csrf_token": token, "status": "resolved"}
        denied = self.client.post("/incident/1/status", data=data)
        self.assertEqual(denied.status_code, 302)
        self.assertIn("/login", denied.location)
        self.login_as_admin()
        token = self.token("/incident/1")
        response = self.client.post("/incident/1/status", data={"csrf_token": token, "status": "resolved"})
        self.assertEqual(response.status_code, 302)
        connection = store.connect(self.path)
        self.assertEqual(store.get_incident(connection, 1)["status"], "resolved")
        self.assertGreaterEqual(len(store.events_for(connection, 1)), 2)
        connection.close()

    def test_csrf_protection_and_invalid_status(self):
        self.assertEqual(self.client.post("/report", data={"title": "No token"}).status_code, 400)
        self.login_as_admin()
        token = self.token()
        self.assertEqual(self.client.post("/incident/1/status", data={"csrf_token": token, "status": "x"}).status_code, 400)

    def test_admin_login_redirects_to_case_not_post_endpoint(self):
        token = self.token()
        denied = self.client.post("/incident/1/status", data={"csrf_token": token, "status": "resolved"})
        self.assertEqual(denied.status_code, 302)
        login_page = self.client.get(denied.location)
        self.assertEqual(login_page.status_code, 200)
        token_match = re.search(rb'name="csrf_token" value="([^"]+)"', login_page.data)
        token = token_match.group(1).decode()
        response = self.client.post(denied.location, data={"csrf_token": token, "password": "test-secret"})
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.location.endswith("/incident/1"))

    def test_filters_and_not_found(self):
        for query in ("m=kraken", "m=ghost", "z=0", "b=Main%20Amphi", "z=999", "m=nope"):
            self.assertEqual(self.client.get("/?" + query).status_code, 200, query)
        self.assertEqual(self.client.get("/incident/99999").status_code, 404)

    def test_find_port_returns_a_bindable_port(self):
        import socket
        from app import find_port
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", find_port(5000)))


if __name__ == "__main__":
    unittest.main()
