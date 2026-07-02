import React from 'react';

export const Footer: React.FC = () => {
  return (
    <footer className="bg-white dark:bg-gray-800 border-t dark:border-gray-700 py-4">
      <div className="container mx-auto px-4 flex flex-col md:flex-row justify-between text-sm text-gray-500">
        <span>© 2026 Tabiy ID. All rights reserved.</span>
        <div className="flex gap-4">
          <a href="/privacy" className="hover:text-gray-700">Privacy</a>
          <a href="/terms" className="hover:text-gray-700">Terms</a>
          <a href="https://github.com/tabiyid" className="hover:text-gray-700">GitHub</a>
        </div>
      </div>
    </footer>
  );
};
