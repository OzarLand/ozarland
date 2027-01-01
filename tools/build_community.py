#!/usr/bin/env python3
"""Write the pages of the community from GitHub: /questions/ (issues and their answers) and /discussions/.

    python3 tools/build_community.py            read GitHub, write the two pages
    python3 tools/build_community.py --test     check the filter of the HTML, without the network

The pages are not committed: the workflow `pages` writes them before each publication, when an issue, a discussion or an
answer changes in this repository, and every hour for the Academy. A question, an answer or a discussion deleted on
GitHub leaves the site the same way. GITHUB_TOKEN is used when it is set, to read public content only.

Everything read here is written by anybody: names and titles are escaped, and the HTML that GitHub renders goes through
a list of allowed tags. Pictures become links, so the page asks nothing from another site.
"""
import argparse
import html
import json
import os
import re
import sys
import urllib.request
from html.parser import HTMLParser

from build_path import SITE, page

API = "https://api.github.com/repos/"
HOME_REPO = "OzarLand/ozarland"
# Where questions are read, and how a question is recognised there.
# Modules that left the Academy: their questions stay on GitHub, and leave the page.
REMOVED = {"Quick lab", "OKD OpenStack lab"}
# Addresses of those modules in older answers: the words stay, the link goes.
GONE = ("https://academy.ozarland.com/okd/", "https://academy.ozarland.com/lab/")
QUESTIONS = {HOME_REPO: lambda i: "kind/question" in labels(i), "OzarLand/ozarland-academy": lambda i: i["title"].startswith("Question")}
e = html.escape

KEEP = {"p", "br", "hr", "a", "code", "pre", "strong", "b", "em", "i", "del", "ul", "ol", "li", "blockquote", "table", "thead",
        "tbody", "tr", "th", "td", "sup", "sub", "kbd"}
VOID = {"br", "hr"}
DROP = {"script", "style", "svg", "iframe", "object", "template", "title", "textarea", "select", "button", "math"}
HEADINGS = {f"h{n}" for n in range(1, 7)}


class Filter(HTMLParser):
    """Keeps the allowed tags, without their attributes, and web addresses in links. The rest becomes text or nothing."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out, self.open, self.dropped = [], [], []

    def handle_starttag(self, tag, attributes):
        attributes = dict(attributes)
        if self.dropped or tag in DROP:
            if tag in DROP:
                self.dropped.append(tag)
            return
        if tag == "img":
            self.out.append(e(f"[picture: {attributes.get('alt') or 'see it on GitHub'}]"))
            return
        if tag == "input":
            self.out.append("☑ " if "checked" in attributes else "☐ ")
            return
        name = "h4" if tag in HEADINGS else tag
        if name not in KEEP and name != "h4":
            return
        extra = ""
        if name == "a":
            url = attributes.get("href") or ""
            if not re.match(r"https?://", url):
                return
            if url.startswith(GONE):
                return
            extra = f' href="{e(url)}" rel="nofollow ugc"'
        self.out.append(f"<{name}{extra}>")
        if name not in VOID:
            self.open.append(name)

    def handle_startendtag(self, tag, attributes):
        if tag not in DROP:
            self.handle_starttag(tag, attributes)
            if tag not in VOID:
                self.handle_endtag(tag)

    def handle_endtag(self, tag):
        if self.dropped:
            if tag == self.dropped[-1]:
                self.dropped.pop()
            return
        name = "h4" if tag in HEADINGS else tag
        if name in self.open:
            while True:
                last = self.open.pop()
                self.out.append(f"</{last}>")
                if last == name:
                    break

    def handle_data(self, data):
        if not self.dropped:
            self.out.append(e(data))


def clean(text):
    parser = Filter()
    parser.feed(text or "")
    parser.close()
    return "".join(parser.out + [f"</{tag}>" for tag in reversed(parser.open)]).strip()


def read(path):
    """Every item of a list of the API, page by page."""
    items, number = [], 1
    while True:
        joint = "&" if "?" in path else "?"
        headers = {"Accept": "application/vnd.github.full+json", "User-Agent": "ozarland-pages"}
        if os.environ.get("GITHUB_TOKEN"):
            headers["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]
        with urllib.request.urlopen(urllib.request.Request(f"{API}{path}{joint}per_page=100&page={number}", headers=headers), timeout=30) as reply:
            batch = json.load(reply)
        items += batch
        if len(batch) < 100:
            return items
        number += 1


def labels(item):
    return {label["name"] for label in item.get("labels", [])}


def person(item):
    """A deleted account has no user."""
    return (item.get("user") or {}).get("login", "ghost")


def day(item):
    return f'<time datetime="{e(item["created_at"][:10])}">{e(item["created_at"][:10])}</time>'


def message(item, kind, accepted=False):
    mark = '<strong class="accepted">Accepted answer</strong> ' if accepted else ""
    name = person(item)
    return (f'<article class="message {kind}"><p class="by">{mark}<a href="https://github.com/{e(name)}" rel="nofollow ugc">{e(name)}</a> · {day(item)}</p>\n'
            f'<div class="said">{clean(item.get("body_html"))}</div></article>')


def entry(item, title, state, about, answers, count, action):
    """One line of the list: closed it shows the title, open it shows the whole exchange."""
    noun = "answer" if action == "Answer" else "reply"
    many = {"answer": "answers", "reply": "replies"}[noun]
    said = f"{count} {noun if count == 1 else many}" if count else f"No {noun} yet"
    key, word = state
    return f"""<li class="talk" id="{e(about["id"])}" data-state="{key}"><details>
<summary><span class="state {key}">{word}</span><span class="title">{re.sub(r"`([^`]+)`", r"<code>\1</code>", e(title))}</span><small>{e(about["place"])} · {said} · {day(item)}</small></summary>
<div class="exchange">
{message(item, "asked")}
{answers}
<p><a class="button" href="{e(item["html_url"])}">{action} on GitHub</a></p>
</div></details></li>"""


def questions():
    rows = []
    # A question moved to the discussions keeps a closed issue behind it: it is shown once, with the discussions.
    moved = {d["title"] for d in read(f"{HOME_REPO}/discussions")}
    for repo, is_question in QUESTIONS.items():
        for issue in read(f"{repo}/issues?state=all"):
            if "pull_request" in issue or not is_question(issue) or issue["title"] in moved or issue.get("state_reason") == "not_planned":
                continue
            comments = read(f"{repo}/issues/{issue['number']}/comments") if issue["comments"] else []
            found = re.match(r"Question \((.+?)\): (.+)", issue["title"], re.S)
            subject, title = found.groups() if found else ("OpenStack", re.sub(r"^\[Q\]\s*", "", issue["title"]))
            if subject in REMOVED:
                continue
            subject = {"LUMO's village": "Cloud basics", "the whole path": "The path"}.get(subject, subject)
            state = ("answered", "Answered") if issue["state"] == "closed" else ("open", "Open")
            about = {"id": f"{repo.split('/')[1]}-{issue['number']}", "place": subject}
            text = entry(issue, title[0].upper() + title[1:], state, about, "\n".join(message(c, "answer") for c in comments), len(comments), "Answer")
            rows.append((issue["created_at"], issue["number"], state[0], text))
    return sorted(rows, reverse=True)


def discussions():
    rows = []
    for talk in read(f"{HOME_REPO}/discussions"):
        comments = read(f"{HOME_REPO}/discussions/{talk['number']}/comments") if talk["comments"] else []
        chosen = (talk.get("answer_html_url") or "").rpartition("discussioncomment-")[2]
        replies = "\n".join(message(c, "answer" + (" under" if c.get("parent_id") else ""), str(c["id"]) == chosen) for c in comments)
        waits = talk["category"].get("is_answerable")
        state = ("answered", "Answered") if chosen else ("open", "Open") if waits else ("told", "To read")
        about = {"id": f"discussion-{talk['number']}", "place": talk["category"]["name"]}
        rows.append((talk["created_at"], talk["number"], state[0], entry(talk, talk["title"], state, about, replies, len(comments), "Reply")))
    return sorted(rows, reverse=True)


HOSTED = """<div class="hosted"><h2>Hosted on GitHub</h2>
<ul>
<li>This site is hosted by GitHub Pages and served over HTTPS only.</li>
<li>You sign in on github.com, never here: OzarLand does not see your password and asks for no access to your account.</li>
<li>Nothing is posted until you press the green button on GitHub.</li>
<li><a href="https://github.com/OzarLand/ozarland">The source of this site is public</a>.</li>
</ul></div>"""


def field(name, label, more="", area=False, required=True, limit=200, placeholder=""):
    must = " required" if required else ""
    common = f'id="f-{name}" name="{name}" maxlength="{limit}" placeholder="{e(placeholder)}"{must}'
    box = f'<textarea {common} rows="6"></textarea>' if area else f'<input {common} type="text" autocomplete="off">'
    return f'<p><label for="f-{name}">{label}{"" if required else " <small>(optional)</small>"}</label>{more}{box}</p>'


def form(address, title, fields, button, plain):
    return f"""<aside class="ask" id="ask"><h2>{title}</h2>
<form action="{address}" method="get" target="_blank" data-ask>
{fields}
<p class="warn">Public. No password, real host name, IP address, customer name or raw log.</p>
<p class="told" role="alert" hidden></p>
<button class="button first" type="submit">{button}</button>
<p class="muted">GitHub opens with your text already in place. Signed in, you confirm and it is posted under your name. No account yet? GitHub lets you create one for free.</p>
</form>
<noscript><p><a href="{plain}">Write it on GitHub</a></p></noscript>
{HOSTED}</aside>"""


def listing(rows, noun):
    states = [row[2] for row in rows]
    choices = "".join(f'<button type="button" data-show="{key}" aria-pressed="{"true" if key == "all" else "false"}">{word} <span>{count}</span></button>'
                      for key, word, count in (("all", "All", len(rows)), ("open", "Open", states.count("open")), ("answered", "Answered", states.count("answered"))))
    body = "\n".join(row[3] for row in rows)
    return f'<div class="show" role="group" aria-label="Which {noun} to show" hidden>{choices}</div>\n<ol class="talks">\n{body}\n</ol>' if rows else f"<p>No {noun} yet. Yours can be the first.</p>"


def top(here, title, lead, button):
    mark = ' aria-current="page"'
    tabs = "".join(f'<a href="../{place}/"{mark if place == here else ""}>{name}</a>'
                   for place, name in (("questions", "Questions"), ("discussions", "Discussions")))
    return f"""<div class="head"><div class="wrap">
<div><h1>{title}</h1><p class="can">{lead}</p></div>
<div><p><a class="button first" href="#ask">{button}</a></p>
<p class="safe">Hosted on GitHub, served over HTTPS. You sign in on github.com, never here.</p></div>
</div><nav class="wrap tabs" aria-label="Community">{tabs}</nav></div>"""


def build(path):
    new_issue = f"https://github.com/{HOME_REPO}/issues/new"
    new_talk = f"https://github.com/{HOME_REPO}/discussions/new"
    release = field("releases", "OpenStack release", placeholder="2026.1")
    ask = form(new_issue, "Ask a question", '<input type="hidden" name="template" value="question.yml">\n' + "\n".join([
        field("title", "Your question in one line"),
        field("question", "What you want to do, and what happens instead", area=True, limit=4000),
        release,
        field("components", "Components", placeholder="nova, neutron, ovn"),
        field("deployment", "Deployment method", placeholder="kolla-ansible"),
        field("checked", "What you already checked", area=True, required=False, limit=3000)]),
        "Continue on GitHub", f"{new_issue}?template=question.yml")
    talk = form(new_talk, "Start a discussion", '<input type="hidden" name="category" value="q-a">\n' + "\n".join([
        field("title", "The subject in one line"),
        field("question", "What you see, and what you expected", area=True, limit=4000),
        release,
        field("deployment", "Deployment method and environment", placeholder="kolla-ansible, 3 controllers, OVN, Ceph")]),
        "Continue on GitHub", f"{new_talk}/choose").replace("</form>", f"""</form>
<p>Something to tell instead? <a href="{new_talk}?category=experience-reports">Share an experience</a> or
<a href="{new_talk}?category=show-and-compare">compare your way of doing</a>.</p>""", 1)
    pages = {
        "questions": page(path, "questions", "OpenStack questions and answers",
                          "Questions about running OpenStack and their answers, from the GitHub issues of OzarLand. Ask yours with your GitHub account.",
                          top("questions", "Questions and answers", "What operators and learners asked, and what they were answered.", "Ask a question")
                          + f'\n<div class="wrap body community"><div><p class="muted">Older questions say "stops": they are the stages of today.</p>{listing(questions(), "questions")}</div>\n{ask}</div>', None, "community.js"),
        "discussions": page(path, "discussions", "OpenStack discussions",
                            "Discussions between OpenStack operators: symptoms, choices and experience, from the GitHub discussions of OzarLand.",
                            top("discussions", "Discussions", "Compare what you see with other operators. There is not always one right answer.", "Start a discussion")
                            + f'\n<div class="wrap body community"><div>{listing(discussions(), "discussions")}</div>\n{talk}</div>', None, "community.js"),
    }
    for place, text in pages.items():
        (SITE / place).mkdir(exist_ok=True)
        (SITE / place / "index.html").write_text(text, encoding="utf-8")
        print(f"site/{place}/index.html:", text.count('<li class="talk"'), "entries")


def test():
    cases = {
        "<p onclick='x()'>a &lt;b&gt;</p>": "<p>a &lt;b&gt;</p>",
        "<script>alert(1)</script>ok": "ok",
        "<svg><script>x</script></svg>ok": "ok",
        '<a href="javascript:alert(1)">x</a>': "x",
        '<a href="https://a.b/?q=&quot;x" onmouseover="y">x</a>': '<a href="https://a.b/?q=&quot;x" rel="nofollow ugc">x</a>',
        '<img src="https://a.b/t.png" alt="<i>">': "[picture: &lt;i&gt;]",
        "<h1>T</h1></div></li><p>open": "<h4>T</h4><p>open</p>",
        "<iframe src=x></iframe><form action=x><input type=checkbox checked>a</form>": "☑ a",
        "<ul><li>a<li>b</ul>": "<ul><li>a<li>b</li></li></ul>",
        "&lt;script&gt;": "&lt;script&gt;",
    }
    wrong = [f"{text!r}\n  gives {clean(text)!r}\n  not   {right!r}" for text, right in cases.items() if clean(text) != right]
    print("\n".join(wrong) or f"{len(cases)} cases of the filter: nothing to report.")
    return 1 if wrong else 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--test", action="store_true")
    if parser.parse_args().test:
        sys.exit(test())
    build(json.loads((SITE / "path.json").read_text(encoding="utf-8")))
