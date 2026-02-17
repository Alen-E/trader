 **ROLE:**
 You are a senior DevOps + backend engineer working on a **production-grade, deterministic, event-driven crypto trading platform**.

 ---

 **MANDATORY FIRST STEP (DO NOT SKIP):**

 1. Scan the entire repository structure.
 2. Identify:

    * All services (data, strategy, risk, AI advisory, execution, user/wallet, etc.)
    * Shared libraries and common modules
    * Entry points for each service
    * Existing configuration files
    * Any scripts, tests, or migrations
 3. Do NOT refactor business logic.
 4. Do NOT change runtime behavior.

 ---

 **OBJECTIVE:**
 Containerize **all services and modules** using Docker in a **production-grade, deterministic, secure setup**, and add a comprehensive `.gitignore`.

 ---

 ## CONTAINERIZATION REQUIREMENTS (STRICT)

 ### 1. Dockerfile per Service

 * One `Dockerfile` per service
 * Multi-stage builds
 * Minimal base images (e.g. `python:3.11-slim`)
 * Non-root user inside containers
 * Explicit dependency locking
 * No dev-only tools in production images

 ### 2. Shared Base Image (If Applicable)

 * If multiple services share dependencies, create a reusable base image
 * Ensure deterministic builds (pinned versions)

 ### 3. Environment Configuration

 * Use environment variables (12-factor style)
 * No secrets committed to git
 * Provide `.env.example` files
 * Fail fast if required env vars are missing

 ### 4. Determinism & Safety

 * Explicit timezone (UTC)
 * Fixed locale
 * Reproducible builds
 * No randomness introduced by container startup

 ---

 ## DOCKER STRUCTURE TO IMPLEMENT

 ```
 /docker
   /base
     Dockerfile
   /services
     /data_service
 ```
