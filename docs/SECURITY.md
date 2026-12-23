# Security Policy

**English** · [Türkçe](SECURITY.tr.md) · [README](../README.md)

AI IQ 300 runs commands, edits files and drives a browser on your computer, so security reports are taken seriously.

## Supported versions

Only the newest release gets security fixes. Please update before reporting.

| Version | Supported |
|---|---|
| [Latest release](https://github.com/AppsTRDesign/AI-IQ-300/releases/latest) | ✅ |
| Older releases | ❌ |

## Reporting a vulnerability

**Please do not open a public issue for a security problem.**

1. Report it privately on GitHub: [Security → Report a vulnerability](https://github.com/AppsTRDesign/AI-IQ-300/security/advisories/new).
2. Describe the problem, the affected version, the steps to reproduce it and what an attacker could do with it. A
   proof of concept helps; never include real API keys or other people's data.
3. You get an answer within **7 days**. A confirmed issue is fixed in a new release as soon as possible, and you are
   credited in the release notes unless you prefer otherwise.

## What counts

- Commands, file writes or network calls that bypass the permission mode (Ask for approval / Approve for me / Full access) or the
  destructive-command fence.
- A way for a web page, a document, an MCP server or a model's output to make the app run something the user did not
  approve (prompt injection that crosses an approval).
- API keys, tokens or the remote-control pairing leaking out of `data/` (into logs, the chat, exports, release zips or
  the network).
- The remote-control server (phone pairing) accepting a device that was never paired.
- Path traversal out of a task folder through the file tools.

## Out of scope

- Anything you approved yourself in Full access mode: that mode is meant to run without asking.
- What a model writes or says (wrong answers, refusals); please report those as normal bugs.
- Problems in third-party services, models or MCP servers; report those to their owners.

## How the app protects you

- Everything runs locally; API keys stay in `data/secrets.json` on your computer and are never sent anywhere except to
  the provider they belong to.
- Three permission modes, a fence for destructive commands, and child processes with a restricted environment.
- The app answers only under this computer's own names and to the addresses you allowed, and an HTML or SVG file from a
  chat is shown shut off from it.
- Remote control works only with devices paired by QR code, and every pairing can be revoked.
- `data/`, `chat/` and `workspace/` are never part of a release.
