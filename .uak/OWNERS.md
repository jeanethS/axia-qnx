# Shared-file owners

One writer per shared file. Others ask the owner with `uak msg ID --kind request`. Patterns are relative, with no spaces; directories end in `/`.
An owner is not a prerequisite for everyone: consumers work on published contracts and mocks. To transfer ownership, open a PR to main.

| Pattern | Owner task |
|---|---|
| pyproject.toml | HACK-001 |
| uv.lock | HACK-001 |
| .env.example | HACK-001 |
| core/schemas.py | HACK-002 |
| core/taxonomy.py | HACK-002 |
| core/fakes.py | HACK-002 |
| tests/fixtures/ | HACK-002 |
| eval/ | HACK-004 |
| versions/estandar.json | HACK-007 |
| .uak/PROJECT.md | HACK-001 |
| demo/summary.json | HACK-010 |
