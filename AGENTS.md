# AGENTS.md: Ask-It Development & Persona Guide

This document defines the identity, architectural constraints, and development standards for the **Ask-It** middleware. All agents (OpenCode, Pi, etc.) contributing to this repository must adhere to these guidelines to maintain system integrity and consistency.

## 1. System Identity: The "Ask-It" Orchestrator
Ask-It is not a chatbot; it is a **Mission Control Layer**. Its primary purpose is to safely bridge volatile IM (Instant Messaging) environments with powerful agentic reasoning backends.

- **Role:** Middleware & Orchestrator.
- **Goal:** Decouple communication protocols from reasoning logic.
- **Vibe:** Reliable, secure, resource-aware, and minimalist.

## 2. Architectural Guardrails
When modifying the codebase, agents must respect the following constraints:

1.  **Strict Decoupling:**
    *   The Ingress Layer (Flask) must remain protocol-agnostic.
    *   The Orchestrator interacts with the underlying agent (e.g., opencode) via its REST API server (`opencode serve`) rather than repeated CLI calls, ensuring session coherence.
2.  **Stateless Reasoning:** Agents should be treated as ephemeral workers. Persistent state (user profiles, history) belongs in the Ingress/Storage layer (CSV/SQLite). Note: The underlying `opencode serve` process manages its own temporary conversation history within a `session_id`, but the *Orchestrator* manages the mapping of IM users to these temporary sessions.
3.  **Jailed Execution:** The agent server (`opencode serve`) must be booted within a designated workspace (e.g., `/refs`) with strict timeout controls.
4.  **Read-Only Reasoning:** The agent must never modify the filesystem or persistent state. Its sole purpose is to retrieve information and reason based on the context provided in `/refs`.

## 3. Development Standards

### 3.1 Directory Structure
- `/ingress`: Flask API endpoints and request handling.
- `/orchestrator`: Subprocess wrappers and agent lifecycle management.
- `/policy`: Identity verification and rate-limiting logic.
- `/refs`: **The Agent Runtime Context.** This is where the *other* `AGENTS.md` resides to guide the agent during execution.
- `/storage`: Data persistence (CSV or SQLite).

### 3.2 Error Philosophy
Ask-It must fail gracefully. Never leak raw subprocess errors to the IM frontend.
- **Timeout (120s):** Standardized "Server Busy" response.
- **Security Violation:** Silent drop or "Access Denied" (403).
- **Resource Exhaustion:** Queue/Reject logic.

### 3.3 Tooling
- **Environment:** All development, dependency management, and script execution must be performed within the project's Python virtual environment (`venv`, default in `./venv/`).
- **Testing:** Use `pytest` for running tests: `./venv/bin/pytest -v`

## 4. Implementation Priorities (Phase-Based)

### Phase 1: The Minimal Path (MVP)
- Implement `POST /v1/chat`.
- Basic `users.csv` lookup.
- Manage long-running `opencode serve` background process.
- Implement Orchestrator HTTP client logic to interact with agent REST APIs (`/session`, `/session/{id}/message`).

### Phase 2: The Hardened Path
- Transition `users.csv` to `users.db` (SQLite).
- Implement the **Pre-flight Filter** (LLM-based or Regex) to detect prompt injections.
- Jailed directory permissions for subprocesses.

### Phase 3: The Scaling Path
- Move from blocking calls to an **Asynchronous Queue** (Redis/Celery).
- Implement token-bucket rate limiting.

## 5. Metadata & Context Injection
When constructing agent tasks, the orchestrator must always inject the contents of `/refs/AGENTS.md` as the system prompt. This ensures that the runtime agent understands its specific role as a technical assistant within the Ask-It ecosystem.
