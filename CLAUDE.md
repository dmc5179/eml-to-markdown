# eml-to-markdown

EML-to-Markdown converter for AI tool consumption. Single Python file, no external dependencies.

## Project structure

| File | Purpose |
|------|---------|
| `eml2md.py` | Main converter script (CLI entry point + library) |
| `eml2md.sh` | Original bash prototype (superseded by eml2md.py) |
| `README.md` | User-facing documentation |

## Architecture

The converter has three stages, all in `eml2md.py`:

1. **MIME parsing** (`convert_eml`) — Uses `email.message_from_binary_file` with
   `email.policy.default` to parse the EML. Walks multipart structure to find the
   `text/html` body (prefers HTML over `text/plain`). Extracts Subject, From, To,
   Date, and Cc headers — the policy auto-unfolds multi-line headers.

2. **HTML-to-Markdown** (`EmailHTMLToMarkdown`) — Custom `HTMLParser` subclass that
   produces Markdown directly, without pandoc. Key design decisions:
   - **Void element tracking**: HTML void tags (meta, br, img, etc.) must not
     increment the skip-depth counter, or the counter never returns to zero and
     the entire body gets skipped. This was the hardest bug to find.
   - **Hidden element detection**: Matches `display:none` and `visibility:hidden`,
     plus the preheader pattern (`height:0` + `overflow:hidden`). Does NOT match
     `font-size:0` — that's a CSS inline-block layout hack, not hiding.
   - **Google redirect unwrapping**: URLs matching `google.com/url?q=` are decoded
     to their real destination.
   - **Link deduplication**: When link text equals the URL, outputs just the URL
     instead of `[url](url)`.

3. **Boilerplate stripping** (`get_markdown`) — Regex finds the first boilerplate
   phrase (Google Calendar footer, RSVP buttons, notification disclaimers) and
   truncates everything from that point. Runs on the final Markdown text, so
   patterns must account for `[text](url)` link syntax around boilerplate phrases.

## Key patterns to preserve

- The `VOID_TAGS` frozenset must stay in sync with the HTML spec's list of void
  elements. Missing one causes the skip-depth bug described above.
- Boilerplate patterns are Gmail/Google Calendar specific. Other email providers
  will need their own patterns added to `BOILERPLATE_RE`.
- The `email.policy.default` policy is essential — it handles header unfolding,
  charset decoding, and content transfer decoding (base64, quoted-printable)
  automatically. Using the older `email.policy.compat32` breaks header extraction.

## Testing

```bash
# Basic conversion test
python3 eml2md.py Invitation.eml /tmp/test.md
cat /tmp/test.md

# Verify output is clean (no raw headers, no base64, no HTML tables)
grep -c "Received:" /tmp/test.md    # should be 0
grep -c "DKIM-Signature" /tmp/test.md  # should be 0
grep -c "<table" /tmp/test.md       # should be 0
```

## Common modifications

**Adding new boilerplate patterns**: Add alternation to `BOILERPLATE_RE` in
`EmailHTMLToMarkdown`. The regex runs on Markdown text, so links look like
`[text](url)` not `<a href="url">text</a>`.

**Supporting new email providers**: The HTML parser is generic. Provider-specific
issues usually show up as boilerplate not being stripped or hidden elements
leaking through. Add patterns to `BOILERPLATE_RE`, `HIDDEN_STYLES`, or
`PREHEADER_STYLES` as needed.

**Extracting attachments**: The MIME walker in `convert_eml` already iterates all
parts. Filter by content type and `get_filename()` to save attachments alongside
the Markdown output.
