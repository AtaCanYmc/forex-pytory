# Terminal Demonstrations

Reproducible terminal demonstrations for `forex-pytory`, recorded with [Charmbracelet VHS](https://github.com/charmbracelet/vhs).

## Recorded Demos

| Demo | Tape | Script | Outputs |
| --- | --- | --- | --- |
| CLI & SQLite Export | `demos/cli.tape` | `demos/scripts/demo_cli.py` | `docs/images/demos/cli-demo.{gif,mp4}`, `cli-poster.png` |
| Economic Intelligence | `demos/intelligence.tape` | `demos/scripts/demo_intelligence.py` | `docs/images/demos/intelligence-demo.{gif,mp4}`, `intelligence-poster.png` |
| Developer CLI Reference | `demos/developer.tape` | — | `docs/images/demos/developer-demo.{gif,mp4}`, `developer-poster.png` |

## Re-rendering

```bash
make demo
```

Individual targets: `make demo-cli`, `make demo-intelligence`, `make demo-developer`.
All scripts use offline synthetic demonstration data.
