# Automated site updates

Edit the résumé in Overleaf. Validated edits, including drafts, publish automatically to the public website. Use a separate Overleaf project for private drafts.

## Résumé and online CV

[Sync resume PDF and CV from Overleaf](https://github.com/chunyj/chunyj.github.io/actions/workflows/sync-resume.yml) runs daily at 15:23 UTC. To publish sooner, open **Actions**, select that workflow, then choose **Run workflow** on **main**. After it succeeds, check **Deploy site** and **pages build and deployment**.

- The workflow reads `resume.tex` and `resume.cls` from Overleaf using the existing `OVERLEAF_GIT_TOKEN` repository secret. If authentication fails, replace that secret with a Git token from Overleaf account settings.
- The source stays on Overleaf. The workflow compiles with pdfLaTeX and checks extracted contact information, headings, keywords and text length. These tests cannot guarantee how a specific employer parses dates or job titles.
- The public [PDF](https://chunyj.github.io/assets/pdf/resume.pdf) and [online CV](https://chunyj.github.io/cv/) are generated together. The web CV keeps its existing section structure and location. The homepage biography is maintained separately. Edit experience, education, skills, projects, service, awards and mentorship in Overleaf because the workflow regenerates `_data/cv.yml`.
- If you change the template, section names, or important keywords, review `scripts/resume/resume.py` and its tests. A failed check stops publication. Open the failed Actions job to see the step, then fix the input and run again.
- For local checks, install PyYAML and Poppler, run `pdftotext -layout resume.pdf resume.txt`, then `python3 scripts/resume/test_resume.py resume.tex resume.txt` from the repository root.

## Research metrics

**Update research metrics** runs on Mondays at 16:43 UTC. The [publications page](https://chunyj.github.io/publications/) shows the provider and date. Metrics stay off the résumé.

- By default the workflow queries Semantic Scholar author 2350512621.
- To use Google Scholar profile 5xF9k-4AAAAJ, set the Actions repository secret `SERPAPI_KEY` to a SerpApi key, then run **Update research metrics**. This uses an external provider. Check your plan before enabling it.
- A failed or malformed response leaves the last successful counts intact. Once Google Scholar is configured, losing the key stops the refresh to avoid silently changing sources.

## Overleaf publication updates

The daily résumé sync updates the four mapped records in `_bibliography/papers.bib`. Edit the **Publications** section of `resume.tex` to change the authors, year, title, paper link or venue. Include submission or acceptance wording in the venue text when you want it displayed. Keep a blank line between entries. The site retains preview images, badges and homepage selections.

Three entries are identified by their arXiv or DOI identifier and the EMSE paper by its lead authors. When replacing an identifier, adding a paper or changing the citation format, review `scripts/resume/publications.py`. Unmatched records are retained. Removing a paper from the résumé does not delete it from the site.

## New paper discovery

- **What it does**: runs [scripts/sync_publications.py](scripts/sync_publications.py), which
  queries the Semantic Scholar API for this author's paper list and appends any papers not
  already in [_bibliography/papers.bib](_bibliography/papers.bib) (matched by arXiv ID, DOI, or
  normalized title). New entries get `needs_review = {true}` so they're easy to spot.
- **Schedule**: every Monday, 13:00 UTC. Can also be run manually.
- **Setup required**: none — no secrets, no external account needed.
- **After it opens a PR**: check the new entry's `abbr`, add a `preview` image under
  `assets/img/publication_preview/`, set `selected`, then remove `needs_review` before merging.
- **Run manually**: `gh workflow run sync-publications.yml`

Only the publications workflow requires permission for GitHub Actions to create pull requests. Review additions before merging. Maintain photos, coauthor links, and venue badges separately.
