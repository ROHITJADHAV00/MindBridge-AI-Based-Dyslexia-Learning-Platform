# MindBridge - Learn Beyond Limits (Django version)

(Earlier project name: DysCo. The Django project folder is still called `dysco`; that is fine.)

Frontend: HTML + CSS + Vanilla JavaScript + Bootstrap 5.3.8  
Backend: Python + Django 5.2.20 + Django ORM  
Database: SQLite (`db.sqlite3`, your existing data is kept)

## 1. First-time setup (VS Code terminal, inside this folder)

```
python -m venv venv
venv\Scripts\activate            (Windows)     source venv/bin/activate  (Mac/Linux)
pip install -r requirements.txt
python manage.py migrate         (nothing new to apply - no model changes)
python manage.py runserver
```
Open http://127.0.0.1:8000/

## 2. API keys (.env file - never share it)

Open `.env` (same folder as `manage.py`) and fill what you need. Keys are read by Django only,
never sent to the browser.

| Feature | Variable | Where to get it | Works without it? |
|---|---|---|---|
| AI Quiz Generator | `GEMINI_API_KEY` (`GEMINI_MODEL` optional, default `gemini-3.5-flash`) | aistudio.google.com/apikey (free tier available) | No (clear error is shown) |
| Summarizer | `COHERE_API_KEY` (`COHERE_MODEL` optional) | cohere.com -> API keys | Yes - built-in summarizer is used |
| Speech to Text + Pronunciation game | `DEEPGRAM_API_KEY` (optional `OPENAI_API_KEY` as Whisper fallback) | deepgram.com | No (clear error is shown) |
| Flashcard pictures (Find image, clickable words, object detector) | `UNSPLASH_ID` (Access Key) | unsplash.com/developers | Pictures can still be added by URL |
| Text to Speech, Listening game | none (browser voices) | - | Yes |

If Gemini says the model was not found or your free quota does not cover it, open Google AI Studio, copy the name of a model
your key can use, and put it in `GEMINI_MODEL`. Model names change often.
If Cohere says a model is not found, change `COHERE_MODEL` in `.env` to a model your account offers.
Restart `runserver` after editing `.env`.

## 3. What was added (compared with the original React/Node project)

| Feature | URL | App |
|---|---|---|
| AI Quiz Generator (Google Gemini; from notes, saved in existing Quiz/Question/QuizOption models) | /learning/generate/ | learning |
| Quiz review with explanations after submitting; quiz results also saved to My Progress | /learning/take/<id>/ | learning |
| Summarizer (+ copy, listen, save as note) | /learning/summarizer/ | learning |
| Text to Speech with clickable words (meaning, picture, save as flashcard) | /learning/text-to-speech/ | learning |
| Speech to Text | /learning/speech-to-text/ | learning |
| Listening & Spelling game (3 tries) | /learning/listening-game/ | learning |
| Pronunciation game | /learning/pronunciation-game/ | learning |
| Save game progress (JSON, login + CSRF protected) | /progress/record/ | progress |
| Progress page: average, best, badges, per-game table | /progress/ | progress |
| Flashcard games: Memory Match, Multiple Choice, Word Builder, Category Sort | /flashcards/games/ | flashcards |
| Object detector (webcam, runs in browser) | /flashcards/detector/ | flashcards |
| Picture lookup / save flashcard endpoints | /flashcards/image/<word>/ , /flashcards/api/add/ | flashcards |
| Save note endpoint | /notes/api/add/ | notes |
| Dyslexia-friendly mode (font, spacing, 3 colour themes) - "Reading" menu in navbar | every page | accounts |
| One common navbar on every page; logout link fixed; Home redirects to Dashboard/Login | - | accounts |

No database model was added or changed, so there are **no new migrations**.

## 4. Not copied from the original (and why)

* MediaPipe "hand" mode of the object detector - only the object (coco-ssd) mode was ported.
* The unused `/texttospeech` backend route and `ELEVENLABS_API_KEY` - the original frontend never called them; it used browser voices, as this version does.
* The summary "language" drop-down - the original backend ignored it.

## 5. Run the automated tests

```
python manage.py test
```
(43 tests; external AI services are mocked, so no keys are needed for the tests.)

## 6. Security notes

* `.env` is listed in `.gitignore`. Regenerate any key that was ever shared or uploaded.
* Every data page and JSON endpoint requires login and only returns the logged-in user's own data.
* All POST requests use Django CSRF protection (`X-CSRFToken` header from JavaScript).
* Before putting the site online: set a new `SECRET_KEY`, `DEBUG = False`, and `ALLOWED_HOSTS`.
