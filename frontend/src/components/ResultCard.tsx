import React, { useState } from 'react';
import { motion } from 'framer-motion';

interface ResultCardProps {
  verdict: 'VERIFIED' | 'REJECTED' | 'MANUAL_REVIEW' | null;
  confidence?: number;
  did?: string;
  reason?: string;
  onRetry?: () => void;
}

export const ResultCard: React.FC<ResultCardProps> = ({
  verdict,
  confidence = 0,
  did,
  reason,
  onRetry,
}) => {
  const [copied, setCopied] = useState(false);

  const copyDid = () => {
    if (did) {
      navigator.clipboard.writeText(did);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    }
  };

  if (!verdict) return null;

  const config = {
    VERIFIED: { emoji: '✅', color: 'bg-green-100 border-green-500 text-green-800' },
    REJECTED: { emoji: '❌', color: 'bg-red-100 border-red-500 text-red-800' },
    MANUAL_REVIEW: { emoji: '⚠️', color: 'bg-yellow-100 border-yellow-500 text-yellow-800' },
  }[verdict];

  return (
    <motion.div
      initial={{ scale: 0.8, opacity: 0 }}
      animate={{ scale: 1, opacity: 1 }}
      className={`p-6 rounded-xl border-2 ${config.color} max-w-sm mx-auto`}
    >
      <div className="text-4xl text-center mb-4">{config.emoji}</div>
      <h2 className="text-2xl font-bold text-center mb-2">{verdict.replace('_', ' ')}</h2>
      {reason && <p className="text-sm text-center mb-2">{reason}</p>}
      <div className="relative w-24 h-24 mx-auto mb-4">
        <svg className="w-full h-full" viewBox="0 0 36 36">
          <path
            d="M18 2.0845 a 15.9155 15.9155 0 0 1 0 31.831 a 15.9155 15.9155 0 0 1 0 -31.831"
            fill="none"
            stroke="#e5e7eb"
            strokeWidth="3"
          />
          <motion.path
            d="M18 2.0845 a 15.9155 15.9155 0 0 1 0 31.831 a 15.9155 15.9155 0 0 1 0 -31.831"
            fill="none"
            stroke={verdict === 'VERIFIED' ? '#10b981' : verdict === 'REJECTED' ? '#ef4444' : '#f59e0b'}
            strokeWidth="3"
            strokeDasharray={`${confidence}, 100`}
            initial={{ strokeDasharray: '0, 100' }}
            animate={{ strokeDasharray: `${confidence}, 100` }}
            transition={{ duration: 1 }}
          />
          <text x="18" y="20.35" className="text-xs" textAnchor="middle" fill="currentColor">
            {confidence}%
          </text>
        </svg>
      </div>
      {did && (
        <div className="flex items-center gap-2 mb-4">
          <span className="text-sm break-all">DID: {did}</span>
          <button
            onClick={copyDid}
            className="px-2 py-1 bg-gray-200 rounded hover:bg-gray-300 text-sm"
          >
            {copied ? 'Copied!' : 'Copy'}
          </button>
        </div>
      )}
      <button
        onClick={onRetry}
        className="w-full py-2 bg-blue-600 text-white rounded hover:bg-blue-700 transition"
      >
        Try Again
      </button>
    </motion.div>
  );
};
