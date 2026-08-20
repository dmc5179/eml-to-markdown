#!/usr/bin/env python3
"""Convert .eml files to clean Markdown optimized for AI tool consumption."""

import argparse
import email
import email.policy
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote


class EmailHTMLToMarkdown(HTMLParser):
    """Converts email HTML to Markdown, stripping layout noise and boilerplate."""

    VOID_TAGS = frozenset({
        "area", "base", "br", "col", "embed", "hr", "img",
        "input", "link", "meta", "param", "source", "track", "wbr",
    })
    SKIP_TAGS = frozenset({"script", "style", "head", "title"})

    HIDDEN_STYLES = re.compile(
        r"display\s*:\s*none|visibility\s*:\s*hidden", re.IGNORECASE
    )
    PREHEADER_STYLES = re.compile(
        r"(?=.*(?:max-height|height)\s*:\s*0)(?=.*overflow\s*:\s*hidden)",
        re.IGNORECASE,
    )
    GOOGLE_REDIRECT = re.compile(
        r"^https?://www\.google\.com/url\?q=(https?[^&]+)"
    )
    BOILERPLATE_RE = re.compile(
        r"(?:"
        r"Invitation from .*Google Calendar|"
        r"You are receiving this email because|"
        r"Forwarding this invitation could|"
        r"Reply\s+for\s+\[?\S+@\S+|"
        r"\[?Yes\]?\(https://calendar\.google\.com/calendar/event\?action=RESPOND"
        r")",
        re.IGNORECASE,
    )

    def __init__(self):
        super().__init__()
        self.output: list[str] = []
        self._skip_depth = 0
        self._link_href: str | None = None
        self._link_text: list[str] = []
        self._in_link = False
        self._list_depth = 0
        self._bold = False

    def _is_hidden(self, attrs: list[tuple[str, str | None]]) -> bool:
        attr_dict = dict(attrs)
        if attr_dict.get("aria-hidden") == "true":
            return True
        style = attr_dict.get("style", "") or ""
        return bool(
            self.HIDDEN_STYLES.search(style)
            or self.PREHEADER_STYLES.search(style)
        )

    def _clean_url(self, url: str) -> str:
        m = self.GOOGLE_REDIRECT.match(url)
        if m:
            url = unquote(m.group(1))
        return url

    def handle_starttag(self, tag, attrs):
        if self._skip_depth > 0:
            if tag not in self.VOID_TAGS:
                self._skip_depth += 1
            return

        if tag in self.SKIP_TAGS or self._is_hidden(attrs):
            self._skip_depth = 1
            return

        attr_dict = dict(attrs)

        if tag == "img":
            w, h = attr_dict.get("width", ""), attr_dict.get("height", "")
            if w == "1" or h == "1" or not attr_dict.get("src"):
                return
            alt = attr_dict.get("alt", "")
            if alt:
                self.output.append(alt)
            return

        if tag == "a":
            href = attr_dict.get("href", "")
            if href:
                self._link_href = self._clean_url(href)
                self._link_text = []
                self._in_link = True
            return

        if tag == "br":
            self.output.append("\n")
        elif tag == "hr":
            self.output.append("\n---\n")
        elif tag in ("b", "strong"):
            self._bold = True
            self.output.append("**")
        elif tag in ("i", "em"):
            self.output.append("*")
        elif tag in ("h1", "h2", "h3", "h4", "h5", "h6"):
            self.output.append("\n" + "#" * int(tag[1]) + " ")
        elif tag in ("p", "div"):
            self.output.append("\n\n")
        elif tag == "li":
            self.output.append(
                "\n" + "  " * max(0, self._list_depth - 1) + "- "
            )
        elif tag in ("ul", "ol"):
            self._list_depth += 1
            self.output.append("\n")

    def handle_endtag(self, tag):
        if self._skip_depth > 0:
            self._skip_depth -= 1
            return

        if tag == "a" and self._in_link:
            text = "".join(self._link_text).strip()
            href = self._link_href
            self._in_link = False
            self._link_href = None
            if text and href:
                if text == href or text == href.rstrip("/"):
                    self.output.append(text)
                else:
                    self.output.append(f"[{text}]({href})")
            elif text:
                self.output.append(text)
        elif tag in ("b", "strong") and self._bold:
            self._bold = False
            self.output.append("**")
        elif tag in ("i", "em"):
            self.output.append("*")
        elif tag in ("h1", "h2", "h3", "h4", "h5", "h6"):
            self.output.append("\n")
        elif tag in ("ul", "ol"):
            self._list_depth = max(0, self._list_depth - 1)
            self.output.append("\n")
        elif tag == "p":
            self.output.append("\n")

    def handle_data(self, data):
        if self._skip_depth > 0:
            return
        if self._in_link:
            self._link_text.append(data)
        else:
            self.output.append(data)

    def get_markdown(self) -> str:
        text = "".join(self.output)

        m = self.BOILERPLATE_RE.search(text)
        if m:
            text = text[: m.start()]

        text = re.sub(r"[ \t]+", " ", text)
        text = re.sub(r" *\n *", "\n", text)
        text = re.sub(r"\n{3,}", "\n\n", text)
        return text.strip()


def convert_eml(eml_path: Path) -> str:
    """Parse an EML file and return clean Markdown."""
    with open(eml_path, "rb") as f:
        msg = email.message_from_binary_file(f, policy=email.policy.default)

    subject = msg.get("Subject", "(no subject)")
    from_addr = msg.get("From", "")
    to_addr = msg.get("To", "")
    date = msg.get("Date", "")
    cc_addr = msg.get("Cc", "")

    html_body = None
    text_body = None

    if msg.is_multipart():
        for part in msg.walk():
            ct = part.get_content_type()
            if ct == "text/html" and html_body is None:
                html_body = part.get_content()
            elif ct == "text/plain" and text_body is None:
                text_body = part.get_content()
    else:
        ct = msg.get_content_type()
        if ct == "text/html":
            html_body = msg.get_content()
        elif ct == "text/plain":
            text_body = msg.get_content()

    if html_body:
        parser = EmailHTMLToMarkdown()
        parser.feed(html_body)
        body_md = parser.get_markdown()
    else:
        body_md = (text_body or "").strip()

    lines = [f"# {subject}"]
    lines.append(f"**From:** {from_addr}  ")
    lines.append(f"**To:** {to_addr}  ")
    if cc_addr:
        lines.append(f"**Cc:** {cc_addr}  ")
    lines.append(f"**Date:** {date}")
    lines.append("")
    lines.append(body_md)
    lines.append("")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(
        description="Convert .eml files to clean Markdown for AI tools."
    )
    parser.add_argument("input", help="Input .eml file path")
    parser.add_argument(
        "output",
        nargs="?",
        default=None,
        help="Output .md file path (default: input with .md extension)",
    )
    args = parser.parse_args()

    eml_path = Path(args.input)
    if not eml_path.exists():
        print(f"Error: {eml_path} not found", file=sys.stderr)
        sys.exit(1)

    output_path = Path(args.output) if args.output else eml_path.with_suffix(".md")

    markdown = convert_eml(eml_path)
    output_path.write_text(markdown)
    print(f"Conversion complete: {output_path}")


if __name__ == "__main__":
    main()
