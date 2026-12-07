# job-feed-starter (practice repo for a hiring task)

A small Python job feed. `jobfeed/feed.py` cleans `data/jobs.json` (325 fictional posts) into a fresher-only feed.
Run the tests: `pip install pytest && pytest -q`. Three tests fail today. See `ISSUE.md`.

## Run the API
```
pip install -r requirements.txt
python app.py                      # http://127.0.0.1:5000/jobs?city=Pune&q=analyst
gunicorn app:app                   # production
```
Deploy: push to GitHub, then create a Web Service on Render (build `pip install -r requirements.txt`, start `gunicorn app:app`) or import the repo into Vercel (Flask is detected from `app.py`).
