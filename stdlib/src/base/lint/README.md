# `base:lint`

In-source lint override declarations consumed by `speclint` and `base:tooling:lint`.

## Key Types

- [`SpecLintOverrides`](SpecLintOverrides.spec) — Base `Partial` a class can extend to declare targeted `lintOverrides`.
- [`LintOverride`](LintOverride.spec) — Binds a [`LintRuleId`](LintRuleId.spec) to one or more [`LintTarget`](LintTarget.spec) entries (e.g., `LintTarget:Member(name: 'syntaxFail')`).
- [`LintRuleId`](LintRuleId.spec) — Enum of lint rule identifiers eligible for explicit suppression.
- [`LintTarget`](LintTarget.spec) — Scopes an override to a specific member or class.
