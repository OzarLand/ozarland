#!/usr/bin/env python3
"""Write the pages of the path from site/path.json.

    python3 tools/build_path.py            write the pages
    python3 tools/build_path.py --check    fail when a page is not up to date
    python3 tools/build_path.py --links    also ask every address of the path if it answers (needs the network)

site/path.json is the path of OzarLand: five stages, each with its steps in order, then the advanced subjects. It is
edited by hand. This script writes from it one page per stage, the incident and search pages, the sitemap, and two
blocks of the home page (<!-- path-bar -->, <!-- path-home -->). The other sites hold a copy of site/path.json and of
site/assets/bar.css: copy both after a change.
"""
import argparse
import html
import json
import re
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

SITE = Path(__file__).resolve().parents[1] / "site"
HOME = "https://ozarland.com/"
RUNBOOKS = "https://academy.ozarland.com/runbooks/"
SYMPTOMS = [
    ("recovery/compute-host-failure-fence-before-evacuate/", "A compute host is unreachable, its instances are down", "Fence before you evacuate"),
    ("recovery/nova-compute-down-instances-still-running/", "nova-compute is down, the instances still run", "What still works, and what to check first"),
    ("recovery/rabbitmq-partition-or-alarm-rpc-timeouts/", "MessagingTimeout in every service", "RabbitMQ partitioned, blocked by an alarm, or a node missing"),
    ("recovery/galera-cluster-lost-quorum-database-unavailable/", "Every API fails on database errors", "The Galera cluster lost quorum"),
    ("scheduling/no-valid-host-with-free-capacity/", '"No valid host was found", although capacity exists', "Placement, filters and what the scheduler really saw"),
]
# The same list for one instance: the most frequent case.
VM_SYMPTOMS = [
    ("lifecycle/instance-stuck-in-build-waiting-for-vif-plugged/", "Instance stuck in BUILD, then ERROR", "Waiting for vif_plugged"),
    ("networking/instance-unreachable-from-outside/", "Instance ACTIVE, but unreachable from outside", "Floating IP, router, security group, one hop at a time"),
    ("networking/new-instance-gets-no-ip-dhcp-agents-down/", "A new instance gets no IP address", "The DHCP agents, and what the instance really received"),
    ("lifecycle/instance-stuck-in-deleting/", "Instance stuck in deleting", "Deleting it again does nothing"),
    ("volumes/volume-stuck-in-attaching-or-detaching/", "Volume stuck in attaching or detaching", "The attach or detach never finishes"),
]
e = html.escape


def link(url, text, attributes=""):
    return f'<a href="{e(url)}"{attributes}>{e(text)}</a>'


def duration(minutes):
    hours, rest = divmod(minutes, 60)
    return " ".join(([f"{hours} h"] if hours else []) + ([f"{rest} min"] if rest else []))


def steps_of(stage):
    return [step for group in stage["groups"] for step in group["steps"]]


def content(steps):
    """12 pages · 8 labs, 2 h 10 min"""
    labs = [step for step in steps if step["kind"] == "lab"]
    pages = len(steps) - len(labs)
    parts = [f"{pages} page{'s' if pages > 1 else ''}"] if pages else []
    if labs:
        parts.append(f"{len(labs)} labs, {duration(sum(step['minutes'] for step in labs))}")
    return " · ".join(parts)


def names(path):
    return [(stage["id"], stage["name"]) for stage in path["stages"] + [path["advanced"]]]


def bar(path, root, current=None):
    """The bar of the five sites. `root` leads from the page to the home page."""
    here = ' aria-current="page"'
    stages = "".join(f'<a href="{root}{i}/"{here if i == current else ""}><span>{n}</span>{name}</a>'
                     for n, (i, name) in enumerate(names(path), 1))
    title = next((f"Stage {n} of 6: {name}" for n, (i, name) in enumerate(names(path), 1) if i == current), "The path in six stages")
    return f"""<header class="ozb">
<div class="ozb__row">
<a class="ozb__brand" href="{root or './'}"><img src="{root}assets/ozarland-logo.svg" alt="OzarLand" width="154" height="44"></a>
<nav class="ozb__stages" aria-label="Stages of the path">{stages}</nav>
<div class="ozb__side"><a class="ozb__ask" href="{root}questions/">Questions</a><a href="{root}search/">Search</a><a class="ozb__incident" href="{root}incident/">Incident</a></div>
</div>
<details class="ozb__pick"><summary>{title}</summary><nav aria-label="All the stages">{stages}<a class="ozb__more" href="{root}questions/">Questions and discussions</a></nav></details>
</header>"""


FOOTER = """<footer><div class="wrap"><span>Everything by type:</span>
<a href="https://labs.ozarland.com/">All labs</a>
<a href="https://academy.ozarland.com/runbooks/">All runbooks</a>
<a href="https://academy.ozarland.com/">All modules</a>
<a href="https://ai.ozarland.com/">AI</a>
<a href="https://book.ozarland.com/">The book</a>
<a href="../questions/">Questions</a>
<a href="../discussions/">Discussions</a>
<a href="https://github.com/OzarLand">GitHub</a>
<a href="../legal/">Legal notice and privacy</a>
<span>Hosted on GitHub Pages, served over HTTPS.</span>
</div></footer>"""


def page(path, place, title, description, main, current=None, script=None):
    code = f'\n<script type="module" src="../assets/{script}"></script>' if script else ""
    return f"""<!doctype html>
<html lang="en">
<!-- Written by tools/build_path.py: do not edit. -->
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)} · OzarLand</title>
<meta name="description" content="{e(description)}">
<link rel="canonical" href="{HOME}{place}/">
<link rel="icon" href="../assets/favicon.svg" type="image/svg+xml">
<link rel="preload" href="../assets/fonts/archivo.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="../assets/path.css">
<link rel="stylesheet" href="../assets/bar.css">
<meta name="theme-color" content="#04101e">
<meta property="og:type" content="website">
<meta property="og:site_name" content="OzarLand">
<meta property="og:title" content="{e(title)} · OzarLand">
<meta property="og:description" content="{e(description)}">
<meta property="og:url" content="{HOME}{place}/">
<meta property="og:image" content="{HOME}assets/img/social.jpg">
<meta name="twitter:card" content="summary_large_image">{code}
</head>
<body>
<a class="skip" href="#main">Skip to the content</a>
{bar(path, "../", current)}
<main id="main" tabindex="-1">
{main}
</main>
{FOOTER}
</body>
</html>
"""


def step_line(step):
    kind = "Lab" if step["kind"] == "lab" else "Read"
    time = f"<time>{step['minutes']} min</time>" if "minutes" in step else "<span></span>"
    return (f'<li class="step"><label><input type="checkbox" value="{e(step["url"])}" aria-label="Done: {e(step["title"])}"></label>'
            f'<span class="kind kind-{step["kind"]}">{kind}</span>{link(step["url"], step["title"])}{time}</li>')


def head(number, name, can, who, facts):
    return f"""<div class="head"><div class="wrap">
<div><p class="muted">Stage {number} of 6</p><h1>{e(name)}</h1><p class="can">{e(can)}</p></div>
<p class="muted">For you if: {e(who[0].lower() + who[1:] if who.startswith(("You ", "The ", "A ")) else who)}{"<br>" + facts if facts else ""}</p>
</div></div>"""


def turn(before, after):
    return (f'<nav class="turn" aria-label="Previous and next"><a href="{before[0]}"><small>Previous</small>{before[1]}</a>'
            f'<a href="{after[0]}"><small>Next</small>{after[1]}</a></nav>')


def stage_page(path, number, stage):
    groups = "\n".join(f'<section class="group"><h2>{e(group["title"])}</h2>\n<ol>\n' + "\n".join(map(step_line, group["steps"])) + "\n</ol></section>"
                       for group in stage["groups"])
    look = "\n".join(link(item["url"], item["title"]) for item in stage["look"])
    known = names(path)
    before = (f"../{known[number - 2][0]}/", f"Stage {number - 1}, {known[number - 2][1]}") if number > 1 else ("../", "The whole path")
    after = (f"../{known[number][0]}/", f"Stage {number + 1}, {known[number][1]}")
    can = stage["can"][0].lower() + stage["can"][1:]
    main = f"""{head(number, stage["name"], "At the end you can " + can, stage["who"], content(steps_of(stage)))}
<div class="wrap body two">
<div>
{groups}
<p class="muted">Tick a box yourself when a step is done: reading a page does not tick it. The boxes stay in this browser.</p>
</div>
<aside><h2>To look things up</h2><p>Not part of the path. Open them when you need them.</p>
{look}
</aside>
</div>
{turn(before, after)}"""
    return page(path, stage["id"], f"{stage['name']}: {stage['about'][0].lower() + stage['about'][1:]}",
                f"Stage {number} of the OpenStack learning path of OzarLand. At the end you can {can}", main, stage["id"], "path.js")


def advanced_page(path):
    advanced = path["advanced"]
    items = []
    for subject in advanced["subjects"]:
        steps = subject.get("steps", [])
        labs = (f'<details><summary>{content(steps)}</summary><ol>' + "".join(map(step_line, steps)) + "</ol></details>") if steps else ""
        links = "".join(link(item["url"], item["title"]) for item in subject["links"])
        items.append(f'<li><h2>{e(subject["title"])}</h2><p>{e(subject["about"])}</p>{labs}{links}</li>')
    main = f"""{head(6, advanced["name"], advanced["can"], advanced["who"], "")}
<div class="wrap body"><ul class="subjects">
{chr(10).join(items)}
</ul></div>
{turn(("../repair/", "Stage 5, Repair"), ("https://github.com/OzarLand/ozarland/blob/main/newcomers/first-contribution.md", "Share what you learned"))}"""
    return page(path, "advanced", "Advanced OpenStack subjects",
                "The last stage of the OpenStack learning path of OzarLand: network, storage, high availability, live migration, AI, and leading a platform.",
                main, "advanced", "path.js")


def incident_page(path):
    def items(symptoms):
        return "\n".join(f"<li>{link(RUNBOOKS + url, title)}<span>{e(more)}</span></li>" for url, title, more in symptoms)
    main = f"""<section class="incident"><img src="../assets/img/alert.webp" width="1040" height="900" alt="A data centre aisle during an incident: four racks lit in red.">
<div><h1>What do you see?</h1><p>Each page starts with read-only checks, and says what not to do.</p>
<form class="find" action="../search/" role="search"><input name="q" type="search" autocomplete="off" spellcheck="false" aria-label="Search a symptom or an error message" placeholder="A symptom or an error message"><button>Search</button></form>
<h2>One instance</h2>
<ul>
{items(VM_SYMPTOMS)}
</ul>
<h2>The whole platform</h2>
<ul>
{items(SYMPTOMS)}
</ul>
<a class="all" href="{RUNBOOKS}#start-from-what-you-see">Every symptom</a>
<a class="all" href="https://academy.ozarland.com/investigations/errors/">You have an exact error message</a></div></section>
<section class="wrap body after"><h2>When it is over</h2><p>Stage 5 lets you live incidents like these in a lab, before the next one.</p>
<a class="button" href="../repair/">Stage 5, Repair</a></section>"""
    return page(path, "incident", "OpenStack incident: start from what you see",
                "An OpenStack incident right now? Choose the symptom and open its runbook: read-only checks first, and what not to do.", main)


def search_page(path):
    main = """<section class="wrap body search"><h1>Search OzarLand</h1>
<p>The titles and the descriptions of every lab, page and chapter of the five sites. What you type stays in your browser.</p>
<div role="search"><input id="q" type="search" autocomplete="off" spellcheck="false" aria-label="Search OzarLand" placeholder="For example: evacuate, rabbitmq, ceph" disabled></div>
<p id="status" role="status">The search needs JavaScript.</p>
<p id="help" hidden>Other ways in: <a href="../incident/">choose the symptom</a>, or the <a href="https://academy.ozarland.com/investigations/errors/">index of error messages</a>.</p>
<ol id="results" class="results"></ol></section>"""
    return page(path, "search", "Search", "Search every lab, runbook, page and chapter of OzarLand.", main, None, "search.js")


def home_path(path):
    lines = [(n, s["id"], s["name"], s["can"], content(steps_of(s))) for n, s in enumerate(path["stages"], 1)]
    lines.append((6, "advanced", "Advanced", "Choose a subject and go deep: network, storage, high availability, live migration, AI, or leading a platform.",
                  f"{len(path['advanced']['subjects'])} subjects, in any order"))
    return '    <ol class="path">\n' + "\n".join(
        f'      <li><span class="num">{n}</span><a class="name" href="{i}/">{e(name)}</a><span>{e(can)}</span><small>{facts}</small></li>'
        for n, i, name, can, facts in lines) + "\n    </ol>"


def fill(text, name, body):
    pattern = re.compile(rf"(<!-- {name}:start -->\n).*?(<!-- {name}:end -->)", re.S)
    if len(pattern.findall(text)) != 1:
        raise SystemExit(f"site/index.html: the markers of {name} were not found")
    return pattern.sub(lambda m: m[1] + body + "\n" + m[2], text)


def sitemap(path, old):
    """The dates that are there stay; a new page has none until someone writes one."""
    dates = dict(re.findall(r"<loc>(.*?)</loc>\s*<lastmod>(.*?)</lastmod>", old))
    places = ["", *(i + "/" for i, _ in names(path)), "incident/", "questions/", "discussions/", "legal/"]
    rows = "".join(f"  <url>\n    <loc>{HOME}{p}</loc>\n" + (f"    <lastmod>{dates[HOME + p]}</lastmod>\n" if HOME + p in dates else "") + "  </url>\n" for p in places)
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<!-- lastmod: date of the last change to the page; update it with the page. -->\n'
            f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{rows}</urlset>\n')


def answers(url):
    request = urllib.request.Request(url, headers={"User-Agent": "build-path"})
    try:
        with urllib.request.urlopen(request, timeout=30) as reply:
            return None if reply.status == 200 else f"{url}: {reply.status}"
    except OSError as error:
        return f"{url}: {error}"


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--links", action="store_true")
    options = parser.parse_args()
    path = json.loads((SITE / "path.json").read_text(encoding="utf-8"))
    subjects = path["advanced"]["subjects"]
    urls = [s["url"] for stage in path["stages"] for s in steps_of(stage)] + [s["url"] for subject in subjects for s in subject.get("steps", [])]
    twice = sorted({url for url in urls if urls.count(url) > 1})
    if twice:
        raise SystemExit("site/path.json: a step appears twice: " + ", ".join(twice))

    old = (SITE / "index.html").read_text(encoding="utf-8")
    files = {f"{stage['id']}/index.html": stage_page(path, n, stage) for n, stage in enumerate(path["stages"], 1)}
    files["advanced/index.html"] = advanced_page(path)
    files["incident/index.html"] = incident_page(path)
    files["search/index.html"] = search_page(path)
    files["index.html"] = fill(fill(old, "path-bar", bar(path, "")), "path-home", home_path(path))
    files["sitemap.xml"] = sitemap(path, (SITE / "sitemap.xml").read_text(encoding="utf-8"))

    problems = []
    for name, text in files.items():
        file = SITE / name
        if options.check:
            if not file.exists() or file.read_text(encoding="utf-8") != text:
                problems.append(f"site/{name} is not up to date: run python3 tools/build_path.py")
        else:
            file.parent.mkdir(exist_ok=True)
            file.write_text(text, encoding="utf-8")
    if options.links:
        more = [i["url"] for s in path["stages"] for i in s["look"]] + [i["url"] for s in subjects for i in s["links"]]
        with ThreadPoolExecutor(12) as pool:
            problems += filter(None, pool.map(answers, sorted({*urls, *more})))
    print("\n".join(problems) or f"{len(files)} files of the path, {len(urls)} steps: nothing to report.")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
