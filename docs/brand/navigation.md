# Navigation

One path crosses the five sites: **Understand, Use, Deploy, Operate, Repair, Advanced**. It starts with learning and ends
with subjects to choose from.

- The same bar is at the top of every page of every site: the six stages, the search and the incident page.
- A step of the path says which stage it belongs to and its place there, and ends with one *Next*, even when the next step
  is on another site.
- Reading and labs share one list. What one looks up without following the path (runbooks by symptom, releases, memos) is
  beside it, under *To look things up*.
- An incident is not a stage. The red button leads straight to the symptoms.
- *Questions* is beside the search. It leads to the questions and answers (GitHub issues) and to the discussions, which
  `tools/build_community.py` writes at each publication. On a phone it is at the end of *All stages*.

## Files

| File | What it is |
|---|---|
| [`site/path.json`](../../site/path.json) | The path: stages, steps, subjects. Edited by hand |
| [`site/assets/bar.css`](../../site/assets/bar.css) | The look of the bar |
| [`tools/build_path.py`](../../tools/build_path.py) | Writes the stage pages of ozarland.com from the path |

The labs, the Academy, OzarLand AI and the book hold a copy of the first two. After a change here, copy them there.

To add a step: write it in `site/path.json`, run `python3 tools/build_path.py`, then
`python3 tools/build_path.py --links` to ask every address if it answers.
