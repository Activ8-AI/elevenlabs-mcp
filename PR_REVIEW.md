# PR Review: Issue #63 — Add an option to return MCP results as resource items (PR #80 + #81)

## PR Summary

This PR adds a configurable output mode (`ELEVENLABS_MCP_OUTPUT_MODE`) to the ElevenLabs MCP server, allowing generated files (audio, transcripts, etc.) to be returned as MCP `EmbeddedResource` objects (base64-encoded) instead of, or in addition to, being saved to disk. Three modes are supported: `files` (default, preserves existing behavior), `resources` (returns data inline without disk writes), and `both`. A new resource handler (`elevenlabs://{filename}`) enables MCP clients to fetch previously generated files. Includes a version bump to 0.9.0.

---

## What's Good

- **Well-scoped feature**: Addresses a real need for containerized/serverless environments where disk access is unavailable or undesirable.
- **Backward compatible**: The default mode is `files`, preserving existing behavior for all current users.
- **Centralized output handling**: The `handle_output_mode` utility avoids duplicating file-write + resource-creation logic across every tool function.
- **Proper MCP types**: Uses `EmbeddedResource` with `BlobResourceContents`/`TextResourceContents` for tool responses and `Resource` for the resource handler, which is correct per MCP spec.
- **Dynamic tool descriptions**: `get_output_mode_description()` updates tool descriptions at startup to reflect the configured mode, so MCP clients see accurate information.
- **Early validation**: The output mode is validated at module load time with a `ValueError`, preventing silent misconfiguration.
- **Documentation**: README and `server.json` are updated comprehensively.

---

## Issues & Risks

### BLOCKER (must fix before merge)

**1. Path traversal vulnerability in `get_elevenlabs_resource`** — `server.py:153-191`

The resource handler constructs a file path from the URI parameter with zero validation:

```python
file_path = output_path / filename
```

A malicious or crafted URI like `elevenlabs://../../../etc/passwd` would resolve to an arbitrary filesystem path because Python's `Path.__truediv__` does not prevent traversal. There is no check that `filename` is a simple filename (no `/`, `..`, or absolute paths). This is a **file disclosure vulnerability**.

**Fix required**: Validate that `filename` contains no path separators and resolve + check the final path stays within `output_path`:

```python
if '/' in filename or '\\' in filename or '..' in filename:
    raise ValueError(f"Invalid filename: {filename}")
resolved = (output_path / filename).resolve()
if not str(resolved).startswith(str(output_path.resolve())):
    raise ValueError(f"Path traversal detected: {filename}")
```

---

**2. Resource URIs embed full filesystem paths** — `utils.py:280-290`, `utils.py:293-331`

`make_output_file()` returns a **full `Path`** (e.g., `Path('/home/user/Desktop/tts_hello_20250403_164949.mp3')`). This is passed as the `filename` argument to `handle_output_mode`, which then passes it to `generate_resource_uri`:

```python
return f"elevenlabs://{filename}"
# Produces: elevenlabs:///home/user/Desktop/tts_hello_20250403_164949.mp3
```

This is:
- **Incorrect**: The URI should be just the filename, not the full path.
- **Information disclosure**: Leaks filesystem structure to MCP clients.
- **Incompatible with the resource handler**: `get_elevenlabs_resource` expects a bare filename and reconstructs the path from `base_path`. A full-path URI would never match correctly (or would only match by accident).

**Fix required**: Extract just the filename from the path before creating the URI. Either change `handle_output_mode` to do `Path(filename).name` or change callers to pass just the name.

---

### HIGH (strongly recommended before merge)

**3. `speech_to_text` success message reports the input path, not the output path** — `server.py:370`

```python
success_message = f"Transcription saved to {file_path}"
```

This is an f-string, so `{file_path}` is **immediately interpolated** to the INPUT file path (from `handle_input_file`). Unlike `text_to_speech` which correctly uses `{{file_path}}` (double braces to produce a literal `{file_path}` for later substitution), this message tells the user their transcript was "saved to" the audio file they transcribed, which is incorrect and confusing.

**4. Zero tests for all new utility functions** — `tests/test_utils.py`

The following new functions have no test coverage:
- `get_mime_type`
- `generate_resource_uri`
- `create_resource_response`
- `handle_output_mode` (the core routing function)
- `handle_multiple_files_output_mode`
- `get_output_mode_description`

This is a feature-sized addition (~220 lines of new utility code) with no tests. The existing test file only covers pre-existing utilities.

**5. `compose_music` description not updated** — `server.py:1152-1163`

Every other file-producing tool was updated to use `f"""...{get_output_mode_description(output_mode)}..."""`, but `compose_music` still uses a static description mentioning "save the output audio file to a given directory." This is inconsistent and will confuse MCP clients when `resources` mode is active.

---

### MEDIUM (can be addressed soon after)

**6. Brittle string parsing in `handle_multiple_files_output_mode`** — `utils.py:404-417`

File paths are extracted from success messages via split-on-"." parsing:

```python
path = (
    text.split("File saved as: ")[1].split(".")[0]
    + "."
    + text.split(".")[-1].split(" ")[0]
)
```

This assumes: (a) exactly one "." in the path (for the extension), (b) no trailing text after the path, (c) the message format is exactly "File saved as: ". This works for the current `text_to_voice` use case only by accident. If any message format changes or if a filename contains multiple dots, this breaks silently.

**7. `success_message: str = None` and `additional_info: str = None` type annotations** — `utils.py:339`, `utils.py:390`

These should be `str | None = None` (or `Optional[str]`). Passing `None` for a `str`-typed parameter is incorrect per Python's type system and will cause type checker warnings.

**8. `handle_output_mode` `filename` is actually a full `Path`, not a filename** — `utils.py:334-384`

The parameter is named `filename` and typed `str`, but the actual values passed in are return values of `make_output_file()`, which are full `Path` objects. This naming/typing mismatch makes the code confusing and contributes to the URI bug (BLOCKER #2).

**9. Potential memory pressure with large files in `resources`/`both` mode**

In `resources` mode, the entire file is base64-encoded in memory. Audio files from TTS or music composition can be large. There's no size limit or warning.

---

### LOW (nitpicks / style / polish)

**10. Missing blank line between `parse_location` and `get_mime_type`** — `utils.py:244-245`

PEP 8 requires two blank lines between top-level function definitions.

**11. Missing blank line between `format_diarized_transcript` and `@mcp.resource`** — `server.py:152-153`

Same PEP 8 issue.

**12. Inconsistent error handling for text decode failures**

In `get_elevenlabs_resource` (server.py:182-185), a `UnicodeDecodeError` calls `make_error()` (which raises). In `create_resource_response` (utils.py:320-322), the same situation silently falls back to binary encoding. The fallback-to-binary approach is more robust and should be used consistently.

**13. `.env.example` still missing trailing newline**

---

## Cleanup Suggestions

1. **Introduce a data class or namedtuple for output results** instead of having `handle_multiple_files_output_mode` parse strings. Something like `OutputResult(file_path: Path, data: bytes)` would eliminate the fragile parsing entirely.

2. **Normalize `make_output_file` return type**: It currently returns a full `Path`, but callers treat the variable as a "filename". Either rename it to make clear it returns a full path, or change it to return just the filename and have callers construct the full path.

3. **Use `mimetypes` standard library** instead of maintaining a custom MIME type dictionary. `mimetypes.guess_type(filename)` handles all common types and is maintained by the Python team.

4. **Consolidate the two resource-creation paths**: `get_elevenlabs_resource` (server.py) and `create_resource_response` (utils.py) both create resource objects with overlapping but inconsistent logic. The resource handler should reuse `create_resource_response` where possible.

---

## Test Gaps

**Critical**: No tests exist for any of the new code. Specifically:

- **`handle_output_mode`**: Needs tests for all three modes (`files`, `resources`, `both`), verifying files are written when expected, resources are returned with correct MIME types and URIs, and the success message templating works.
- **`handle_multiple_files_output_mode`**: Needs tests for each mode with multiple files.
- **`get_mime_type`**: Needs tests for known extensions, unknown extensions (fallback to `application/octet-stream`), and edge cases (leading dots, uppercase).
- **`create_resource_response`**: Needs tests for text vs. binary files, including the `UnicodeDecodeError` fallback path.
- **`get_elevenlabs_resource`**: Needs tests including path traversal attempts.
- **Integration-level tests**: At least one test per modified tool function (`text_to_speech`, `speech_to_text`, `text_to_sound_effects`, etc.) with mocked API calls to verify the output mode routing works end-to-end.

The lack of tests is especially concerning given the security issues identified. A path traversal test would have caught BLOCKER #1.

---

## Design Commentary

The overall approach of centralizing output mode handling in utility functions is sound. The feature fills a real gap for MCP clients that don't have filesystem access.

However, the implementation has a **structural tension**: the existing codebase was designed around file-path-based workflows, and bolting on resource-based responses required parsing file paths out of human-readable strings and passing `Path` objects through parameters named `filename`. This friction led to the two blockers.

A cleaner architecture would separate "generate the data" from "deliver the data." Each tool would produce raw bytes + metadata, and a single delivery layer would handle files/resources/both. The current approach embeds the delivery logic correctly in `handle_output_mode` but doesn't cleanly separate the metadata (filename, MIME type, success context) from the file-path-based legacy patterns.

The resource handler (`elevenlabs://{filename}`) is a good addition for `both` mode but introduces a new attack surface that needs input validation. Resource URIs are user-facing and should be treated as untrusted input.

---

## Merge Recommendation

### BLOCK MERGE

Two blockers must be resolved:

1. **Path traversal vulnerability** in the resource handler — this is a security issue that allows reading arbitrary files from the server's filesystem.
2. **Resource URIs contain full filesystem paths** — this causes resources to be unretrievable via the resource handler and leaks filesystem information.

Additionally, before merge:
- Fix the `speech_to_text` success message (HIGH #3)
- Fix the `compose_music` description inconsistency (HIGH #5)
- Add tests for at least `handle_output_mode` and `get_elevenlabs_resource` (HIGH #4)
- Fix the `str = None` type annotations (MEDIUM #7)
