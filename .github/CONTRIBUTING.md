# Contributing

How work flows in this repo (issues, branches, PRs, changing a model, the
checks to report) is in [AGENTS.md](../AGENTS.md), for people and agents
alike. This page covers only what CI checks.

## What CI checks

On every PR and every push to `main`, `.github/workflows/ci.yml` runs:

- **Model and repo checks** (`.github/scripts/check_models.py`): every STL and
  3MF loads, every body is closed with consistent normals, and each file fits
  a 300 x 300 x 300 mm bed (K1 Max). STEP files are complete, JSON parses,
  Python compiles, no file is over 50 MB, and each project folder has its
  README, print files and a link from the top README.
- **PR description**: links its issue (`Closes #12`), and a PR that changes a
  project's print files also updates that project's `images/`.
- **Model diff pictures**: renders every STL and 3MF the PR adds, changes or
  removes, before and after at the same scale, and posts them in one PR
  comment that updates with each push. The pictures live on the `ci-renders`
  branch so the comment can show them; that branch is not part of the models.
  Each PR gets its own `pr-<number>/` folder there, which CI removes when the
  PR merges or closes. The comment's pictures keep working afterwards because
  each link names the commit it was pushed in.

A PR must pass CI before it is ready. Fix the cause of a failure; never skip
or weaken a check to get it green.

Run the checks locally from the repo root:

```sh
pip install -r .github/ci-requirements.txt
python .github/scripts/check_models.py
python .github/scripts/render_diff.py --base main --head HEAD --out /tmp/renders
```
