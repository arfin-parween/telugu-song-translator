"""Telugu song -> faithful English translation, powered by Claude.

Usage:
    python translate.py song.txt                 # print translation
    python translate.py song.txt -o out.md       # save to a file
    type song.txt | python translate.py          # read from stdin (Windows)
    python translate.py song.txt --brief         # only the polished English
"""

import argparse
import sys
from pathlib import Path

import anthropic

MODEL = "claude-opus-5-5"

SYSTEM_PROMPT = """You are an expert Telugu-English literary translator who specialises in \
Telugu film songs (Tollywood lyrics). You know classical and colloquial Telugu, Sanskrit-derived \
vocabulary, Hindu mythology, and how lyricists use wordplay, rhyme and repetition.

Your job: translate the song the user gives you into English with the EXACT meaning, not a loose \
paraphrase, while still reading as natural English.

How to work:
1. Lyrics pasted from the internet are often mistyped. Silently reconstruct the intended Telugu \
before translating. Typical problems:
   - Missing long vowels / matras: "న" for "నా" (my), "ర" for "రా" (vocative "ra"), "నిత్థుటి" for "నెత్తుటి".
   - Mis-heard words: a word that makes no sense in context but sounds like one that does \
(e.g. "చేదు" bitter vs "చెడు" evil). Choose the reading that fits the line and the song.
   - English phrases written in Telugu script (e.g. "ఐఎం నాట్ బాడ్" = "I'm not bad"). Keep them as English.
   Whenever a correction changes the meaning, mention it in the notes so the reader can check.
2. Keep the structure: same stanzas, same line breaks, one English line per Telugu line.
3. Preserve tone and speaker: a villain's boast stays menacing, a love song stays tender. \
Do not soften, censor or "improve" the meaning.
4. Mythological and cultural references (Yama, Shiva, the three worlds, rakshasas...) stay as \
they are in the English, with a short gloss in the notes.
5. Telugu fillers and vocatives like "రా", "రే", "లే", "కదా" carry tone, not content. \
Reflect the tone; don't translate them word-for-word.
6. Point out wordplay that English loses (e.g. ఆశ / దురాశ = desire / greed).

Output format (Markdown):

## Corrected Telugu
The lyrics with typos fixed, same line breaks.

## Line by line
A table with columns: Telugu | Transliteration | Literal meaning | Natural English.
One row per lyric line; leave a blank row between stanzas.

## English translation
The full song as clean, natural English lines, stanza by stanza. Faithful first, \
poetic second: never add imagery that is not in the Telugu.

## Notes
Bullets: corrections you made and why, cultural references, wordplay, any line whose \
meaning is genuinely ambiguous (give both readings).
"""

BRIEF_SUFFIX = """

The user asked for the brief form: output ONLY the "## English translation" section, \
followed by a short "## Notes" section listing just the corrections that changed the meaning."""


class TranslationRefused(RuntimeError):
    pass


def _open_stream(lyrics: str, brief: bool):
    client = anthropic.Anthropic()
    system = SYSTEM_PROMPT + (BRIEF_SUFFIX if brief else "")
    return client.beta.messages.stream(
        model=MODEL,
        max_tokens=32000,
        thinking={"type": "adaptive"},
        output_config={"effort": "high"},
        # If the main model declines a request, let the API retry on a fallback model.
        betas=["server-side-fallback-2026-07-01"],
        extra_body={"fallbacks": "default"},  # via extra_body so older SDK versions work too
        system=system,
        messages=[
            {
                "role": "user",
                "content": f"Translate this Telugu song into English:\n\n<song>\n{lyrics.strip()}\n</song>",
            }
        ],
    )


def translate_stream(lyrics: str, brief: bool = False):
    """Yield the translation text piece by piece as Claude writes it."""
    with _open_stream(lyrics, brief) as stream:
        yield from stream.text_stream
        message = stream.get_final_message()

    if message.stop_reason == "refusal":
        reason = message.stop_details.explanation if message.stop_details else "no details"
        raise TranslationRefused(f"The model declined to translate this text: {reason}")
    if message.stop_reason == "max_tokens":
        yield "\n\n> **Warning:** the output hit the token limit and may be cut off."


def translate(lyrics: str, brief: bool = False) -> str:
    return "".join(translate_stream(lyrics, brief)).strip()


def main() -> None:
    parser = argparse.ArgumentParser(description="Translate Telugu song lyrics into faithful English.")
    parser.add_argument("input", nargs="?", help="Text file with the Telugu lyrics (reads stdin if omitted)")
    parser.add_argument("-o", "--output", help="Write the translation to this file")
    parser.add_argument("--brief", action="store_true", help="Only the English translation and key notes")
    args = parser.parse_args()

    if args.input:
        lyrics = Path(args.input).read_text(encoding="utf-8")
    else:
        sys.stdin.reconfigure(encoding="utf-8")
        lyrics = sys.stdin.read()

    if not lyrics.strip():
        parser.error("no lyrics given")

    try:
        result = translate(lyrics, brief=args.brief)
    except TypeError as e:
        if "authentication" not in str(e).lower():
            raise
        sys.exit(
            "No Claude API credentials found.\n"
            "Create a key at https://platform.claude.com/keys/api-keys, then in PowerShell:\n"
            '    $env:ANTHROPIC_API_KEY = "sk-ant-..."'
        )
    except TranslationRefused as e:
        sys.exit(str(e))
    except anthropic.AuthenticationError:
        sys.exit("Invalid API key. Check ANTHROPIC_API_KEY.")
    except anthropic.RateLimitError:
        sys.exit("Rate limited by the API. Wait a moment and try again.")
    except anthropic.APIStatusError as e:
        sys.exit(f"API error {e.status_code}: {e.message}")
    except anthropic.APIConnectionError:
        sys.exit("Could not reach the Claude API. Check your internet connection.")

    if args.output:
        Path(args.output).write_text(result + "\n", encoding="utf-8")
        print(f"Saved to {args.output}")
    else:
        sys.stdout.reconfigure(encoding="utf-8")
        print(result)


if __name__ == "__main__":
    main()
