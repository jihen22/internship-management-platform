# Deployment: stable production URL (item 37)

The application runs on **SQLite**, without Docker. The recommended host is
**PythonAnywhere** (free "Beginner" plan, permanent URL
`https://<account>.pythonanywhere.com`). Any host that runs a Python WSGI app
works the same way.

Nothing in the repository is secret: production values come from a `.env`
file on the server (template: [`deploy/env.example`](deploy/env.example)).

## What the code already does

| Setting | Development (default) | Production (`DJANGO_DEBUG=0`) |
|---|---|---|
| `DEBUG` | `True` | `False`: error pages 404/500 of the app |
| `SECRET_KEY` | development key | **required** from `DJANGO_SECRET_KEY`, the app refuses to start without it |
| `ALLOWED_HOSTS` | `127.0.0.1`, `localhost` | from `DJANGO_ALLOWED_HOSTS` |
| HTTPS | — | redirect to HTTPS, secure cookies, HSTS, `nosniff`, `X-Frame-Options: DENY` |
| Database | `db.sqlite3` in the project | same, or `DJANGO_DB_PATH` |
| Static files | served by `runserver` | `collectstatic` into `staticfiles/`, served by the host |
| Uploaded files (CVs, reports) | `/media/…`, sign-in required | same view, sign-in required (never a public static mapping) |
| Health check | `/sante/` | `/sante/` returns `{"application": "ok", "base": "ok"}` |

`python manage.py check --deploy` passes with the production values
(automated test: `crud/test_deploiement.py`).

## Steps on PythonAnywhere

1. **Account** (needs a person, see PROGRESS.md « Needs Jane »): create a free
   account on https://www.pythonanywhere.com. The account name becomes the URL.
2. **Code**, in a "Bash console":
   ```bash
   git clone https://github.com/<owner>/<repo>.git crud
   cd crud
   mkvirtualenv --python=python3.10 pfe
   pip install -r requirements.txt
   ```
3. **Settings**: `cp deploy/env.example .env`, then edit `.env`
   (secret key, account name).
4. **Database and static files**:
   ```bash
   python manage.py migrate
   python manage.py collectstatic --noinput
   python manage.py seed_demo        # demo accounts only, never real data
   python manage.py seed_showcase
   ```
5. **Web tab** → "Add a new web app" → *Manual configuration* → Python 3.10.
   - *Virtualenv*: `/home/<account>/.virtualenvs/pfe`
   - *WSGI configuration file*: replace its content with
     [`deploy/pythonanywhere_wsgi.py`](deploy/pythonanywhere_wsgi.py)
     (put the account name in it).
   - *Static files*: URL `/static/` → directory `/home/<account>/crud/staticfiles`.
     **Do not** add a mapping for `/media/`: uploaded CVs must stay behind sign-in.
   - *Security*: turn on "Force HTTPS".
6. **Reload** the web app, then open `https://<account>.pythonanywhere.com/sante/`.

## Updating the site

```bash
cd ~/crud && git pull
workon pfe && pip install -r requirements.txt
python manage.py migrate && python manage.py collectstatic --noinput
```
Then press **Reload** in the Web tab.

## Backups

The whole database is one file. Copy it before each update:
```bash
cp ~/crud/db.sqlite3 ~/backups/db-$(date +%F).sqlite3
```

## AI models in production

The AI features (items 24–34) work without any download: they fall back to
TF-IDF (scikit-learn) or to plain rules. The optional `sentence-transformers`
model (`requirements-ai.txt`) is too large for the free PythonAnywhere disk
quota, so leave `PFE_IA_EMBEDDINGS=0` there.

AI tasks run in the background. On the free plan, keep the default
`PFE_IA_MODE=thread` (a background thread in the web process). On a paid plan,
set `PFE_IA_MODE=worker` and add an « Always-on task »:

```bash
cd ~/crud && ~/.virtualenvs/pfe/bin/python manage.py ia_worker
```

After the first deploy, analyse the existing data once with
`python manage.py ia_indexer`. Old finished tasks can be removed with
`python manage.py ia_purger` (daily scheduled task).
