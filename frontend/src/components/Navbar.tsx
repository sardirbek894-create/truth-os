import React from 'react';
import { Link, useLocation } from 'react-router-dom';
import { useAppStore } from '../store/useAppStore';
import { useTheme } from '../hooks/useTheme';

export const Navbar: React.FC = () => {
  const { theme, toggleTheme } = useTheme();
  const did = useAppStore(state => state.did);
  const location = useLocation();

  const linkClass = (path: string) =>
    `px-3 py-2 rounded-md text-sm font-medium ${
      location.pathname === path
        ? 'bg-blue-100 text-blue-700 dark:bg-blue-900 dark:text-blue-200'
        : 'text-gray-700 hover:bg-gray-100 dark:text-gray-300 dark:hover:bg-gray-700'
    }`;

  return (
    <nav className="bg-white dark:bg-gray-800 shadow">
      <div className="container mx-auto px-4 py-3 flex items-center justify-between">
        <Link to="/" className="text-xl font-bold text-blue-600">
          Tabiy ID
        </Link>
        <div className="flex items-center gap-4">
          <Link to="/" className={linkClass('/')}>Home</Link>
          <Link to="/scan" className={linkClass('/scan')}>Scan</Link>
          <Link to="/dashboard" className={linkClass('/dashboard')}>Dashboard</Link>
          <Link to="/docs" className={linkClass('/docs')}>Docs</Link>
          <button
            onClick={toggleTheme}
            className="p-2 rounded-md hover:bg-gray-200 dark:hover:bg-gray-600"
          >
            {theme === 'dark' ? '☀️' : '🌙'}
          </button>
          {did && (
            <span className="text-xs bg-gray-200 dark:bg-gray-700 px-2 py-1 rounded">
              {did.slice(0, 10)}...
            </span>
          )}
        </div>
      </div>
    </nav>
  );
};
