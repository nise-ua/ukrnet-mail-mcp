# Runtime dependency license inventory

Reviewed 2026-11-28 against PyPI release metadata for every registry package/version in `uv.lock`, plus the pinned `uv_build` backend. This inventory reports publisher-declared metadata; verify the distributed license files and obligations when bundling or redistributing dependencies. The marketplace package installs dependencies from PyPI rather than bundling their code.

A `pip-audit` check of the exported lock on the same date reported no known vulnerabilities after updating the MCP SDK to 1.30.0. Recheck advisories before each release. Platform-specific dependency paths and the build backend still need validation in their target environments.

- **Apache-2.0:** importlib-metadata 10.2.0, importlib-metadata 9.0.1, lazy-importer 0.1.0, python-multipart 0.0.32, python-multipart 0.0.34.
- **Apache-2.0 OR BSD-3-Clause:** cryptography 50.0.2.
- **BSD-3-Clause:** click 8.5.1, httpcore 1.0.9, httpx 0.29.0, idna 3.20, pycparser 3.11, pycparser 3.12, python-dotenv 1.2.4, pywin32-ctypes 0.2.3, secretstorage 3.5.0, sse-starlette 3.5.1, sse-starlette 3.7.1, starlette 1.10.0, starlette 1.7.0, uvicorn 0.54.0, uvicorn 0.55.0.
- **MIT:** annotated-types 0.8.0, anyio 4.16.0, attrs 26.1.0, h11 0.16.0, httpx-sse 0.4.3, jaraco-context 6.1.2, jaraco-functools 4.6.0, jeepney 0.9.0, jsonschema 4.26.0, jsonschema-specifications 2025.9.1, keyring 25.7.0, mcp 1.30.0, more-itertools 11.1.0, more-itertools 11.2.1, pydantic 2.14.4, pydantic-core 2.50.5, pydantic-settings 2.15.0, pydantic-settings 2.16.3, pyjwt 2.15.1, referencing 0.37.0, rpds-py 0.30.0, rpds-py 2026.9.1, typing-inspection 0.4.5, zipp 4.1.2.
- **MIT License:** backports-tarfile 1.2.0, exceptiongroup 1.3.2, jaraco-classes 3.4.0.
- **MIT OR Apache-2.0:** uv-build 0.11.7.
- **MIT-0:** cffi 2.1.1.
- **MPL-2.0:** certifi 2026.11.20.
- **PSF:** pywin32 312.
- **PSF-2.0:** typing-extensions 4.16.0.
