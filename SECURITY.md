# Security scope and reporting

MedAtlas is currently supported as a local research prototype:

- The application binds to `127.0.0.1`.
- Ollama is local by default. Model selection comes from trusted local configuration.
- Chroma is embedded through `PersistentClient`; its separate HTTP service is not run.
- HTTP requests cannot select embedding repositories or enable remote model code.
- The browser escapes retrieved/model text, restricts source URLs to HTTP(S), and
  restricts cross-origin browser access to the local application.
- Secrets, private local records/indexes, model weights and raw evaluation excerpts stay out of Git.
- The intentional exception is the attributed CC BY-labelled starter in `data/starter/`; hashes are checked before installation. Hashes detect corruption, not a maliciously replaced checkout.

Do not expose the application, Ollama or a Chroma server directly to the Internet.
Authentication, multi-user isolation, quotas and a deployment security review would
be required for a hosted service. A public source repository is not a hosted service.

## Dependency assessment — 8 December 2026

The original environment contained old packages and many scanner findings. A newer
minimal candidate environment was tested separately before adoption. Unused NLP,
plotting, multipart and orchestration dependencies were removed where the code no
longer imports them. Exact audit results and runtime compatibility checks belong
with the release assessment, not an unsupported “zero risk” claim.

The scanner still reports the following Chroma advisories without a published fix:

| Advisory | Affected path | Supported configuration assessment |
|---|---|---|
| CVE-2026-45829 / PYSEC-2026-311 | Chroma HTTP collection creation with untrusted model repositories | Not exposed by MedAtlas's embedded, fixed-model configuration |
| CVE-2026-45833 / PYSEC-2026-3814 | Chroma HTTP collection update / remote model code | Not exposed by the supported configuration |
| CVE-2026-45831 / PYSEC-2026-3815 | Chroma HTTP RBAC tenant scoping | No Chroma HTTP service or multi-tenant RBAC is deployed |
| CVE-2026-45830 / PYSEC-2026-3813 | Chroma HTTP cross-tenant access | No Chroma HTTP service or tenant API is exposed |

This is a reachability assessment, not an upstream patch or security certification.
It must be revisited if Chroma is hosted, untrusted model paths become configurable
through an API, deployment bindings change, or upstream fixes become available.
Keep the raw scanner output and do not hide unrelated future findings behind these
exceptions. Recheck this assessment by 8 January 2027.

## Repository preflight

`python -m evaluation.preflight` checks tracked/unignored files and available Git
history for common credential patterns without printing matched credentials.
This best-effort scan cannot prove that every secret format has been detected.
Historical contact details were identified for owner-authorized cleanup before publication.
Never force-push rewritten history or rotate credentials without the appropriate
owner authorization and a backup. A separately backed-up, owner-authorized history cleanup is recorded in the release preparation report.

## Reporting a problem

If this repository is still private, report issues through the owner's private
channel. Before public release, enable GitHub private vulnerability reporting if
available and designate the maintainer's preferred private reporting channel.
Do not place credentials, patient details or exploit payloads in public issues.
No private reporting address is invented in this document.

Primary advisory records: [collection creation](https://github.com/advisories/GHSA-f4j7-r4q5-qw2c), [collection update](https://github.com/advisories/GHSA-36p7-vc44-83pf), [RBAC scope](https://github.com/advisories/GHSA-xph7-9rjv-w5fr), [tenant access](https://github.com/advisories/GHSA-2wm9-hf6c-p5cr).
