from __future__ import annotations
import logging
import os

import requests
from flask import Flask, jsonify, render_template, request

from dictionary import (
    group_by_part_of_speech,
    highlight_word,
    lookup_word,
    lookup_thesaurus,
    normalise_query,
    pos_tone,
    split_word_forms,
    unique_synonyms,
    word_suggestions,
)

log = logging.getLogger(__name__)

SAMPLE_WORDS = ["serendipity", "humid", "leader", "candor", "resilient", "celestial", "eloquent", "vivid", "candid", "luminous"]
SOCIAL_HANDLE = "eliezerkenya"


def create_app() -> Flask:
    app = Flask(__name__)

    app.jinja_env.filters["highlight"] = highlight_word
    app.jinja_env.filters["pos_tone"] = pos_tone
    app.jinja_env.globals.update(
        SAMPLE_WORDS=SAMPLE_WORDS,
        SOCIAL_HANDLE=SOCIAL_HANDLE,
    )

    @app.get("/")
    def index():
        q = normalise_query(request.args.get("q"))
        if not q:
            return render_template("index.html", q="", result=None)

        result = lookup_word(q)
        thesaurus = lookup_thesaurus(q)
        ctx: dict = {"q": q, "result": result, "thesaurus": thesaurus}
        status_code = 200
        if result["status"] == "found":
            entry = result["entry"]
            ctx.update(
                forms=split_word_forms(entry["word_forms"]),
                groups=group_by_part_of_speech(entry["definitions"]),
                all_synonyms=unique_synonyms(entry["definitions"]),
            )
        elif result["status"] == "error":
            status_code = 502
        return render_template("index.html", **ctx), status_code
    @app.get("/robots.txt")
    def robots():
        """Robots.txt for search engines."""
        robots_txt = """User-agent: *
Disallow: /api/
Allow: /
Sitemap: https://thewordrepo.vercel.app/sitemap.xml"""
        return robots_txt, 200, {"Content-Type": "text/plain"}
    
    @app.get("/sitemap.xml")
    def sitemap():
        """Sitemap for search engines."""
        sitemap_xml = """<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url>
    <loc>https://thewordrepo.vercel.app/</loc>
    <changefreq>hourly</changefreq>
  </url>
</urlset>"""
        return sitemap_xml, 200, {"Content-Type": "application/xml"}
    
    
    @app.get("/api/lookup")
    def api_lookup():
        """JSON version of the lookup, in the same shape the page uses."""
        q = normalise_query(request.args.get("q"))
        if not q:
            return jsonify({"status": "error", "query": "", "message": "Missing ?q="}), 400
        result = lookup_word(q)
        return jsonify(result), (502 if result["status"] == "error" else 200)

    @app.get("/api/suggest")
    def api_suggest():
        q = normalise_query(request.args.get("q"))
        if len(q) < 2:
            return jsonify({"suggestions": []})
        try:
            suggestions = word_suggestions(q)
        except (requests.RequestException, ValueError):
            log.exception("Word suggestions failed for %r", q)
            return jsonify(
                {"status": "error", "message": "Suggestions are unavailable right now."}
            ), 502
        return jsonify({"suggestions": suggestions})

    @app.get("/thesaurus")
    def thesaurus_page():
        q = normalise_query(request.args.get("q"))
        if not q:
            return render_template("index.html", q="", result=None, thesaurus=None)
        result = lookup_thesaurus(q)
        status_code = 502 if result["status"] == "error" else 200
        return render_template("index.html", q=q, result=None, thesaurus=result), status_code

    @app.get("/api/thesaurus")
    def api_thesaurus():
        q = normalise_query(request.args.get("q"))
        if not q:
            return jsonify({"status": "error", "query": "", "message": "Missing ?q="}), 400
        result = lookup_thesaurus(q)
        status_code = 502 if result["status"] == "error" else 200
        return jsonify(result), status_code

    @app.errorhandler(404)
    def not_found(_e):
        return render_template("error.html", code=404, title="Page not found",
                               message="The page you're looking for doesn't exist or has been moved."), 404

    @app.errorhandler(500)
    def server_error(_e):
        return render_template("error.html", code=500, title="This page didn't load",
                               message="Something went wrong on our end. You can try refreshing or head back home."), 500

    return app


app = create_app()

if __name__ == "__main__":
    app.run(
        host=os.environ.get("HOST", "0.0.0.0"),
        port=int(os.environ.get("PORT", "5000")),
        debug=os.environ.get("FLASK_DEBUG") == "1",
    )
