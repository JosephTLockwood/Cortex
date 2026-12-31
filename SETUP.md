# Setting up by hand

`/cortex:setup` does all of this ([README.md](README.md)). This is for working on Cortex itself.

1. Install Git, [uv](https://docs.astral.sh/uv/) and [Node](https://nodejs.org) 18 or later.
2. Clone this repository and open it in the Claude app's Code tab.
3. Copy `cortex.example.toml` to `cortex.local.toml` and set your team number. The team's rules and parts are in `teams/<number>/`
   ([docs/team_pack.md](docs/team_pack.md)).
4. Get the packages, once: `uv sync --extra concept`
5. Try it: `uv run python -m cortex.game games`, then `uv run --extra concept pytest -q`.

A work folder apart from the code: `uv run python -m cortex.paths --init "<folder>"`.

What each tool is for: [docs/tools.md](docs/tools.md). Mentors get the `release` branch, not `main`.
