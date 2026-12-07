"""Verify the frozen public facts against the dated rate paragraphs on ecb.europa.eu."""
import json
from html.parser import HTMLParser
from pathlib import Path
from urllib.request import urlopen


class Paragraphs(HTMLParser):
    def __init__(self):
        super().__init__()
        self.current = None
        self.paragraphs = []

    def handle_starttag(self, tag, attrs):
        if tag == "p":
            self.current = []

    def handle_data(self, data):
        if self.current is not None:
            self.current.append(data)

    def handle_endtag(self, tag):
        if tag == "p" and self.current is not None:
            self.paragraphs.append(" ".join("".join(self.current).split()))
            self.current = None


DATES = {"2025-04-23": {"en": "23 April 2025", "ro": "23 aprilie 2025"},
         "2025-06-11": {"en": "11 June 2025", "ro": "11 iunie 2025"}}
for doc in json.loads(Path(__file__).with_name("sources.json").read_text()):
    parser = Paragraphs()
    with urlopen(doc["url"], timeout=30) as response:
        parser.feed(response.read().decode("utf-8"))
    terms = [v.replace(".", ",") if doc["lang"] == "ro" else v for v in doc["percent"].values()]
    expected = [n + "%" for n in terms] + [DATES[doc["effective"]][doc["lang"]]]
    if not any(all(t in p for t in expected) for p in parser.paragraphs):
        raise SystemExit(f"Review the source paragraph for {doc['id']}")
    print(f"Verified {doc['id']}  {doc['url']}")
