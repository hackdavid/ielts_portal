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

## Levels, stages and daily tasks

- **Level** comes from XP. Every answer earns some; harder and better answers earn more, repeats
  of the same question less, a full mock 100 extra.
- **Stage** (Starter, Explorer, Builder, Climber, Challenger, Expert, Master) comes from skill:
  overall skill, no weak section, question types tried, full mocks finished. It never goes down.
- **Daily tasks**: three a day from the student's own gaps and assigned mocks. 30 XP each, 40 for all.

Numbers and names are at the top of `analytics/levels.py`. Everything is calculated from stored
answers; `manage.py populate` fills it in for older results.

## Roles

| Role | Who | Home | Can do |
|------|-----|------|--------|
| Admin | You (superuser) | `/manage/` | Add and pause clients, seats, premium mocks, client admins; open any client's dashboard; `/admin/` for questions, times and marking |
| Client | Consultancy, school, teacher | `/client/` | Invite students, build and assign mocks, set practice rules, review answers, give feedback, export results, branding |
| Student | Belongs to one client | `/dashboard/` | Practice, mocks, path, insights |

- Someone who signs up on the website without an invitation joins the **default client** ("IELTS
  Portal"), which you run. It can't be paused.
- An invited person joins that client at the next sign-in. No email is sent.
- A student has one client at a time. When access is removed they return to the default client.
  A client sees tests only from its current students, taken while with that client.
- Pausing a client locks out its staff and students. Nothing is deleted.

What a client controls:

- **Mock tests**: number of questions, minutes and difficulty for each skill. Questions can be
  previewed, swapped, added and removed. Question sets can't be split, so the total can differ slightly.
- **Assign**: to one student, several, or everyone, with a due date and note. A client's own mocks
  are visible only to students who have them. **Settings** can hide ready-made mocks too.
- **Practice rules**: difficulty range and question sets per skill, for everyone or one student.

## Test and production servers

`scripts/start_server.py` updates the database, loads content, collects static files and serves with
gunicorn (waitress on Windows). `docker compose up --build` does the same with PostgreSQL.

| Variable | |
|------|------|
| `DJANGO_SECRET_KEY` | Required. Long and random |
| `DJANGO_ALLOWED_HOSTS` | Your domain names, comma separated |
| `DATABASE_URL` | `postgres://user:pass@host/db`. SQLite if empty |
| `INSECURE_HTTP=1` | Test server without HTTPS. The microphone then works only on `localhost` |
| `PASSWORD_LOGIN=1`, `DEMO_USERS=1` | Demo logins. Test servers only |
| `FIREBASE_*` | Google sign-in. Add your domain in Firebase → Authorized domains |
| `PORT`, `WEB_CONCURRENCY` | Default 8000 and 3 workers |

For a public site: leave out the test variables, run `manage.py createsuperuser` once, and put HTTPS
in front (browsers allow the microphone only on secure pages). Keep `media/` on a persistent disk or
set `R2_*`. Back up the database and `media/`. Failed sign-ins are limited per process unless a
shared Django cache is configured.
