# eml-to-markdown

Convert `.eml` files (exported from Gmail or other email clients) into clean Markdown optimized for use with AI tools like Claude, ChatGPT, or Gemini.

## Why

Raw `.eml` files are full of SMTP headers, DKIM signatures, MIME boundaries, base64-encoded attachments, and HTML layout tables. Feeding them directly to AI tools wastes tokens on noise. This tool extracts just the meaningful content — headers, body text, and links — as clean Markdown.

## Installation

Python 3.10+ is required. All imports are from the Python standard library, so no pip packages are needed. If your system doesn't have Python 3 yet:

```bash
# Fedora / RHEL
sudo dnf install python3

# macOS (with Homebrew)
brew install python3

# Ubuntu / Debian
sudo apt install python3
```

Optionally, make the script executable:

```bash
chmod +x eml2md.py
```

## Usage

```bash
# Convert to same name with .md extension
python3 eml2md.py message.eml

# Specify output path
python3 eml2md.py message.eml output.md

# Make executable and run directly
chmod +x eml2md.py
./eml2md.py message.eml
```

## What it does

1. **Parses MIME structure** using Python's `email` module — properly handles multipart messages, base64/quoted-printable encoding, and folded headers
2. **Extracts the HTML body** (falls back to text/plain if no HTML part exists)
3. **Converts HTML to Markdown** with a purpose-built parser that:
   - Strips layout tables, hidden elements, and CSS used for email rendering
   - Preserves semantic content: headings, paragraphs, links, lists, bold/italic
   - Unwraps Google redirect URLs to their real destinations
   - Removes tracking pixels and spacer images
4. **Strips email boilerplate** — Google Calendar footers, RSVP buttons, notification disclaimers
5. **Outputs clean Markdown** with Subject, From, To, Date (and Cc when present) as a header block

## Example output

```markdown
# Re: Q4 Planning Review
**From:** Jane Smith <jane@example.com>
**To:** Dan Clark <dan@example.com>
**Date:** Thu, 20 Aug 2026 11:00:02 +0000

Here are the slides from today's review meeting.

Please take a look at the [planning doc](https://docs.google.com/...) 
before Friday's follow-up.
```

## Limitations

- Attachments (PDFs, images, ICS files) are not extracted — only the email body
- Designed primarily for Gmail-exported `.eml` files; other email clients may produce different HTML structures
- The boilerplate detection targets Google Calendar and Gmail patterns specifically
