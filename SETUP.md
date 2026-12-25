# Setting up by hand

`/cortex:setup` does all of this for you ([README.md](README.md)). These steps are for doing it yourself, for example
when working on Cortex.

1. **Install** Git, [uv](https://docs.astral.sh/uv/) (it runs the Python tools) and **SolidCraft 0.69.1** from
   [its release page](https://github.com/tangency-labs/solidcraft/releases/tag/v0.69.1). The same version on every
   computer; say no to updates. Check it: `solidcraft --version`.
2. **Get Cortex**: clone this repository and open a terminal in it.
3. **Settings**: copy `cortex.example.toml` to `cortex.local.toml` and set your team number. Your team's rules and
   parts go in `teams/<number>/` ([docs/team_pack.md](docs/team_pack.md); copy `teams/5712/`).
4. **Packages**, once:
   ```
   uv sync --extra concept
   ```
5. **Try it**:
   ```
   uv run python -m cortex.concept games
   uv run python -m cortex.concept.side_view build --game crescendo_2024 --idea low_arm
   ```
   The second command says where it wrote the robot. Open that `.sc` file in SolidCraft; `show` in Parameters picks
   the position.

To keep your work apart from the code, make a work folder and run the commands from there:

```
uv run python -m cortex.paths --init "<folder>"
```

The other commands are in [docs/commands.md](docs/commands.md).
