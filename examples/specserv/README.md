# SpecServ & SpecServUI

Multi-site HTTP/1.1 web server (`specserv`) supporting static files and dynamically compiled `.spec` server pages (`base:net:SpecServePage`), paired with a `base:theo` TUI configuration and live-log manager (`specservui`).

## Highlights

- Non-blocking `base:net:Socket` server with `Channel`-based structured logging (`SiteServer`).
- On-demand `.spec` page compilation and caching (`SpecPageRunner`, sample `site/search.spec`).

## Build, Run & Test

```bash
bin/specbuild examples/specserv/specserv.json
bin/specbuild examples/specserv/specservui.json
bin/specservui
bin/specunit --spec=bin/spec --tests=examples/specserv/tests
```
