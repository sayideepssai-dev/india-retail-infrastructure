# Security policy (Version 0.1)

## Supported versions

| Version | Supported |
| --- | --- |
| 0.1.x | Yes |

Version 0.1 is an offline data-validation foundation. It has no server, network
client, database connection or credential handling.

## Threat model and safe usage

- All validation is local and offline: `source_url` and `website` values are
  syntax-checked only and are never fetched.
- Input JSON files are parsed with the Python standard library; no `eval`,
  `exec`, deserialization of pickles or shell invocation occurs on dataset
  content.
- Only run validation on files you trust enough to read from disk. Very large
  or deeply nested JSON files can consume significant memory or time.
- Never commit credentials, API tokens, private keys, `.env` files, personal
  contact information or unpublished private datasets to `data/` or anywhere
  else in the repository.

## Reporting a vulnerability

Please report security issues privately through GitHub's private vulnerability
reporting for this repository rather than opening a public issue. Include the
affected version, reproduction steps and potential impact; do not include real
secrets in the report. For non-sensitive bugs and data-quality issues, open a
regular GitHub issue following [CONTRIBUTING.md](CONTRIBUTING.md).
