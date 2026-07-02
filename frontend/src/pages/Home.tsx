import React from 'react';
import { Link } from 'react-router-dom';
import { motion } from 'framer-motion';

export const Home: React.FC = () => {
  return (
    <div className="flex flex-col items-center justify-center min-h-[80vh] text-center">
      <motion.h1
        initial={{ y: -20, opacity: 0 }}
        animate={{ y: 0, opacity: 1 }}
        className="text-5xl font-extrabold mb-6"
      >
        Tabiy ID — Deepfake va Soxta Kontentga Qarshi
      </motion.h1>
      <motion.p
        initial={{ y: 20, opacity: 0 }}
        animate={{ y: 0, opacity: 1 }}
        transition={{ delay: 0.2 }}
        className="text-xl text-gray-600 dark:text-gray-300 max-w-2xl mb-8"
      >
        Biometrik tekshiruv, ZKP (Zero-Knowledge Proof) va 1% aniqlikdagi deepfake himoya tizimi.
      </motion.p>
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-10">
        <FeatureCard title="Privacy First" desc="No raw biometrics stored, only ZK proofs" />
        <FeatureCard title="Deepfake Detection" desc="99.9% accuracy with multimodal AI" />
        <FeatureCard title="Decentralized" desc="Self-sovereign identity (DID)" />
      </div>
      <div className="flex gap-4">
        <Link
          to="/scan"
          className="px-6 py-3 bg-blue-600 text-white rounded-xl text-lg hover:bg-blue-700 transition"
        >
          Start Verification
        </Link>
        <Link
          to="/docs"
          className="px-6 py-3 bg-gray-200 dark:bg-gray-700 rounded-xl text-lg hover:bg-gray-300 dark:hover:bg-gray-600 transition"
        >
          Documentation
        </Link>
      </div>
    </div>
  );
};

const FeatureCard = ({ title, desc }: { title: string; desc: string }) => (
  <motion.div
    initial={{ opacity: 0, scale: 0.9 }}
    animate={{ opacity: 1, scale: 1 }}
    whileHover={{ scale: 1.02 }}
    className="p-6 bg-white dark:bg-gray-800 shadow rounded-xl"
  >
    <h3 className="text-xl font-bold mb-2">{title}</h3>
    <p className="text-gray-600 dark:text-gray-300">{desc}</p>
  </motion.div>
);
