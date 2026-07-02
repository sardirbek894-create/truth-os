import React from 'react';

export const Docs: React.FC = () => {
  return (
    <div className="prose dark:prose-invert max-w-3xl mx-auto py-10">
      <h1>Tabiy ID API Documentation</h1>
      <h2>POST /register</h2>
      <pre className="bg-gray-100 dark:bg-gray-800 p-4 rounded">
        {`curl -X POST http://localhost:8000/register \\
  -H "Content-Type: application/json" \\
  -d '{"public_key":"...", "commitment":"..."}'`}
      </pre>
      <h2>GET /challenge</h2>
      <pre className="bg-gray-100 dark:bg-gray-800 p-4 rounded">
        {`curl http://localhost:8000/challenge?did=did:tabiy:abc123`}
      </pre>
      <h2>POST /verify</h2>
      <pre className="bg-gray-100 dark:bg-gray-800 p-4 rounded">
        {`curl -X POST http://localhost:8000/verify \\
  -H "Content-Type: application/json" \\
  -d '{
    "did": "did:tabiy:abc123",
    "proof": "...",
    "public_key": "...",
    "signed_payload": "...",
    "nonce": "...",
    "sanity_flag": "OK",
    "jitter_val": 48,
    "elapsed_sec": 123,
    "session_secret": "...",
    "delay1": 7.5,
    "delay2": 10.2
  }'`}
      </pre>
      <h2>Error Codes</h2>
      <ul>
        <li><code>403</code> - Invalid signature / nonce / jitter / sanity / rppg</li>
        <li><code>429</code> - Rate limit exceeded</li>
        <li><code>503</code> - Service temporarily unavailable (retry with backoff)</li>
      </ul>
    </div>
  );
};
