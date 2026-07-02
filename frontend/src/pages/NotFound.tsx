import React from 'react';
import { Link } from 'react-router-dom';

export const NotFound: React.FC = () => {
  return (
    <div className="flex flex-col items-center justify-center min-h-[60vh] text-center">
      <h1 className="text-9xl font-extrabold text-gray-300 dark:text-gray-600">404</h1>
      <p className="text-2xl mt-4 mb-6">Page not found</p>
      <Link to="/" className="px-6 py-3 bg-blue-600 text-white rounded-xl text-lg hover:bg-blue-700">
        Go Home
      </Link>
    </div>
  );
};
