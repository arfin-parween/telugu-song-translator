# Telugu Song Translator

Translates Telugu song lyrics into English with their exact meaning. It's a translation, not a loose paraphrase. It uses Claude (`claude-opus-5-5`).

It doesn't just swap words. It:

- fixes common typos in lyrics copied from the internet (`న` → `నా`, `ర` → `రా`, misheard words)
- recognises English written in Telugu script (`ఐఎం నాట్ బాడ్` → "I'm not bad")
- keeps the stanzas, line breaks and tone (a villain stays menacing, a love song stays tender)
- explains mythology, cultural references and wordplay that English loses

## Output

1. **Corrected Telugu**: the lyrics with typos fixed
2. **Line by line**: Telugu | transliteration | literal meaning | natural English
3. **English translation**: the whole song in clean English
4. **Notes**: corrections, references, ambiguous lines

## Setup

```powershell
cd telugu-song-translator
pip install -r requirements.txt

# API key from https://platform.claude.com/keys/api-keys
$env:ANTHROPIC_API_KEY = "sk-ant-..."          # this terminal only
setx ANTHROPIC_API_KEY "sk-ant-..."            # permanent (open a new terminal after)
```

API usage is billed to your Claude Console account (platform.claude.com). That account is separate from a claude.ai subscription and needs its own credits.

## Web UI

```powershell
python app.py
```

Open http://127.0.0.1:5000, paste the lyrics and click **Translate** (or press Ctrl+Enter). The translation streams in as Claude writes it. Tick **Translation only** for the short version, and use **Copy** to copy the result as Markdown.

Set `ANTHROPIC_API_KEY` in the same terminal before you start the app.

## Deploy to Render

[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy?repo=https://github.com/arfin-parween/telugu-song-translator)

The button uses [render.yaml](render.yaml). Render will ask for:

| Variable | What to enter |
|---|---|
| `ANTHROPIC_API_KEY` | Your Claude API key. Every translation on the site is billed to it. |
| `APP_PASSWORD` | A password visitors must enter. Share it only with people you want to use the site. |
| `DAILY_LIMIT` | Most translations allowed per day for the whole site (default 50). |

Notes on the free plan:
- The site sleeps after about 15 minutes with no visitors, so the first visit after that takes 30–60 seconds to load.
- The daily counter resets when the site restarts. It's a safety cap, not exact accounting, so also set a monthly spend limit in the Claude Console (platform.claude.com → Settings → Limits).

## Command line

```bash
# translate a file and print it
python translate.py song.txt

# save to a file
python translate.py song.txt -o my-translation.md

# only the English translation and key notes
python translate.py song.txt --brief
```

Paste the lyrics into a `.txt` file, save it as UTF-8, and pass it in.

## Example

[examples/siddharth-abhimanyu.en.md](examples/siddharth-abhimanyu.en.md) is a checked translation of a Telugu film song, with notes on corrections, mythology and wordplay.
The original lyrics are copyrighted, so they aren't included. `.txt` files in `examples/` are git-ignored, so you can keep your own lyrics there.
