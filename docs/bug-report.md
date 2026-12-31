# Bug report

Important bugs only: security, wrong behaviour against a spec, data loss or a broken failure path. For each, give the issue or PR, what went wrong and, once fixed, the fix and its test.

## Open

None recorded.

## Fixed

All found in review 1 (#20), except the silent readers, which were found while planning the fixes (#30).

| What went wrong | Fix | Test |
|---|---|---|
| After an update, a browser could run old JavaScript with the new server, because the page and its files sent no `Cache-Control` header | `/` and every file in `/static` send `Cache-Control: no-cache`, so the browser asks first. An unchanged file is a short 304 answer | `test_page_and_its_headers`, `test_linked_files_load_with_the_right_type` (`tests/test_web.py`) |
| When the database failed during registration, the username and the Argon2 hash of the password were written to the server log | The database engine hides the values of a failed query (`hide_parameters`) | `test_a_failing_registration_logs_no_name_and_no_hash` (`tests/test_auth.py`) |
| The validator accepted a turn with half of a surrogate pair (a broken emoji). The choice was counted, but every answer for that run was a 500 | Such a text breaks the turn format | `test_wrong_value_or_extra_field` (`tests/test_turn_validator.py`) |
| The validator accepted texts and log messages that nobody can see, and two options with the same text if one had an invisible character | Invisible characters do not count in these checks | `test_wrong_value_or_extra_field`, `test_bad_log_line`, `test_same_text_with_an_invisible_character` (`tests/test_turn_validator.py`) |
| The validator accepted forbidden IP addresses with invisible characters, full-width digits or other dots, and IPv6 addresses after a label such as `src:` | Addresses are searched in the text as a reader sees it, also after a label | `test_unsafe_address` (`tests/test_turn_validator.py`) |
| About 55 requests at once with a slow database stopped the whole server for 30 seconds, also the page and `/health`, and many got a 500 | At most 15 requests use the database at once. Others wait up to 5 seconds without a thread, and then get 503 | `test_70_requests_at_the_same_moment`, `test_no_place_gets_free` (`tests/test_limits.py`) |
| 15 clients that asked for a picture and never read the answer kept all database connections, so every other request failed. This needed no login | The connection and the place are given back before the answer is sent | `test_the_place_is_free_before_the_answer` (`tests/test_limits.py`) |
| A body of 300 MB, without a login, raised the server's memory to about 1 GB | A body over 16 KB, or 300 KB for an upload, gets 413 and is not read further | `test_body_border`, `test_a_false_length` (`tests/test_limits.py`) |
