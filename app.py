"""Web UI for the Telugu song translator.

Run locally:  python app.py   then open http://127.0.0.1:5000

Environment variables:
    ANTHROPIC_API_KEY  required
    APP_PASSWORD       optional; if set, visitors must enter it to translate
    DAILY_LIMIT        optional; max translations per day for the whole site (default 50)
"""

import datetime
import hmac
import os
import threading

import anthropic
from flask import Flask, Response, jsonify, render_template, request, stream_with_context

from translate import TranslationRefused, translate_stream

app = Flask(__name__)

MAX_LYRICS_CHARS = 20_000
APP_PASSWORD = os.environ.get("APP_PASSWORD", "")
DAILY_LIMIT = int(os.environ.get("DAILY_LIMIT", "50"))

# Simple in-memory daily counter. It resets when the server restarts, which is
# fine for a small shared site; it caps runaway spending, not exact accounting.
_usage_lock = threading.Lock()
_usage = {"day": None, "count": 0}


def _take_daily_slot() -> bool:
    today = datetime.datetime.now(datetime.timezone.utc).date()
    with _usage_lock:
        if _usage["day"] != today:
            _usage["day"], _usage["count"] = today, 0
        if _usage["count"] >= DAILY_LIMIT:
            return False
        _usage["count"] += 1
        return True


def _error(message: str, status: int):
    return jsonify(error=message), status


@app.get("/")
def index():
    return render_template("index.html", password_required=bool(APP_PASSWORD))


@app.post("/translate")
def translate_endpoint():
    data = request.get_json(silent=True) or {}
    lyrics = (data.get("lyrics") or "").strip()
    brief = bool(data.get("brief"))

    if APP_PASSWORD:
        given = request.headers.get("X-App-Password", "")
        if not hmac.compare_digest(given.encode(), APP_PASSWORD.encode()):
            return _error("Wrong password.", 401)
    if not lyrics:
        return _error("Paste some Telugu lyrics first.", 400)
    if len(lyrics) > MAX_LYRICS_CHARS:
        return _error(f"Lyrics are too long (max {MAX_LYRICS_CHARS:,} characters).", 400)
    if not _take_daily_slot():
        return _error("The daily translation limit has been reached. Please try again tomorrow.", 429)

    chunks = translate_stream(lyrics, brief)

    # Pull the first chunk now, so sign-in and API errors come back as a
    # proper error response instead of a broken stream.
    try:
        first = next(chunks, "")
    except TypeError as e:
        if "authentication" not in str(e).lower():
            raise
        return _error("No API key found. Set ANTHROPIC_API_KEY and restart the app.", 500)
    except anthropic.AuthenticationError:
        return _error("Invalid API key. Check ANTHROPIC_API_KEY.", 500)
    except anthropic.RateLimitError:
        return _error("Rate limited by the API. Wait a moment and try again.", 429)
    except anthropic.APIStatusError as e:
        return _error(f"API error {e.status_code}: {e.message}", 502)
    except anthropic.APIConnectionError:
        return _error("Could not reach the Claude API. Check your internet connection.", 502)

    def generate():
        yield first
        try:
            yield from chunks
        except TranslationRefused as e:
            yield f"\n\n> **{e}**"
        except anthropic.APIError as e:
            yield f"\n\n> **The translation stopped early:** {e}"

    return Response(
        stream_with_context(generate()),
        mimetype="text/plain; charset=utf-8",
        headers={"X-Accel-Buffering": "no", "Cache-Control": "no-cache"},
    )


if __name__ == "__main__":
    app.run(debug=False, threaded=True)
