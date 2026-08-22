"""
Sahyog Reports Service (Flask)
-------------------------------
A small standalone microservice, separate from the Django backend, whose
only job is compliance reporting and overdue-screening reminders.

Design choice: rather than duplicate authentication, this service simply
forwards the caller's existing Django JWT (the same token they used to
log into the main API) on to the Django API when it fetches data. Django
remains the single source of truth for who's allowed to see what -- this
service does no authorization of its own, it just aggregates.

Run:
    export DJANGO_API_BASE=http://127.0.0.1:8000/api
    python app.py
"""

import os
from collections import Counter

import requests
from flask import Flask, jsonify, request

app = Flask(__name__)

DJANGO_API_BASE = os.environ.get("DJANGO_API_BASE", "http://127.0.0.1:8000/api")


def _auth_headers():
    """Forward the caller's bearer token straight through to Django."""
    auth_header = request.headers.get("Authorization")
    if not auth_header:
        return None
    return {"Authorization": auth_header}


def _fetch_all(path, headers):
    """
    Fetches every page of a paginated DRF endpoint and returns the
    combined list of results.
    """
    results = []
    url = f"{DJANGO_API_BASE}/{path}"
    while url:
        resp = requests.get(url, headers=headers, timeout=10)
        resp.raise_for_status()
        data = resp.json()
        if isinstance(data, list):
            results.extend(data)
            url = None
        else:
            results.extend(data.get("results", []))
            url = data.get("next")
    return results


@app.route("/health")
def health():
    return jsonify({"status": "ok"})


@app.route("/generate-report")
def generate_report():
    """
    GET /generate-report[?site=<id>]

    Pulls clients, screenings, and service logs from the Django API
    (scoped automatically by whatever role the caller's token carries --
    a worker calling this only gets their own site's numbers, same as
    if they'd called the Django API directly) and returns a compliance
    summary suitable for DSACS/NACO-style monthly reporting.
    """
    headers = _auth_headers()
    if not headers:
        return jsonify({"error": "Missing Authorization header"}), 401

    site_filter = request.args.get("site")

    try:
        clients = _fetch_all("clients/", headers)
        screenings = _fetch_all("screenings/", headers)
        service_logs = _fetch_all("service-logs/", headers)
    except requests.HTTPError as exc:
        return jsonify({"error": "Upstream API error", "detail": str(exc)}), 502

    if site_filter:
        site_filter = int(site_filter)
        clients = [c for c in clients if c["site"] == site_filter]
        client_ids = {c["id"] for c in clients}
        screenings = [s for s in screenings if s["client"] in client_ids]
        service_logs = [s for s in service_logs if s["client"] in client_ids]

    service_counts = Counter(s["service_type"] for s in service_logs)
    screening_result_counts = Counter(s["result"] for s in screenings)

    report = {
        "site_filter": site_filter,
        "total_clients": len(clients),
        "art_registered_clients": sum(1 for c in clients if c["art_registered"]),
        "total_screenings_recorded": len(screenings),
        "screening_results": dict(screening_result_counts),
        "service_logs_by_type": dict(service_counts),
    }
    return jsonify(report)


@app.route("/check-reminders")
def check_reminders():
    """
    GET /check-reminders

    Calls Django's /screenings/due/ endpoint and returns the list of
    clients currently overdue for their 6-month HIV screening. In a
    real deployment this is where an SMS/WhatsApp send would happen --
    for now it just returns the list so the caller (or a cron job) can
    act on it.
    """
    headers = _auth_headers()
    if not headers:
        return jsonify({"error": "Missing Authorization header"}), 401

    try:
        resp = requests.get(f"{DJANGO_API_BASE}/screenings/due/", headers=headers, timeout=10)
        resp.raise_for_status()
    except requests.HTTPError as exc:
        return jsonify({"error": "Upstream API error", "detail": str(exc)}), 502

    overdue = resp.json()
    return jsonify({
        "overdue_count": len(overdue),
        "overdue_clients": [
            {"client_id": s["client"], "pseudonymous_id": s["client_pseudonymous_id"],
             "last_screened": s["date"], "was_due": s["next_due_date"]}
            for s in overdue
        ],
    })


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
