# WordRepo v1.0

A fast, searchable English dictionary web application built with **Python/Flask** and vanilla **HTML/CSS/JS**. WordRepo fetches entries from `vocabulary.com` and parses them server-side to deliver clean meanings, US/UK pronunciations, definitions, usage examples, and synonyms.

> **Note:** This is the lightweight, server-rendered Python/Flask webapp.

## Features

* **Comprehensive Word Lookups:** View definitions, word forms, usage examples, synonyms, and US/UK pronunciations.

* **Fast & Cached:** Built-in 1-hour in-memory caching for instant repeat lookups.

* **Shareable URLs:** Clean query routing (`/?q=word`) with server-rendered pages and smooth loading skeletons.

* **Modern UI & UX:**

  * Light and dark mode themes powered by modern `oklch` color palettes.

  * Local search history saved automatically in `localStorage`.

  * Quick `/` keyboard shortcut to focus the search bar instantly.

  * One-click word sharing and text-to-speech playback.

* **REST JSON API:** Built-in `GET /api/lookup?q=word` endpoint for programmatic access.
* **Live word suggestions:** Search suggestions appear as you type, with keyboard and mouse selection.
* **Thesaurus Results:** Word-specific synonyms are fetched from Datamuse and shown alongside dictionary entries; the results are also available through `GET /api/thesaurus?q=word`.

## Preview

![WordRepo search interface showing definitions and pronunciations](docs/screenshot.png)

## Quick Start

### 1. Clone the Repository

```
git clone https://github.com/eliezerke/wordrepo.git
cd wordrepo

```

### 2. Set Up a Virtual Environment

```
# Create virtual environment
python -m venv .venv

# Activate on Linux/macOS
source .venv/bin/activate

# Activate on Windows
.venv\Scripts\activate

```

### 3. Install Dependencies & Run

```
pip install -r requirements.txt
python app.py

```

Open your browser and visit **`http://127.0.0.1:5000`**.

## Configuration & Deployment

### Environment Variables

| Variable | Description | Default | 
| ----- | ----- | ----- | 
| `HOST` | Host interface to bind to | `127.0.0.1` | 
| `PORT` | Port number to listen on | `5000` | 
| `FLASK_DEBUG` | Set to `1` to enable auto-reload in development | `0` | 

### Production

A `Procfile` is included for seamless deployment on platforms like Render, Railway, or Heroku using Gunicorn:

```
gunicorn app:app

```

## API Endpoint

You can query definitions programmatically via the JSON endpoint:

```
GET /api/lookup?q=serendipity

```

* **`200 OK`**: Returns the structured dictionary entry JSON (or spelling suggestions if the word is not found).

* **`502 Bad Gateway`**: Returned if the upstream `vocabulary.com` request fails.

## Running Tests

Run the offline test suite with `pytest`:

```
pytest

```

* **Parser Tests:** Use saved HTML fixtures (`tests/fixtures/`) to verify that server-side parsing produces output identical to the original React version.

* **Route Tests:** Stub all external network calls so tests run fast and completely offline.

## Project Structure

```
├── app.py                 # Flask entry point & routes (/, /api/lookup, 404/500)
├── dictionary/
│   ├── parser.py          # Parses vocabulary.com HTML into structured entry dicts
│   ├── lookup.py          # Handles HTTP fetching & 1-hour in-memory caching
│   └── formatting.py      # Formats word forms, groupings & headword highlights
├── templates/             # Jinja2 templates (base, index, _entry, error, _macros)
├── static/
│   ├── css/style.css      # Plain CSS with oklch light/dark theme variables
│   └── js/app.js          # Vanilla JS (theme toggle, history, "/" shortcut, speech)
├── tests/                 # Offline unit & route tests with saved HTML fixtures
├── requirements.txt       # Python dependencies
└── Procfile               # Production server configuration

```

## Architectural Notes (v1.0)

* **Server-Side Rendering:** Replaced client-side routing with standard Jinja templates. Links like `/?q=word` are standard, shareable URLs.

* **Seamless Migration:** Uses the exact same `localStorage` keys as the React version, carrying over existing theme preferences and recent search history.

* **Maintainability:** Lookups depend on `vocabulary.com` page markup—if their HTML changes in the future, only `dictionary/parser.py` needs to be updated.

## Contributing

Contributions, issues, and feature requests are welcome! Feel free to check the [issues page](https://github.com/<your-username>/<your-repo-name>/issues) or submit a pull request.

## License

This project is open source and available under the [MIT License](LICENSE).