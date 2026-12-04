"""The Haunted Campus: run with `python app.py`, then open http://127.0.0.1:5000"""
import argparse
import hmac
import os
import secrets
import socket
import sys
import threading
import webbrowser
from collections import Counter, defaultdict
from contextlib import closing
from datetime import datetime
from functools import wraps

from flask import Flask, abort, flash, jsonify, redirect, render_template, request, session, url_for
from jinja2 import ChoiceLoader, DictLoader
from markupsafe import Markup

import cluster
import mapsvg
import store
from campus import BUILDINGS, CAMPUS_X_MAX, CAMPUS_Y_MAX
from monsters import CATEGORIES, MONSTERS, icon_svg, visual_scale
from python_templates import PYTHON_TEMPLATES


def create_app(db_path=None):
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    app = Flask(__name__, template_folder=os.path.join(base, "templates"))
    app.jinja_loader = ChoiceLoader([DictLoader(PYTHON_TEMPLATES), app.jinja_loader])
    app.secret_key = os.environ.get("HAUNTED_SECRET_KEY") or secrets.token_hex(32)
    app.config.update(ADMIN_PASSWORD=os.environ.get("HAUNTED_ADMIN_PASSWORD", "haunted-demo"),
                      SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax")
    names = [building[0] for building in BUILDINGS]
    app.jinja_env.globals["icon"] = lambda key, size=20: Markup(icon_svg(key, size))
    app.jinja_env.globals["cobweb"] = lambda corner: Markup(mapsvg.cobweb_svg(corner))

    def csrf_token():
        if "_csrf" not in session:
            session["_csrf"] = secrets.token_urlsafe(24)
        return session["_csrf"]

    app.jinja_env.globals["csrf_token"] = csrf_token

    @app.before_request
    def protect_forms():
        if request.method == "POST":
            expected = session.get("_csrf", "")
            supplied = request.form.get("csrf_token", "")
            if not expected or not hmac.compare_digest(expected, supplied):
                abort(400, description="The form expired. Refresh the page and try again.")

    def load():
        with closing(store.connect(db_path)) as connection:
            return store.all_incidents(connection)

    def admin_required(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if session.get("role") != "admin":
                flash("Administrator access is required for that action.", "warning")
                destination = (url_for("incident_detail", incident_id=kwargs["incident_id"])
                              if "incident_id" in kwargs else url_for("dashboard"))
                return redirect(url_for("login", next=destination))
            return view(*args, **kwargs)
        return wrapped

    with closing(store.connect(db_path)) as connection:
        if not connection.execute("SELECT 1 FROM incidents LIMIT 1").fetchone():
            store.seed(connection)

    @app.context_processor
    def common_context():
        return {"is_admin": session.get("role") == "admin", "current_year": datetime.now().year}

    @app.get("/")
    def index():
        incidents = load()
        zones = cluster.zones(incidents)
        live = {i["id"]: i for i in incidents if i["status"] != "resolved"}
        keep, label = None, ""
        selected_monster, selected_building = request.args.get("m"), request.args.get("b")
        selected_zone = request.args.get("z", type=int)
        # Pin coordinates are selected through Python-generated SVG links.
        # Invalid or partial query values are ignored rather than trusted.
        pin = None
        raw_pin_x, raw_pin_y = request.args.get("pin_x"), request.args.get("pin_y")
        if raw_pin_x is not None and raw_pin_y is not None:
            try:
                candidate = (float(raw_pin_x), float(raw_pin_y))
                if (0 <= candidate[0] <= CAMPUS_X_MAX and
                        0 <= candidate[1] <= CAMPUS_Y_MAX):
                    pin = candidate
            except (TypeError, ValueError):
                pin = None
        if selected_zone is not None and 0 <= selected_zone < len(zones):
            keep = set(zones[selected_zone]["ids"])
            label = f"{MONSTERS[zones[selected_zone]['monster']][0]} zone"
        elif selected_monster in MONSTERS:
            if selected_monster == "ghost":
                keep = {incident_id for incident_id, incident in live.items()
                        if CATEGORIES[incident["category"]] == "ghost"}
                keep.update(incident_id for zone in zones if zone["monster"] == "ghost"
                            for incident_id in zone["ids"])
            else:
                keep = {incident_id for incident_id, incident in live.items()
                        if CATEGORIES[incident["category"]] == selected_monster}
            label = MONSTERS[selected_monster][0]
        elif selected_building in names:
            keep = {incident_id for incident_id, incident in live.items()
                    if incident["building"] == selected_building}
            label = selected_building
        else:
            selected_monster = selected_building = None
        ranked = sorted(
            (dict(incident, priority=cluster.priority(incident)) for incident_id, incident in live.items()
             if keep is None or incident_id in keep),
            key=lambda incident: (-incident["priority"], -incident["severity"], incident["created"]),
        )
        counts = Counter(CATEGORIES[incident["category"]] for incident in live.values())
        counts["ghost"] += sum(zone["count"] for zone in zones if zone["monster"] == "ghost")

        # One monster family per operational issue family, summarized per location.
        # The size is driven by both report volume and gravity (severity 1–3).
        incidents_by_building = defaultdict(list)
        for incident in live.values():
            incidents_by_building[incident["building"]].append(incident)
        building_summaries, building_views = {}, {}
        for building_name in names:
            items = incidents_by_building.get(building_name, [])
            by_family = defaultdict(list)
            for incident in items:
                by_family[CATEGORIES[incident["category"]]].append(incident)
            family_cards = []
            for monster, family_items in by_family.items():
                amount = len(family_items)
                average = sum(item["severity"] for item in family_items) / amount
                categories_here = Counter(item["category"] for item in family_items)
                size_factor = visual_scale(amount, average)
                family_cards.append({
                    "key": monster, "name": MONSTERS[monster][0], "color": MONSTERS[monster][2],
                    "count": amount, "avg_severity": round(average, 1),
                    "max_severity": max(item["severity"] for item in family_items),
                    "urgent": sum(1 for item in family_items if item["severity"] == 3),
                    "score": sum(cluster.priority(item) for item in family_items),
                    "visual_scale": size_factor,
                    "categories": dict(categories_here),
                })
            family_cards.sort(key=lambda item: (-item["count"], -item["avg_severity"], -item["score"]))
            building_summaries[building_name] = {"count": len(items), "families": dict(by_family)}
            building_views[building_name] = {
                "count": len(items),
                "urgent": sum(1 for item in items if item["severity"] == 3),
                "monsters": family_cards,
                "highest_severity": max((item["severity"] for item in items), default=0),
            }

        selected_summary = building_views.get(selected_building) if selected_building else None
        report_monsters = [
            {
                "key": monster_key,
                "name": MONSTERS[monster_key][0],
                "color": MONSTERS[monster_key][2],
                "category": next(category for category, key in CATEGORIES.items() if key == monster_key),
            }
            for monster_key in MONSTERS
        ]
        return render_template(
            "index.html", svg=Markup(mapsvg.render(incidents, zones, keep, selected_building, building_summaries, pin)),
            zones=zones, ranked=ranked[:20], total=len(ranked), filtered=label, sel_m=selected_monster,
            counts=counts, monsters=MONSTERS, categories=CATEGORIES, buildings=names,
            building_views=building_views, selected_building=selected_building,
            selected_summary=selected_summary, report_pin=pin,
            report_monsters=report_monsters,
            report_dialog=request.args.get("report") == "1",
            active_page="map", total_incidents=len(incidents), open_count=len(live),
            urgent_count=sum(1 for incident in live.values() if incident["severity"] == 3),
        )

    @app.post("/report")
    def report():
        form = request.form
        title = form.get("title", "").strip()
        category = form.get("category")
        building = form.get("building")
        description = form.get("description", "").strip()
        reporter = form.get("reporter", "").strip() or "Anonymous"
        try:
            severity = int(form.get("severity", 2))
        except (TypeError, ValueError):
            severity = 0
        if (not title or len(title) > 120 or category not in CATEGORIES or building not in names
                or severity not in (1, 2, 3) or len(description) > 1200 or len(reporter) > 60):
            abort(400, description="Please check the incident fields and try again.")
        # A clicked map point takes precedence; otherwise estimate a location near the selected building.
        raw_x, raw_y = form.get("map_x", "").strip(), form.get("map_y", "").strip()
        if bool(raw_x) != bool(raw_y):
            abort(400, description="Choose both map coordinates, or leave both empty.")
        if raw_x and raw_y:
            try:
                x, y = float(raw_x), float(raw_y)
            except ValueError:
                abort(400, description="Map coordinates must be valid numbers.")
            if not (0 <= x <= CAMPUS_X_MAX and 0 <= y <= CAMPUS_Y_MAX):
                abort(400, description="The selected point is outside the campus map.")
        else:
            import random
            x, y = store.around(building, random.SystemRandom(), 5)
        with closing(store.connect(db_path)) as connection:
            incident_id = store.add(connection, title, category, severity, building, x, y,
                                    description=description, reporter=reporter, actor=reporter)
            connection.commit()
        flash(f"Incident #{incident_id} has been reported. Thank you for helping the campus.", "success")
        return redirect(url_for("incident_detail", incident_id=incident_id))

    @app.get("/incident/<int:incident_id>")
    def incident_detail(incident_id):
        with closing(store.connect(db_path)) as connection:
            incident = store.get_incident(connection, incident_id)
            if not incident:
                abort(404)
            events = store.events_for(connection, incident_id)
        incident = dict(incident, priority=cluster.priority(incident))
        return render_template("incident.html", incident=incident, events=events,
                               monster=MONSTERS[CATEGORIES[incident["category"]]],
                               active_page="incident")

    @app.post("/incident/<int:incident_id>/status")
    @admin_required
    def set_status(incident_id):
        status = request.form.get("status")
        if status not in store.STATUSES:
            abort(400)
        with closing(store.connect(db_path)) as connection:
            if not store.set_status(connection, incident_id, status, actor="Campus administrator"):
                abort(404)
            connection.commit()
        flash(f"Incident #{incident_id} updated to {status.replace('_', ' ')}.", "success")
        destination = request.form.get("next", "")
        if not destination.startswith("/") or destination.startswith("//"):
            destination = url_for("incident_detail", incident_id=incident_id)
        return redirect(destination)

    @app.route("/login", methods=["GET", "POST"])
    def login():
        next_url = request.args.get("next") or request.form.get("next") or url_for("dashboard")
        if request.method == "POST":
            password = request.form.get("password", "")
            if hmac.compare_digest(password, str(app.config["ADMIN_PASSWORD"])):
                session.clear()
                session["role"] = "admin"
                flash("Administrator mode enabled.", "success")
                return redirect(next_url if next_url.startswith("/") and not next_url.startswith("//") else url_for("dashboard"))
            flash("Incorrect administrator password.", "error")
        return render_template("login.html", active_page="login", next_url=next_url)

    @app.post("/logout")
    def logout():
        session.clear()
        flash("You are now in student / visitor mode.", "success")
        return redirect(url_for("index"))

    @app.get("/dashboard")
    def dashboard():
        incidents = load()
        status_counts = Counter(incident["status"] for incident in incidents)
        live = [incident for incident in incidents if incident["status"] != "resolved"]
        by_monster = Counter(CATEGORIES[incident["category"]] for incident in live).most_common()
        zones = cluster.zones(incidents)
        scored = sorted((cluster.priority(incident) for incident in live), reverse=True)
        ages = []
        for incident in incidents:
            if incident["status"] == "resolved":
                try:
                    ages.append(max(0, (datetime.fromisoformat(incident["updated"]) -
                                        datetime.fromisoformat(incident["created"])).total_seconds() / 3600))
                except (TypeError, ValueError):
                    pass
        resolution_rate = round(100 * status_counts["resolved"] / len(incidents)) if incidents else 0
        recent = sorted(incidents, key=lambda incident: incident["created"], reverse=True)[:8]
        return render_template(
            "dashboard.html", statuses=status_counts, by=by_monster, top=by_monster[0][1] if by_monster else 1,
            zones=zones, monsters=MONSTERS, total=len(incidents), live_count=len(live),
            urgent_count=sum(1 for incident in live if incident["severity"] == 3),
            resolution_rate=resolution_rate, average_resolution_hours=(round(sum(ages) / len(ages), 1) if ages else None),
            highest_priority=(scored[0] if scored else 0), recent=recent, categories=CATEGORIES,
            active_page="dashboard",
        )

    @app.get("/api/zones")
    def api_zones():
        return jsonify(cluster.zones(load()))

    @app.errorhandler(400)
    def bad_request(error):
        return render_template("error.html", code=400, message=getattr(error, "description", "Bad request")), 400

    @app.errorhandler(404)
    def not_found(error):
        return render_template("error.html", code=404, message="That incident or page could not be found."), 404

    return app


def find_port(start=5000, tries=20):
    """First free local port from `start`."""
    for port in range(start, start + tries):
        with socket.socket() as sock:
            if sock.connect_ex(("127.0.0.1", port)) != 0:
                return port
    raise RuntimeError("no free port found")


def main(argv=None):
    parser = argparse.ArgumentParser(description="The Haunted Campus")
    parser.add_argument("--port", type=int, default=0, help="port (default: first free one from 5000)")
    parser.add_argument("--no-browser", action="store_true", help="do not open the browser")
    args = parser.parse_args(argv)
    port = args.port or find_port()
    address = f"http://127.0.0.1:{port}"
    print(f"The Haunted Campus is running at {address}  (Ctrl+C to stop)")
    if not args.no_browser:
        threading.Timer(1.0, webbrowser.open, args=(address,)).start()
    create_app().run(host="127.0.0.1", port=port, debug=False)


if __name__ == "__main__":
    main()
