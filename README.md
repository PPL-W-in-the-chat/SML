# SML lexical analyzer

This project combines the React/Vite interface with the authoritative Python
lexer in `backend/lexer.py`.

Lexer design and CLI documentation live in `backend/README.md`. Demo-ready SML
inputs and their expected outcomes are documented in `examples/README.md`.

## Local setup

Install the frontend and backend dependencies:

```powershell
corepack pnpm install
python -m pip install -r requirements.txt
```

Start the Python API in one terminal:

```powershell
npm run dev:api
```

Start the website in another terminal:

```powershell
npm run dev
```

The `npm run` commands work even when `pnpm` is not installed globally. The
repository pins its package manager version, so `corepack pnpm ...` can be used
for lockfile-aware dependency installation.

Vite proxies requests under `/api` to `http://127.0.0.1:8000`. Set
`SML_API_URL` before starting Vite if the API uses a different address.

## Parser diagnostics

The parser collects syntax errors by recovering at statement and block
boundaries. Diagnostics include locations and suggestions; the partial parse
tree retains successfully parsed statements. Semantic analysis stays blocked
when syntax errors are present.

With valid syntax, semantic analysis collects errors across statements,
conditions, branches, and functions. Failed declarations are marked invalid
so checks that depend on their types do not produce repeated diagnostics.
An invalid function signature prevents analysis of that function's body and
dependent calls; other functions are still checked. Diagnostics are reported
in source order. The semantics output includes an `errors` array and retains
`error` as its first entry on failure.

`POST /api/parse` returns an `errors` array (empty on success). The existing
`error` field contains the first diagnostic for compatibility. The parser UI
and analyzer CLI report all collected syntax and semantic errors. Lexical
failures in the parser's scanner still stop at the first error. Within a
single expression, analysis stops at its first error.

Unsupported characters are reported as lexical errors, including inside
strings and comments. They prevent parsing and semantic analysis; both
panels explain that analysis is blocked. Malformed forms composed of supported
characters, such as unterminated strings, retain their syntax-error labels.

Recovery is best effort: malformed nesting can hide later errors or produce
follow-on diagnostics. Correct the earlier errors and analyze again.

## Checks

```powershell
python -m unittest backend.test_server backend.test_examples backend.test_operators backend.test_words
npm run build
```
