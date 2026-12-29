# Contributing

## Branching

- `main` — protected; PRs only
- `feat/<short-desc>` — new features
- `fix/<short-desc>` — bug fixes
- `docs/<short-desc>` — documentation

## Commit Conventions

Conventional Commits:

```
feat(llm): add ollama provider adapter
fix(config): handle missing env prefix
docs: update setup guide
```

## PR Checklist

- [ ] `ruff check` + `ruff format` pass
- [ ] `mypy src/aegis_rag/` clean
- [ ] `pytest` green (≥ 90 % coverage on changed modules)
- [ ] No new `# noqa` without justification
- [ ] Secrets never in code or tests (use `SecretStr` + env)

## Code Review Focus

- Domain layer must have **zero** infrastructure imports
- New providers: implement `ILLMProvider` + add `match` arm in `build_provider`
- New config fields: add to the appropriate sub-config, not top-level `Settings`
