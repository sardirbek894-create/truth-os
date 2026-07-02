# Tabiy ID Olympus Engine – Technical Architecture

## Overview

The Olympus Engine v9.0 is a horizontally scalable, zone‑segmented biometric verification platform. It processes biometric signals entirely in the browser and only transmits irreversibly transformed cryptographic proofs and engineered features to the server.

## Zone Breakdown

| Zone | Name | Description | Key Technologies |
|------|------|-------------|------------------|
| 0 | Browser Client | Full biometric capture, processing, and cryptographic binding. All raw data stays on device. | React, TypeScript, Web Workers, MediaPipe, Web Crypto |
| 1 | API Gateway | TLS termination, rate limiting, JWT validation, routing to internal services. | Nginx, OpenResty, Cloudflare |
| 2 | Auth & Jitter | Nonce management, jitter verification (TRAP #1), sanity flag check. | Redis, custom Python verifiers |
| 3 | Verify Service | Orchestrates the verification workflow, calls model services. | FastAPI, Celery, Pydantic |
| 4 | AI Inference | GPU‑accelerated deepfake detection, liveness, texture, rPPG. | PyTorch, ONNX Runtime, TensorFlow Lite |
| 5 | Decision Engine | Soft‑voting across models, final verdict, audit logging. | Python, custom voting logic |
| 6 | Storage | Encrypted biometric audit logs, DID registry, PostgreSQL. | PostgreSQL + TimescaleDB, pgcrypto |
| 7 | Zero-Knowledge | (Optional) Generates Groth16 proofs of verification. | Circom, Rust, SnarkJS |
| 8 | Observability | Metrics, logs, traces, admin dashboard. | Prometheus, Grafana, Loki, OTel |

## Data Flow

1. User accesses the web app and grants camera permission.
2. Browser‑side workers capture 30 FPS video, extract 16 key landmarks (x,y only – TRAP #3), compute rPPG delays, LBP texture, and Laplacian variance.
3. The DeltaEncoder compresses landmark streams using the 3 rules (TRAP #4).
4. The SanityFlag module checks the centroid of landmarks; if out of bounds, marks SANITY_FAIL (TRAP #1).
5. The Jitter module generates an integer jitter value using SHA‑256 (TRAP #2).
6. The SessionKey module signs the whole payload with Ed25519.
7. The browser sends a /verify request containing the signature, nonce, jitter, rPPG delays, sanity flag, and compressed landmarks.
8. Zone 2 validates the nonce, signature, jitter, and sanity flag. Failures are audit‑logged.
9. Zone 3 forwards the biometric features to Zone 4 models.
10. Zone 4 returns individual model scores (liveness, texture, rPPG, deepfake).
11. Zone 5 applies soft voting, producing VERIFIED, REJECTED, or MANUAL_REVIEW.
12. The verdict and anonymised features are stored in Zone 6 (encrypted at rest).
13. (Optional) Zone 7 generates a zero‑knowledge proof that the verification was performed correctly without revealing the data.

## Critical TRAPs and Their Solutions

| TRAP | Threat | Mitigation |
|------|--------|------------|
| #1 | Sanity flag bypass | All‑client‑side centroid check, server‑side validation, audit logging. |
| #2 | rPPG interpolation underflow | Circular buffer arithmetic: `(peak-1+N)%N`. |
| #3 | 3D spoofing via depth | FaceMesh uses only x,y; server ignores any Z values. |
| #4 | Delta encoding inefficiency | Three rules guarantee ABS when delta is larger or after face drop. |

## Security Model

- **Zero‑trust browser**: All raw signals are processed in isolated Web Workers. No secret keys are available to the main thread.
- **Post‑quantum**: Ed25519 signatures are forward‑secure; we are adding Dilithium support.
- **Internal mTLS**: All Zone 1‑6 communications use mutual TLS with certificate pinning.
- **Audit immutability**: Every verification event is hashed and stored in a tamper‑evident log table.

## Performance

- Browser processing: 30 FPS sustained on modern devices (3‑4 workers)
- End‑to‑end latency: p50 < 800ms, p99 < 1500ms
- Bandwidth per verification: < 20 KB (with delta encoding)
- Scalability: AI inference scaled via GPU node pools; stateless API servers auto‑scale on CPU usage.

## Summary of Parts (v9.0)

| Part | Description | Files |
|------|-------------|-------|
| 1‑4 | Backend services | 25+ |
| 5 | Tests | 8 |
| 6 | Frontend Core | 16 |
| 7 | Frontend UI | 29 |
| 8 | Infrastructure | 12 |
| 9 | Documentation & final fixes | 9 |

**Total files: 99+ across 9 parts.**

---

*Olympus Engine v9.0 – Built for trust, engineered for reality.*
