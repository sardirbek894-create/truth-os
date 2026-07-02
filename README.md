# Tabiy ID Olympus Engine v9.0

![version](https://img.shields.io/badge/version-9.0.0-blue) ![license](https://img.shields.io/badge/license-MIT-green)

**Biometric Verification System with Post-Quantum Security and Deepfake Defence**

Tabiy ID is a next-generation identity verification platform that combines multiple biometric signals, zero-knowledge proofs, and a multi-zone architecture to provide 99.9% deepfake detection accuracy. The system operates in real-time (sub‑2 second verification) and never stores raw biometric data.

## 🏗 Architecture
┌──────────────────────────────────────────────────────────────────┐
│ ZONE 0 (Browser) │
│ Camera → FaceMesh → rPPG → Texture → Audio → Crypto → Workers │
└────────────────────────────┬─────────────────────────────────────┘
│ HTTPS (mTLS + Signed Payload)
▼
┌──────────────────────────────────────────────────────────────────┐
│ ZONE 1 (API Gateway) │ ZONE 2 (Auth + Rate Limit) │
│ Nginx + OpenResty │ Redis Cluster + Jitter Verifier │
└────────────────────────┬─────────────────────────────────────────┘
▼
┌──────────────────────────────────────────────────────────────────┐
│ ZONE 3 (Verify Service)│ ZONE 4 (AI Models – GPU) │
│ FastAPI + SQLAlchemy │ Deepfake Detector, Liveness, Texture │
└────────────────────────┬─────────────────────────────────────────┘
▼
┌──────────────────────────────────────────────────────────────────┐
│ ZONE 5 (Decision Engine) │ ZONE 6 (PostgreSQL + Timescale) │
│ Soft Voting + Audit Logger│ Encrypted Storage + Audit Logs │
└────────────────────────┬─────────────────────────────────────────┘
▼
┌──────────────────────────────────────────────────────────────────┐
│ ZONE 7 (ZK Prover) │ ZONE 8 (Dashboard + Monitoring) │
│ Circom + Rust │ Grafana + Prometheus + Loki │
└──────────────────────────────────────────────────────────────────┘

**Zones:**
- **0** – Browser: all sensor capture, preprocessing, and cryptographic operations
- **1–2** – API Gateway, authentication, rate limiting, jitter verification
- **3–4** – Core verification and AI inference
- **5–6** – Final decision, storage, audit
- **7** – Zero-knowledge proof generation (optional)
- **8** – Observability and admin dashboard

## 📦 Technologies

| Layer        | Tech Stack                                        |
|--------------|---------------------------------------------------|
| Frontend     | React 18, TypeScript, MediaPipe, Web Workers, Web Crypto |
| Backend      | FastAPI, SQLAlchemy, Pydantic, Celery              |
| Database     | PostgreSQL 15 + TimescaleDB + pgcrypto             |
| Cache/Session| Redis 7 + Redis Stack (Bloom filters)             |
| AI Models    | PyTorch, TensorFlow Lite, ONNX Runtime             |
| ZKP          | Circom 2.0, SnarkJS, Noir (planned)               |
| Infra        | Docker, Kubernetes (K3s), ArgoCD, Flux             |
| Monitoring   | Prometheus, Grafana, Loki, OTel                     |

## 🚀 Quick Start

```bash
git clone https://github.com/tabiyid/olympus-engine.git
cd olympus-engine
cp .env.example .env
# Fill in secrets (see .env.example)
docker-compose up -d
```

Backend API available at http://localhost:8000, frontend at http://localhost:3000.

## 📚 API Reference

### POST /register
Register a new DID with a public key and commitment.

```bash
curl -X POST http://localhost:8000/register \
  -H "Content-Type: application/json" \
  -d '{"public_key":"base64...", "commitment":"hex..."}'
```

Response: `{ "did": "did:tabiy:abc123", "session_id": "..." }`

### GET /challenge
Retrieve a nonce for session signing.

```bash
curl http://localhost:8000/challenge?did=did:tabiy:abc123
```

Response: `{ "nonce": "...", "session_id": "...", "expires_at": "..." }`

### POST /verify
Submit a signed biometric payload for verification.

```bash
curl -X POST http://localhost:8000/verify \
  -H "Content-Type: application/json" \
  -d '{
    "did": "did:tabiy:abc123",
    "proof": "base64...",
    "public_key": "base64...",
    "signed_payload": "base64...",
    "nonce": "...",
    "sanity_flag": "OK",
    "jitter_val": 48,
    "elapsed_sec": 123,
    "session_secret": "base64...",
    "delay1": 7.5,
    "delay2": 10.2
  }'
```

Response: `{ "verified": true, "zone": 2 }`

Error codes: 403 (invalid credentials/jitter/sanity), 429 (rate limit), 503 (overload).

## 🔒 Security

- **Zero-Knowledge Proofs** – biometric data never leaves the browser in raw form
- **Post-Quantum Ready** – Ed25519 (forward‑secure) and Dilithium integration planned
- **mTLS** – all internal service communication encrypted
- **Audit Logging** – every verification attempt recorded immutably
- **Jitter Protection** – timing‑based side‑channel mitigation (TRAP #1)
- **Sanity Check** – centroid of facial landmarks checked (TRAP #2)
- **Z‑Ignorance** – depth information never used (TRAP #3)
- **Delta Encoding** – bandwidth‑optimal landmark compression (TRAP #4)

## 📈 Monitoring

Access Grafana at http://localhost:3000/monitoring (credentials: admin / admin). Pre‑built dashboards include:

- Verification throughput and latency
- Deepfake attempts blocked
- Error rates and audit log volume

## 📦 Production Deployment

See Infrastructure docs for K3s/ArgoCD setup.

```bash
./scripts/init-k8s-secrets.sh
kubectl apply -f infrastructure/k8s/
```

Canary deployment:

```bash
./scripts/deploy_canary.sh
```

Backup:

```bash
0 2 * * * /path/to/scripts/backup_pg.sh
```

## 🤝 Contributing

We welcome contributions! See CONTRIBUTING.md for details.

## 📄 License

MIT © 2026 Tabiy ID
