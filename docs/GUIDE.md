# Guide

## Setting the time of a mock test

Admin → **Mock packs** → click the time in the "Time" column.

- Leave a box empty to use the exam standard. "Extra time (+25%)" and "Half length" fill the boxes.
- "Use standard times" removes every change for that mock.
- Changes apply to attempts that start afterwards. A test in progress keeps its time.
- To change the standard for all mocks of one exam: Admin → **Exams** → exam → "Set standard times".

| Exam | Listening | Reading | Writing | Speaking |
|---|---|---|---|---|
| IELTS | 30 + 2 min check | 60 | 60 | 14 |
| PTE Academic | 35 | 28 | 40 | 40 |
| PTE Core | 30 | 32 | 29 | 28 |

PTE publishes a range for each part (Academic: 76–84, 22–30 and 31–39 minutes); the defaults
sit inside it. Both exams use the same format worldwide, Nepal included. Times and dates are
shown in the student's own time zone, Asia/Kathmandu by default (`LOCAL_TIME_ZONE`).

## How marking works

**Reading and Listening**: exact answer keys, with partial credit where the exam gives it.

**Writing**: length, share of the task's key points covered, linking and paragraphs, range of
vocabulary, spelling (offline dictionary) and about 30 grammar rules. PTE length rules apply: an
answer far outside the word range scores zero.

**Speaking**: the browser converts the recording to 16 kHz WAV and the server measures pace,
pauses, time used, pitch movement and background noise in a fraction of a second.

- Sound alone cannot show *which* words were said. When the browser can turn speech into text,
  the words are checked too. When it cannot, criteria that need words (content, vocabulary,
  grammar) are shown as "not assessed" and left out. They are never guessed.
- Answer Short Question is not counted without speech-to-text.
- "Pronunciation" measures clarity of delivery, plus word accuracy when there is text. It does
  not judge individual sounds.

Admin → **Practice settings** → speech to text: *Off*, *On device only* (default; audio stays on
the computer, supported by recent desktop Chrome) or *Browser service* (works in more browsers,
but Chrome sends the audio to Google).

Scores are estimates made by rules. Compare them with a teacher's marks before relying on them.

## Smart practice

Each answer updates a 0–100 skill for its question type. A session then picks weak and unseen
types first, adds reviews that are due (1, 3, 7, 14, 30 days) and chooses questions the student
should get right about 70% of the time. Length and success rate are in **Practice settings**.
Code: `analytics/adaptive.py`.

## Institutes

Teachers invite and remove students, see each student's skills, listen to recordings and leave
feedback. They see only work done while the student was in their institute. Seat limits and
unlocked mocks are set in Admin → **Tenants**.

## Production

```bash
uv sync --extra postgres --extra server --no-dev
export DJANGO_SETTINGS_MODULE=config.settings.prod DJANGO_SECRET_KEY=... \
       DJANGO_ALLOWED_HOSTS=example.com DATABASE_URL=postgres://user:pass@host/db \
       FIREBASE_PROJECT_ID=... FIREBASE_WEB_API_KEY=... FIREBASE_AUTH_DOMAIN=... FIREBASE_APP_ID=...
uv run python manage.py migrate
uv run python manage.py populate          # no --demo-users here
uv run python manage.py createsuperuser
uv run python manage.py collectstatic --noinput
uv run gunicorn config.wsgi --workers 3   # Windows: waitress-serve config.wsgi:application
```

Put HTTPS in front of it: browsers only allow the microphone on secure pages. Keep the `media/`
folder on a persistent disk, or set the `R2_*` variables. Back up the database and `media/`.
The login rate limit counts per process unless a shared Django cache is configured.
