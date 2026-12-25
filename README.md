# benglut.github.io

My profile page: https://benglut.github.io/

`build.py` reads the public figures from GitHub (game versions, downloads, accepted changes) and writes the page in five languages.
GitHub builds and publishes it at every push and once a day.

- Words: `text/<lang>.toml`. English is the reference; the build stops when a language misses a key.
- Pictures: `static/img/`. Look: `static/style.css` and `hero.svg`.
- Try it: `python3 build.py --offline`, then open `public/` with a local web server. Python 3.11 or newer, nothing to install.

The PlayStation ports have their own site: https://benglut.github.io/Recomp-Playstation-Games-PSX/
