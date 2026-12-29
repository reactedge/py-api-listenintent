# Listen Intent

A standalone FastAPI engine for `widget-listenintent` in
`widgets/listenintent`. It sends a
short French story and learner response together to OpenAI Chat Completions.
The model identifies the main difficulties and explains its assessment in
French. Responses may vary. Avoid entering personal information.

## Start with Docker

Copy the sample file once with `cp -n .env.example .env`. Set `OPENAI_API_KEY`
in the server's `.env`. Keep credentials out of the browser and the widget's
public runtime configuration. Run `docker compose up --build` and visit
[the status endpoint](http://127.0.0.1:8035/listenintent/status).

The widget reads `integrations.listenintentApi.baseUrl`. For local use set it
to `http://localhost:8035`. The API allows `http://localhost:5173` by default.
Set `FRONTEND_URL` to a comma-separated list of allowed browser origins,
including ports. `ALLOWED_ORIGINS` is also supported and takes precedence.
`OPENAI_MODEL` defaults to `gpt-4o-mini` and must support JSON mode. Restart
after changing environment values.

## Local development

Use Python 3.13 and the same `.env` file.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
uvicorn app.main:app --host 127.0.0.1 --port 8035
```

From an activated environment, run the following checks. The tests mock
OpenAI, require no credentials and make no paid requests.

```bash
python -m pytest -q
ruff check app tests
ruff format --check app tests
lizard -C 10 app tests
```

## API

`GET /listenintent/status` returns `{"status":"ok"}` without calling OpenAI.
The interactive API reference is available at [the docs endpoint](http://localhost:8035/docs).

`POST /v1/listenintent/evaluate` expects JSON like the following.

```json
{
  "level": "advanced",
  "story": "Luc prépare son exposé.\nPersonne ne l’écoute.\nIl se tait.",
  "answer": "Que ressens-tu quand les autres discutent ?"
}
```

Use `beginner` for the text of the selected difficulty, `intermediate` for
a free description or `advanced` for an exploratory response without advice.
The story must have 3–5 nonempty lines and at most 1200 characters. Answers
are limited to 600 characters. A successful response includes `painPoints`
(1–3 French strings), `feedback` (French text) and `accepted` (boolean).

Invalid fields return 422, a missing API key returns 503 and provider or
output errors return 502. The OpenAI client uses a 20-second timeout without
retries. Requests over 16 KiB return 413. Traffic exceeding 30 requests per
IP per minute in each process returns 429. Use gateway authentication,
shared traffic limits and spending limits before exposing the API publicly.
