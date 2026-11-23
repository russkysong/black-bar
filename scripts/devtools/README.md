# Owner-only tooling

Eval harnesses, corpus generators, and one-off check scripts live here.

They are **not** part of the installable product. End users who clone Black-Bar
to run the app can ignore this directory.

```bash
.venv/bin/python scripts/devtools/eval/run_eval.py --mode deterministic --corpus tests/corpus/held_out --recursive
.venv/bin/python scripts/devtools/corpus/gen_contracts.py
```
