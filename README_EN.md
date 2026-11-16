# Baseer AI
Owner: Khaled Ahmad Masad Salman.  
Copyright © 2026 Khaled Ahmad Masad Salman. All rights reserved.

Arabic accessible visual assistant, built as a single-origin React/Vite frontend plus FastAPI service. This is a tested engineering release, **not a certified production launch and not deployed to Render**.

## Start
On Windows install Python 3.12 x64 and Node 22.12+ LTS, extract the entire archive, then double-click START_BASEER.bat. Python dependencies install in .venv. Tesseract must be installed; the launcher can offer an interactive winget install on Windows, with user approval. Small OCR/detector weights are included and SHA-256 verified. No virtualenv, node_modules, credentials or user database is distributed. On Linux run `bash START_BASEER.sh` after installing Tesseract system dependencies. The browser opens localhost:8000. Ctrl+C stops the owned child process.

## Real engines
Tesseract ara+eng OCR and YOLOX-Nano ONNX detection run locally without an API key. Scene reasoning/image questions require a configured vision model. Copy .env.example to .env (launcher does this), set VISION_PROVIDER to ollama or openai, configure the corresponding endpoint/model and local key, then restart. The latter is an OpenAI-compatible protocol adapter, not a vendor lock. Cloud processing requires user consent in settings. No custom model was trained.

Web Speech API is wired to actual browser speech recognition and speech synthesis. Support, Arabic voices, recognition accuracy and processing locality depend on the browser/OS and were not physically voice-tested. Browser fake-camera capture was tested; physical phone camera/microphone were not.

## Privacy/security
Images remain transient and are not stored by application code. EXIF/comments are stripped before vision API submission. Optional text history lasts up to 30 days, with lazy cleanup on session bootstrap and scripts/cleanup.py for external maintenance. PostgreSQL is mandatory in production; SQLite is development only. Anonymous 256-bit browser sessions, CSRF checks, request size/pixel limits, DB-backed limits, no API keys on frontend, no API response caching, safe failures and CSP are implemented. This is not a full account/billing/RBAC system.

## Checks
`pip install -r requirements-dev.txt`, `python -m pytest -q`.
`npm ci --prefix frontend && npm run build --prefix frontend`.
Browser integration: install Playwright Chromium and OS libraries; start server, then `python scripts/browser_smoke.py`. Uses explicitly synthetic camera hardware. Optional BASEER_TEST_PHOTO accepts a consented cat photo to rerun a real-photo detector assertion; it is not bundled. English/Arabic synthetic text fixtures need Linux fonts; absent fonts cause declared skips.

See TEST_REPORT_AR.md and evidence/ for actual evidence, not promised capabilities. PostgreSQL 16 was exercised locally; Render's configured PostgreSQL 17 and Docker image have not been platform-tested. Render requires the owner's own private repository, account authorization, payment approval, environment secrets and deployment verification. No accounts were accessed or repositories published.

Separate local developer agent: tools/developer_agent.py uses real LLM tool-calling when configured, human-approved writes and test/build execution, protected paths, no public server integration. Full LLM cycle is untested without credentials.

Never use this app for crossing roads, obstacle-free guarantees, medicine dosage, identification or medical diagnosis. Not a replacement for a white cane. Remaining commercial blockers include physical accessible-user acceptance tests, real provider tests, legal/data processor review, independent security review, DB migrations, backups/restore drills, abuse/billing controls and load testing.
