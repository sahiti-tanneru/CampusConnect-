# CampusConnect API

Flask API for browsing events and managing event registrations with Supabase.

## Run locally

Use Python 3.14. The Render Blueprint pins Python 3.14.10.

```powershell
cd backend
py -3.14 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Set `SUPABASE_URL` and `SUPABASE_PUBLISHABLE_KEY` in `backend/.env`, then start
the development server:

```powershell
python app.py
```

The API is available at `http://127.0.0.1:5000` by default. You can change the
port with `PORT`; set `FLASK_DEBUG=true` only when you need Flask's local
debugger. The `/health` endpoint returns
`{"status":"ok"}`.

## API endpoints

| Method | Path | Notes |
| --- | --- | --- |
| GET | `/api/events` | Browse events |
| GET | `/api/events/<event_id>` | Get event details |
| POST | `/api/registrations` | JSON body: `{"event_id":"...", "user_id":"..."}` |
| GET | `/api/me/registrations?user_id=<user_id>` | List a user's registrations |
| GET | `/api/events/<event_id>/registrations` | List registrations and attendee details |

The backend has no authentication or authorization. The attendee list is
public, and clients provide `user_id` themselves. CORS allows all origins.

## Deploy to Render

The repository includes a root-level `render.yaml` Blueprint. Push the
repository to GitHub, then create a Blueprint on Render and select that
repository. Render will use `backend/` as the service root, pin Python
3.14.10, install `backend/requirements.txt`, start the app with Gunicorn, and
check `/health`.

When prompted, add these values in Render's environment settings:

- `SUPABASE_URL`: your Supabase project URL
- `SUPABASE_PUBLISHABLE_KEY`: your Supabase publishable key

Keep the real values in Render and your ignored local `backend/.env` file. Do
not commit `.env`.

After the first deploy, open the service's `/health` URL and confirm it returns
`{"status":"ok"}`. The root URL also returns a small JSON endpoint listing.
