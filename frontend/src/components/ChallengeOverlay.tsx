import React, { useEffect, useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';

interface ChallengeOverlayProps {
  challenge: string | null;
  progress: number;
  onComplete?: () => void;
  onTimeout?: () => void;
}

export const ChallengeOverlay: React.FC<ChallengeOverlayProps> = ({
  challenge,
  progress,
  onComplete,
  onTimeout,
}) => {
  const [timer, setTimer] = useState(10);
  const [hasTimedOut, setHasTimedOut] = useState(false);

  useEffect(() => {
    if (!challenge) {
      setTimer(10);
      setHasTimedOut(false);
      return;
    }
    if (progress === 3) {
      onComplete?.();
      return;
    }
    const interval = setInterval(() => {
      setTimer(prev => {
        if (prev <= 1) {
          clearInterval(interval);
          if (!hasTimedOut) {
            setHasTimedOut(true);
            onTimeout?.();
          }
          return 0;
        }
        return prev - 1;
      });
    }, 1000);
    return () => clearInterval(interval);
  }, [challenge, progress, onComplete, onTimeout, hasTimedOut]);

  if (!challenge) return null;

  return (
    <AnimatePresence>
      <motion.div
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        exit={{ opacity: 0 }}
        className="absolute inset-0 z-20 flex flex-col items-center justify-center bg-black/40 text-white text-center p-6"
      >
        <p className="text-2xl font-bold mb-4">{challenge}</p>
        <div className="flex gap-4 mb-4">
          {Array.from({ length: 3 }).map((_, i) => (
            <motion.div
              key={i}
              className={`w-8 h-8 rounded-full border-2 flex items-center justify-center text-xl ${
                i < progress ? 'bg-green-500 border-green-500' : 'border-white'
              }`}
              animate={i < progress ? { scale: [1, 1.2, 1] } : {}}
            >
              {i < progress ? '✅' : '○'}
            </motion.div>
          ))}
        </div>
        <div className="w-64 bg-gray-700 h-4 rounded-full overflow-hidden">
          <motion.div
            className="h-full bg-blue-500"
            initial={{ width: '100%' }}
            animate={{ width: `${(timer / 10) * 100}%` }}
            transition={{ duration: 1 }}
          />
        </div>
        <p className="mt-2 text-sm">{timer}s remaining</p>
      </motion.div>
    </AnimatePresence>
  );
};
