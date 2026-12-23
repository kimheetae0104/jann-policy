"""게시 전 점검: 태그 짝, 내부 링크, 필수 문장, 남으면 안 되는 옛 문장, 한국어·영어 구성."""
import os
import re
import unittest
from html.parser import HTMLParser

VOID = {"meta", "link", "br", "img", "hr", "input"}
MUST = {
    "privacy.html": ["사진은 전송하지 않습니다", "해시", "개인정보의 국외 이전", "dpo@cloudflare.com", "privacy@openai.com",
                     "쿠팡 파트너스", "파기 방법", "담당 부서: Jann 개인정보 보호 담당", "2026년 12월 23일"],
    "privacy-en.html": ["Photos are not sent", "hashes", "Overseas transfer", "dpo@cloudflare.com", "privacy@openai.com",
                        "Coupang Partners", "How data is destroyed", "Department: Jann Privacy", "December 23, 2026"],
    "terms.html": ["일정액의 수수료를 제공받습니다", "월 15회", "2026년 12월 23일"],
    "terms-en.html": ["receives a commission", "15 AI recipe generations", "December 23, 2026"],
}
STALE = ["식재료 이름과 사진이 OpenAI", "ingredient names and photos are sent", "별도로 저장하지 않음", "(not stored)",
         "AI 사진 인식", "AI photo recognition", "GPT-4o"]


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.stack, self.count, self.errors = [], {}, []

    def handle_starttag(self, tag, attrs):
        self.count[tag] = self.count.get(tag, 0) + 1
        href = dict(attrs).get("href") or ""
        if href and not re.match(r"(https?:|mailto:|#|data:)", href) and not os.path.exists(href.split("#")[0]):
            self.errors.append(f"없는 링크 {href}")
        if tag not in VOID:
            self.stack.append(tag)

    def handle_endtag(self, tag):
        if tag in VOID:
            return
        if not self.stack or self.stack.pop() != tag:
            self.errors.append(f"태그 짝이 안 맞음 </{tag}> {self.getpos()}")


PAGES = ["index.html", "opensource.html", *MUST]


def read(name):
    with open(name, encoding="utf-8") as f:
        return f.read()


def parse(name):
    page = Page()
    page.feed(read(name))
    return page


class PolicyTest(unittest.TestCase):
    def test_tags_and_links(self):
        for name in PAGES:
            with self.subTest(name):
                page = parse(name)
                self.assertEqual((page.errors, page.stack), ([], []))

    def test_required_sentences(self):
        for name, sentences in MUST.items():
            text = read(name)
            for sentence in sentences:
                with self.subTest(name, sentence=sentence):
                    self.assertIn(sentence, text)

    def test_no_stale_sentences(self):
        for name in MUST:
            text = read(name)
            for sentence in STALE:
                with self.subTest(name, sentence=sentence):
                    self.assertNotIn(sentence, text)

    def test_korean_and_english_have_same_structure(self):
        for ko, en in (("privacy.html", "privacy-en.html"), ("terms.html", "terms-en.html")):
            with self.subTest(ko):
                a, b = parse(ko).count, parse(en).count
                self.assertEqual({t: a.get(t) for t in ("h2", "h3", "li")}, {t: b.get(t) for t in ("h2", "h3", "li")})


if __name__ == "__main__":
    unittest.main()
