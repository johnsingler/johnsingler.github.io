# johnsingler.github.io

John R. Singler's website: **https://johnsingler.github.io/**

GitHub rebuilds the site a minute or two after every change. Progress shows in the **Actions** tab, where a green check means the build worked.

## What to edit here

To edit a file on github.com, open it, click the pencil icon, make the change, and click **Commit changes**.

| File | Contents |
|---|---|
| `site/pages/index.html` | Home page: bio, research interests, links, contact. Edit freely. |
| `site/pages/teaching.html` | Teaching page. Edit freely. |
| `site/pages/students.html` | Students page. Edit the opening paragraph; the list is generated. |
| `site/pages/publications.html` | Publications page. Edit the note at the top; the list is generated. |
| `site/layout.html`, `site/style.css` | The shared header, menu, footer, and look |
| `scripts/build.py` | Builds the site into `public/` (also sets the menu, in `NAV`) |

Leave the `{{...}}` placeholders in place: they mark where the generated lists go. To add a page, add a file to `site/pages/` and an entry to `NAV` in `scripts/build.py`.

## What not to edit here

These are copied in automatically from the private CV repo (`johnsingler/JRS_CV`) whenever the CV changes, so edits made here would be overwritten:

- `data/pubs.json`: from `pubs.bib`
- `data/students.json`: from `records/students.yaml`
- `JRS_CV.pdf`: the compiled CV

To change a publication or a student, edit the CV repo. The website updates itself a few minutes later.

These files contain only public information. The private fields in the CV repo (submission histories, acceptance rates, student notes, positions, dates) are removed before anything is copied here.

**Public link to the CV** (use this on other websites): https://johnsingler.github.io/JRS_CV.pdf

## Building on your own computer (optional)

```
python3 scripts/build.py      # then open public/index.html
```
