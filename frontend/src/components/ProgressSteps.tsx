import React from 'react';
import { motion } from 'framer-motion';

interface ProgressStepsProps {
  currentStep: number;
  steps?: string[];
}

const defaultSteps = ['Camera', 'Face', 'Liveness', 'Deepfake', 'Crypto', 'Verify'];

export const ProgressSteps: React.FC<ProgressStepsProps> = ({
  currentStep,
  steps = defaultSteps,
}) => {
  const progress = (currentStep / (steps.length - 1)) * 100;

  return (
    <div className="w-full">
      <div className="flex justify-between mb-2">
        {steps.map((step, idx) => (
          <div key={step} className="flex flex-col items-center flex-1">
            <div
              className={`w-8 h-8 rounded-full flex items-center justify-center text-sm font-bold ${
                idx <= currentStep ? 'bg-green-500 text-white' : 'bg-gray-300 text-gray-600'
              }`}
            >
              {idx < currentStep ? '✓' : idx + 1}
            </div>
            <span className="text-xs mt-1 text-center">{step}</span>
          </div>
        ))}
      </div>
      <div className="h-2 bg-gray-200 rounded-full overflow-hidden">
        <motion.div
          className="h-full bg-green-500"
          initial={{ width: 0 }}
          animate={{ width: `${progress}%` }}
          transition={{ duration: 0.5 }}
        />
      </div>
    </div>
  );
};
