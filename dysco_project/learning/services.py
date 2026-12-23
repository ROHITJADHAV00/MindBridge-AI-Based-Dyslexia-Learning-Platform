
"""AI service helpers for the Learning app.

Providers:
  * Quiz generation -> Google Gemini (English + Marathi)
  * Summarizer -> Cohere with local fallback
  * Speech-to-Text -> Deepgram, optional OpenAI Whisper fallback
"""

import json
import math
import re

import requests
from django.conf import settings


GEMINI_URL = 'https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent'
COHERE_CHAT_URL = 'https://api.cohere.ai/v1/chat'
DEEPGRAM_URL = 'https://api.deepgram.com/v1/listen'
OPENAI_TRANSCRIBE_URL = 'https://api.openai.com/v1/audio/transcriptions'

QUIZ_TYPES = ('multiple-choice', 'summary-comprehension')

DEEPGRAM_LANGUAGES = {
    'en', 'es', 'fr', 'de', 'it', 'pt', 'nl', 'ru', 'zh', 'ja', 'ko', 'ar',
    'hi', 'tr', 'pl', 'sv', 'da', 'no', 'fi', 'uk', 'cs', 'sk', 'bg', 'hr',
    'sl', 'et', 'lv', 'lt', 'el', 'he', 'th', 'vi', 'id',
}


class AIServiceError(Exception):
    """Raised when an AI call cannot be completed."""

    def __init__(self, message, status=500):
        super().__init__(message)
        self.message = message
        self.status = status


# ------------------------------------------------------------------
# QUIZ GENERATION (Google Gemini - English + Marathi)
# ------------------------------------------------------------------

def build_quiz_prompt(content, question_count, quiz_type):
    content = (content or '').strip()[:2000]

    if quiz_type == 'summary-comprehension':
        task = (
            'Create comprehension questions testing understanding, '
            'inference and application.'
        )
    else:
        task = (
            'Create important multiple-choice questions testing '
            'concepts, understanding and application.'
        )

    return f"""
You are an expert bilingual English and Marathi teacher.

TASK: {task}

Generate exactly {question_count} questions from the study notes.

LANGUAGE RULES:
1. Every question must contain English and Marathi.
2. All four options must contain English and Marathi.
3. Correct answer and explanation must contain both languages.
4. Use natural Marathi in Devanagari script. Do NOT use Hindi.
5. Keep English and Marathi meanings equivalent.
6. Exactly one option must be correct.
7. Keep questions, options and explanations concise.
8. Return valid JSON only. No Markdown.

Use this structure:

[
 {{
  "question": "English: Question\\nमराठी: प्रश्न",
  "options": [
   {{"text": "English: Option A\\nमराठी: पर्याय अ", "isCorrect": true}},
   {{"text": "English: Option B\\nमराठी: पर्याय ब", "isCorrect": false}},
   {{"text": "English: Option C\\nमराठी: पर्याय क", "isCorrect": false}},
   {{"text": "English: Option D\\nमराठी: पर्याय ड", "isCorrect": false}}
  ],
  "correctAnswer": "English: Answer\\nमराठी: उत्तर",
  "difficulty": "easy",
  "explanation": "English: Explanation\\nमराठी: स्पष्टीकरण"
 }}
]

Study Notes:
{content}
"""


def extract_json(text):
    """Extract JSON array/object from Gemini response."""

    if not text or not isinstance(text, str):
        return None

    match = re.search(r'(\[|\{)[\s\S]*(\]|\})', text)
    candidate = match.group(0) if match else text

    try:
        return json.loads(candidate)

    except ValueError:
        cleaned = candidate.replace('```json', '').replace('```', '')
        cleaned = re.sub(r',\s*([\]}])', r'\1', cleaned).strip()

        try:
            return json.loads(cleaned)
        except ValueError:
            return None


def normalize_questions(parsed):
    """Normalize bilingual questions and answer options."""

    if isinstance(parsed, dict):
        parsed = parsed.get('questions') or [parsed]

    if not isinstance(parsed, list):
        return []

    questions = []

    for item in parsed:
        if not isinstance(item, dict):
            continue

        question_text = str(item.get('question') or '').strip()
        raw_options = item.get('options')

        if not question_text or not isinstance(raw_options, list):
            continue

        options = []

        for opt in raw_options:

            if isinstance(opt, str):
                text = opt.strip()
                correct = False

            elif isinstance(opt, dict):
                text = str(opt.get('text') or '').strip()
                correct = bool(
                    opt.get('isCorrect', opt.get('is_correct', False))
                )

            else:
                continue

            if text:
                options.append({
                    'text': text[:1000],
                    'is_correct': correct
                })

        if len(options) < 2:
            continue

        correct_answer = str(
            item.get('correctAnswer')
            or item.get('correct_answer')
            or ''
        ).strip()

        if not any(o['is_correct'] for o in options) and correct_answer:
            for option in options:
                if option['text'].lower() == correct_answer.lower():
                    option['is_correct'] = True
                    break

        marked = [o for o in options if o['is_correct']]

        if not marked:
            continue

        # Keep only one correct option.
        for option in marked[1:]:
            option['is_correct'] = False

        correct_text = next(
            o['text'] for o in options if o['is_correct']
        )

        difficulty = str(item.get('difficulty') or 'medium').lower()

        if difficulty not in ('easy', 'medium', 'hard'):
            difficulty = 'medium'

        questions.append({
            'question': question_text[:2000],
            'options': options[:4],
            'correct_answer': correct_text,
            'explanation': str(
                item.get('explanation') or ''
            ).strip()[:2000],
            'difficulty': difficulty,
        })

    return questions


def _gemini_text(data):
    """Extract text from the first Gemini candidate."""

    try:
        parts = data['candidates'][0]['content']['parts']

    except (KeyError, IndexError, TypeError):
        return ''

    return ''.join(
        part.get('text', '')
        for part in parts
        if isinstance(part, dict) and not part.get('thought')
    )


def generate_quiz_questions(
    content,
    question_count=3,
    quiz_type='multiple-choice'
):
    """Generate English + Marathi quiz questions using Gemini."""

    key = getattr(settings, 'GEMINI_API_KEY', '')

    if not key:
        raise AIServiceError(
            'Gemini API key is missing. Add GEMINI_API_KEY to .env.',
            status=503
        )

    if not content or not str(content).strip():
        raise AIServiceError(
            'Study note content is empty.',
            status=400
        )

    try:
        question_count = int(question_count)
    except (TypeError, ValueError):
        question_count = 3

    question_count = max(1, min(question_count, 10))

    model = (
        getattr(settings, 'GEMINI_MODEL', '')
        or 'gemini-3.5-flash'
    )

    prompt = build_quiz_prompt(
        content,
        question_count,
        quiz_type
    )

    payload = {
        'systemInstruction': {
            'parts': [{
                'text': (
                    'Return valid JSON only. Generate bilingual '
                    'English and Marathi questions, options and explanations.'
                )
            }]
        },

        'contents': [{
            'role': 'user',
            'parts': [{'text': prompt}]
        }],

        'generationConfig': {
            'temperature': 0.1,
            'maxOutputTokens': 4096,
            'responseMimeType': 'application/json',
        },
    }

    try:
        resp = requests.post(
            GEMINI_URL.format(model=model),
            json=payload,
            timeout=(10, 180),
            headers={
                'x-goog-api-key': key,
                'Content-Type': 'application/json',
            }
        )

    except requests.Timeout:
        raise AIServiceError(
            'Gemini is taking too long to respond. Please try again.',
            status=504
        )

    except requests.RequestException as exc:
        raise AIServiceError(
            f'Could not reach Gemini: {exc}',
            status=502
        )

    if resp.status_code in (400, 401, 403):
        raise AIServiceError(
            'Gemini rejected the request. Check your API key and API access.',
            status=502
        )

    if resp.status_code == 404:
        raise AIServiceError(
            f'Gemini model "{model}" was not found. Check GEMINI_MODEL.',
            status=502
        )

    if resp.status_code == 429:
        raise AIServiceError(
            'Gemini free quota or rate limit reached. Try again later.',
            status=429
        )

    if not resp.ok:
        raise AIServiceError(
            f'Gemini returned error ({resp.status_code}).',
            status=502
        )

    try:
        raw = _gemini_text(resp.json())

    except (ValueError, KeyError, TypeError):
        raw = ''

    if not raw:
        raise AIServiceError(
            'Gemini returned an empty response. Please try again.',
            status=502
        )

    questions = normalize_questions(
        extract_json(raw)
    )

    if not questions:
        raise AIServiceError(
            'Gemini did not return a valid bilingual quiz.',
            status=502
        )

    return questions[:question_count]


# ------------------------------------------------------------------
# SUMMARIZER (Cohere with local fallback)
# ------------------------------------------------------------------

def local_summarize(text):
    """Pick the most important third of the sentences."""

    sentences = [
        sentence.strip()
        for sentence in re.findall(r'[^.!?]+[.!?]+', text)
    ] or [text.strip()]

    target = max(1, math.ceil(len(sentences) / 3))

    freq = {}

    for word in re.findall(r'\b\w+\b', text.lower()):
        if len(word) > 3:
            freq[word] = freq.get(word, 0) + 1

    scored = []

    for idx, sentence in enumerate(sentences):
        words = [
            word for word in re.findall(r'\b\w+\b', sentence.lower())
            if len(word) > 3
        ]

        score = sum(
            freq.get(word, 0) for word in words
        ) / (len(words) or 1)

        scored.append((score, idx, sentence))

    top = sorted(
        scored,
        key=lambda item: item[0],
        reverse=True
    )[:target]

    top.sort(key=lambda item: item[1])

    summary = ' '.join(
        sentence for _, _, sentence in top
    )

    return summary or text[:max(1, len(text) // 3)]


def summarize_text(text):
    """Return (summary, source, warning)."""

    key = getattr(settings, 'COHERE_API_KEY', '')
    warning = ''

    if key and len(key) > 20:

        try:
            resp = requests.post(
                COHERE_CHAT_URL,
                timeout=25,
                headers={
                    'Authorization': f'Bearer {key}',
                    'Content-Type': 'application/json',
                },
                json={
                    'model': settings.COHERE_MODEL,
                    'message': (
                        'Summarize this text to one-third of its length, '
                        'keeping key ideas:\n\n'
                        f'{text}'
                    )
                }
            )

            if resp.ok:
                summary = (
                    resp.json().get('text') or ''
                ).strip()

                if summary:
                    return summary, 'cohere', ''

                warning = 'Cohere returned an empty answer.'

            else:
                warning = f'Cohere error ({resp.status_code}).'

        except (requests.RequestException, ValueError) as exc:
            warning = f'Cohere could not be reached: {exc}'

        warning += ' Used the built-in summarizer instead.'

    return local_summarize(text), 'local', warning


# ------------------------------------------------------------------
# SPEECH-TO-TEXT (Deepgram, optional Whisper fallback)
# ------------------------------------------------------------------

def _clean_mime(mimetype):
    return (
        (mimetype or 'audio/webm').split(';')[0].strip()
        or 'audio/webm'
    )


def _deepgram(audio_bytes, mimetype, language, key):

    params = {'smart_format': 'true'}

    if language in DEEPGRAM_LANGUAGES:
        params['language'] = language
    else:
        params['detect_language'] = 'true'

    resp = requests.post(
        DEEPGRAM_URL,
        params=params,
        data=audio_bytes,
        timeout=60,
        headers={
            'Authorization': f'Token {key}',
            'Content-Type': _clean_mime(mimetype),
        }
    )

    if not resp.ok:
        raise AIServiceError(
            f'Deepgram error ({resp.status_code}).',
            status=502
        )

    try:
        return resp.json()['results']['channels'][0]['alternatives'][0]['transcript']

    except (ValueError, KeyError, IndexError, TypeError):
        return ''


def _whisper(audio_bytes, mimetype, filename, language, key):

    data = {'model': 'whisper-1'}

    if language:
        data['language'] = language

    resp = requests.post(
        OPENAI_TRANSCRIBE_URL,
        headers={'Authorization': f'Bearer {key}'},
        data=data,
        timeout=90,
        files={
            'file': (
                filename or 'audio.webm',
                audio_bytes,
                _clean_mime(mimetype)
            )
        }
    )

    if not resp.ok:
        raise AIServiceError(
            f'OpenAI transcription error ({resp.status_code}).',
            status=502
        )

    try:
        return resp.json().get('text', '')

    except ValueError:
        return ''


def transcribe_audio(
    audio_bytes,
    mimetype,
    filename,
    language='en'
):
    """Transcribe audio using Deepgram or optional Whisper fallback."""

    dg_key = getattr(settings, 'DEEPGRAM_API_KEY', '')
    oa_key = getattr(settings, 'OPENAI_API_KEY', '')

    if not dg_key and not oa_key:
        raise AIServiceError(
            'Speech-to-text key is missing. Add DEEPGRAM_API_KEY to .env.',
            status=503
        )

    transcript = ''
    last_error = None

    if dg_key:

        try:
            transcript = _deepgram(
                audio_bytes,
                mimetype,
                language,
                dg_key
            )

            if not transcript:
                transcript = _deepgram(
                    audio_bytes,
                    mimetype,
                    '',
                    dg_key
                )

        except (AIServiceError, requests.RequestException) as exc:
            last_error = exc

    if not transcript and oa_key:

        try:
            transcript = _whisper(
                audio_bytes,
                mimetype,
                filename,
                language,
                oa_key
            )

        except (AIServiceError, requests.RequestException) as exc:
            last_error = exc

    if not transcript:

        if last_error is not None:
            message = (
                getattr(last_error, 'message', None)
                or 'The speech service could not be reached.'
            )

            raise AIServiceError(
                message,
                status=getattr(last_error, 'status', 502)
            )

        raise AIServiceError(
            'No speech was recognised. Please speak clearly and try again.',
            status=422
        )

    return transcript.strip()
