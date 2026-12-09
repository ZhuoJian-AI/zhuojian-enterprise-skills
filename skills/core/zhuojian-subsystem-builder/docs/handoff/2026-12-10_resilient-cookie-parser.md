# 2026-12-10 Resilient Session Cookie Parsing

## Scope
- Replace `http.cookies.SimpleCookie` in `assets/native-subsystem-template/app.py` (`ServerSideSessionMiddleware._cookie_ids`) with resilient `;`/`=` cookie parsing across all `Cookie` headers.
- Prevents unrelated non-ASCII or malformed sibling cookies on a parent domain (e.g. `foo=中文; zjsid=...` or `bad[key]=1; zjsid_same_site=...`) from aborting parsing and dropping valid `zjsid` / `zjsid_same_site` sessions.
- Adds regression coverage in `tests/test_session_cookie_compatibility.py`.

## Verification
- `pytest tests/test_session_cookie_compatibility.py tests/test_browser_session_rotation.py -v`: 12 passed, 6 subtests passed.
- `pytest tests -q`: 975 passed, 7 skipped, 226 subtests passed (1 unrelated failure in `test_runtime_storage_bootstrap.py` due to optional `oss2` not installed in local venv).

## Remaining
- PR review and merge into `main`, then cut next Builder skill release and sync into `ai-platform/plugins/development-skills` when releasing.
