# Development setup

The models are built with Python scripts and the [SolidCraft](https://pypi.org/project/solidcraft/) CLI. Everything they need is in `requirements.txt`.

## One command

```sh
scripts/setup.sh
```

This makes a `.venv` folder in the repo (ignored by git), installs `requirements.txt` into it, and ends with `ready: ...` once `solidcraft`, `shapely`, `numpy` and `matplotlib` all load. Run it again any time; it only installs what is missing. `scripts/setup.sh --check` reports whether the environment is ready without installing anything.

Then run the build commands with the venv's tools, for example from `can-dispenser/source`:

```sh
../../.venv/bin/python gen_profiles.py
../../.venv/bin/solidcraft run run_local.json --save can-dispenser.sc
```

Or `source .venv/bin/activate` first and use `python` and `solidcraft` directly. Agents whose shell state resets between commands should use the `.venv/bin/` paths.

## Devcontainer

`.devcontainer/devcontainer.json` gives the same setup in a container (Python 3.13 and the GitHub CLI), runs `scripts/setup.sh` when the container is created, and puts `.venv/bin` on the `PATH`. Use it on macOS or Windows, since the solidcraft wheel ships its CLI for Linux only.

## Requirements

- Python 3.11 or newer
- Linux on x86_64 or aarch64 for the solidcraft CLI (or the devcontainer)

`solidcraft` is pinned exactly in `requirements.txt` because a new version can change the exported geometry. Bump it on purpose, rebuild, and check the results.
