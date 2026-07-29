# `audit_sources`

Deterministically checks a supplied list of source URLs for duplicate URLs and
domain diversity. The tool does not access the network and does not judge whether
the claims inside a source are true.

## Use when

- the user explicitly asks to inspect, audit, deduplicate, or check the diversity
  of source URLs already present in the conversation;
- a research workflow already has URLs and needs a quick source-distribution check.

## Do not use when

- the user wants to discover new sources (`lookup`);
- the user wants to read a page (`fetch`);
- no source URLs have been supplied yet.

## Arguments

- `urls` (required): one or more absolute HTTP(S) URLs.
- `min_unique_domains` (optional, default `2`): minimum number of distinct domains
  required for the diversity target to pass.

## Result contract

On success, `error` is `null` and the result contains counts, normalized domains,
duplicate URLs, a diversity flag, warnings, and normalized items. Invalid or
missing URLs return a stable error code and do not trigger network requests.
