# boodle

A Blood-language port of [Noodle](../noodle), a terminal client for Moodle.

The network layer shells out to `curl` (system OpenSSL/GnuTLS) instead of using Blood's
pre-alpha, unaudited `pkg/tls`. Request URLs and form bodies (which carry passwords and
`wstoken`s) are passed through `curl --config -` on stdin, never in argv or in a temp file.
The saved session is written atomically with mode `0600`.

## Status

Ported from Noodle's `moodle.rs`, `session.rs`, `paths.rs`, `config.rs`, `state.rs`,
`cache.rs`, `dates.rs`, `appearance.rs`, `downloads.rs`, `fake.rs`, and `tui.rs`:

- **CLI:** `auth` (seamless browser SSO via registered `boodle://` handler, `--manual` paste fallback, or
  `--password`), `auth-callback <URL>` (desktop handler target), `status [--verify]`, `courses`, `fetch`,
  `logout`, `config download-dir [PATH | --reset]`,
  `config course-dir <COURSE> [PATH | --reset]`, `--help`, `--version`, and the TUI (`boodle` or
  `boodle --fake`).
- **Moodle client:** URL normalization, SSO launch URL/passport, mobile-token parsing,
  password login, site info, courses, course contents (sections/modules/files), pages, forum
  discussions/posts, assignment details + submission status, course assignments, authenticated
  URLs, downloads, file-link detection/naming, and Moodle API error mapping (`invalidtoken` /
  `tokenexpired`). HTML is stripped from course/section/module/forum/assignment content.
- **Auth callback:** writes `$XDG_DATA_HOME/applications/boodle-auth.desktop` (or
  `~/.local/share/applications`) and registers `x-scheme-handler/boodle` via `xdg-mime`/`gio`;
  a `0600` Unix socket in `$XDG_RUNTIME_DIR/boodle/` receives the redirect from the browser.
- **Persistence:** XDG paths, `0600` atomic session, `config.json` (theme, course themes,
  app-wide download directory, per-course download directories), `state.json` (done markers,
  weekly marks, attached local files and companion PDFs), `cache.json` (courses + sections keyed
  by site and user).
- **TUI (`pkg/tui`):**
  - Sidebar with academic-term groups, only the current term open initially, archived toggle (`H`),
    `/` live search (courses or current course content), favourites, progress, click/scroll
    support, 10 colour themes with first-run picker and live preview.
  - Course outline with sections, modules, current-week auto-open (other sections and undated
    courses start collapsed), completion checkboxes, weekly marks (`m`), attached local files
    (`a` with Tab path completion), fold/unfold (`Enter`/`Space`, `z`/`Z`).
  - Detail views: module text/page content, file lists, URL/label pages, forum discussion
    list and thread with attachments, assignment view with due date/status/grade, and text
    preview for local files and downloaded text (HTML files are rendered as text).
  - Actions: download file/all (`d`/`D`), open via `xdg-open` (`o`), open links (`g`, `1–9`
    picker with authenticated Moodle URLs and `[FILE]`/`[LINK]` marking, `Space` mark, `a` all
    files, `d`/`D` download), mark done (`x`), compile `.typ`/`.tex` (`c`), open/link companion
    PDF (`p`/`P`), unlink local file (`Delete`), upcoming deadlines modal (`u`), settings modal
    (`t`, including per-course download dir), help (`?`).
  - Live network calls are synchronous (curl subprocess); startup loads disk cache, then
    refreshes courses/sections before entering the TUI, and `r` refreshes on demand.

Not ported yet: inline Kitty image preview (images open via `xdg-open`), `$EDITOR` launch
from inside the TUI, and background/asynchronous refresh.

## Build and test

Requires Blood 0.0.19 and Clang 16+.

```sh
blood check
blood test
blood build -o ./boodle
blood lint main.blood app.blood tui.blood tui_view.blood tui_tests.blood moodle.blood auth.blood \
  model.blood fake.blood dates.blood config.blood state.blood cache.blood appearance.blood \
  downloads.blood paths.blood session.blood error.blood
```

## Try it against the mock server

```sh
python3 scripts/mock_moodle.py 18765 &
export XDG_DATA_HOME=/tmp/boodle-xdg/data
export XDG_CONFIG_HOME=/tmp/boodle-xdg/config
export XDG_CACHE_HOME=/tmp/boodle-xdg/cache

./boodle --fake                                    # offline demo TUI
printf 'ada\ns3cret\n' | ./boodle auth http://127.0.0.1:18765 --password
./boodle                                           # live TUI against mock Moodle
./boodle status --verify
./boodle courses
./boodle fetch http://127.0.0.1:18765/webservice/pluginfile.php/1/hello.txt
./boodle logout
```

## Port notes (Rust -> Blood)

Easy: `std.json` derives (missing `Option` fields decode as `None`), `std.enc` base64,
`std.url`, `std.sys.spawn_stdin` + `PipeChild` for `curl --config -`, `AtomicFile` with mode
`0600`, `std.test.TempDir`, and `?`/`catch` for error mapping.

Friction worth knowing before extending the port:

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
- `pkg/tui` callbacks (`draw`, `on`, `on_event`) inherit the enclosing `run_app` needs row,
  so synchronous filesystem/process calls work inside the event loop.
