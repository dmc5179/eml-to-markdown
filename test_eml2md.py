import tempfile
import unittest
from email.message import EmailMessage
from pathlib import Path

from eml2md import convert_eml


class BodySelectionTests(unittest.TestCase):
    def convert(self, message):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "message.eml"
            source.write_bytes(message.as_bytes())
            return convert_eml(source)

    def test_html_attachment_does_not_replace_plain_body(self):
        message = EmailMessage()
        message.set_content("Cover note")
        message.add_attachment("<p>Attached report</p>", subtype="html", filename="report.html")
        output = self.convert(message)
        self.assertIn("Cover note", output)
        self.assertNotIn("Attached report", output)

    def test_attached_email_is_not_the_outer_body(self):
        message = EmailMessage()
        message.set_content("Outer message")
        inner = EmailMessage()
        inner.set_content("<p>Inner message</p>", subtype="html")
        message.add_attachment(inner)
        output = self.convert(message)
        self.assertIn("Outer message", output)
        self.assertNotIn("Inner message", output)

    def test_inline_html_is_still_preferred(self):
        message = EmailMessage()
        message.set_content("Plain alternative")
        message.add_alternative("<p>HTML alternative</p>", subtype="html")
        output = self.convert(message)
        self.assertIn("HTML alternative", output)
        self.assertNotIn("Plain alternative", output)
