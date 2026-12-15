# Security policy

## Supported versions

Nowsaz is pre-1.0. Only the latest release receives fixes.

## Reporting a vulnerability

Please **do not** open a public issue. Report it privately through
[GitHub security advisories](https://github.com/kamran254/Noosaaz/security/advisories/new).
You can expect a first response within 7 days.

Nowsaz reads untrusted source trees. Issues of particular interest:

- crashes, hangs or unbounded memory use on crafted input files;
- path traversal or symlink handling that reads outside the scanned directory;
- (later phases) any path by which scanned code, or LLM output, gets executed.
