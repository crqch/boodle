# boodle

A Blood-language spike of [Noodle](../noodle)'s Moodle client and authentication layer.

The network layer shells out to `curl` (system OpenSSL/GnuTLS) instead of using Blood's
pre-alpha, unaudited `pkg/tls`. Request URLs and form bodies (which carry passwords and
`wstoken`s) are passed through `curl --config -` on stdin, never in argv or in a temp file.
The saved session is written atomically with mode `0600`.

## Status

Ported from Noodle's `moodle.rs`, `session.rs`, `paths.rs`, and the auth/status CLI:

- URL normalization (`normalize_base_url`)
- SSO launch URL + passport (`build_sso_launch_url`, `generate_passport`)
- Token parsing: `moodlemobile://token=...` (2- and 3-part base64, percent-encoded, raw wstoken)
- Password login (`login/token.php`) and token verification (`core_webservice_get_site_info`)
- Moodle REST calls (`core_webservice_get_site_info`, `core_enrol_get_users_courses`) with
  API-error mapping (`invalidtoken` / `tokenexpired` -> "Session expired")
- Authenticated URLs and `fetch` via `curl` (follows redirects up to 10)
- Session load/save/remove under `$XDG_DATA_HOME/boodle/session.json` (0600, atomic, fsynced)
- Hidden password/token prompts via `stty -echo`
- Commands: `auth`, `status`, `courses`, `fetch`, `logout`, `--help`, `--version`

Not ported yet: the 5.7k-line TUI, config/cache/local state, previews, downloads to files,
pages/forums/assignments, HTML stripping, date logic.

## Build and test

Requires Blood 0.0.19 and Clang 16+.

```sh
blood check
blood test
blood lint
blood build -o ./boodle
```

## Try it against the mock server

```sh
python3 scripts/mock_moodle.py 18765 &
export XDG_DATA_HOME=/tmp/boodle-xdg/data
export XDG_CONFIG_HOME=/tmp/boodle-xdg/config
export XDG_CACHE_HOME=/tmp/boodle-xdg/cache

printf 'ada\ns3cret\n' | ./boodle auth http://127.0.0.1:18765 --password
./boodle status --verify
./boodle courses
./boodle fetch http://127.0.0.1:18765/pluginfile.php/1/hello.txt
./boodle logout
```

## Port notes (Rust -> Blood)

Easy: `std.json` derives (missing `Option` fields decode as `None`), `std.enc` base64,
`std.url`, `std.sys.spawn_stdin` + `PipeChild` for `curl --config -`, `AtomicFile` with mode
`0600`, `std.test.TempDir`, and `?`/`catch` for error mapping.

Friction worth knowing before the TUI port:

- `let mut` is gone; locals are mutable by default. `mut` appears only on params/call sites.
- Signature order is `needs { .. } fails { .. }`, and a `needs` block is not a trailing
  comma list across lines.
- Borrowed match bindings need explicit `.clone()` when returned/stored; a `Vec` of `str`
  loop needs `for c in move raw` plus a `move` parameter to move fields out.
- `?` on a call with both a failure effect and an `Option` result unwraps the failure; use
  `?? .None` or `match` for the `Option`.
- Strings have no `\` line continuation; use `"""` blocks.
- Linear values (`PipeChild`, `AtomicFile`) must be consumed on every path; `errdefer` can't
  double-own something a later `commit` consumes.
- `std.url.push_query` assumes an existing `?`/`&`; `push_with_query` is the one that adds it.
