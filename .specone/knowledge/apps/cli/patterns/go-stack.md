## How we detect a language ecosystem

<!-- source: plugin/cli/src/specone/stack/go.py, updated: 2026-12-12 -->

One `detect_<lang>(app: AppFiles) -> EcosystemResult` per ecosystem (`stack/python.py`, `stack/node.py`, `stack/go.py`), merged in `detect_app` (`stack/detect.py`). Read manifests only through `AppFiles`; report a bad manifest with `invalid_warning`/`app.fail`, never raise. A new ecosystem also needs its marker in `apps.is_marker`, a finder in `modules.py`, and its enum in `docs/schemas/stack-1.schema.json`.

Paths: plugin/cli/src/specone/stack/go.py, plugin/cli/src/specone/stack/detect.py, plugin/cli/src/specone/stack/apps.py, plugin/cli/src/specone/modules.py
