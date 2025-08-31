import React from 'react';
import { Link } from 'react-router-dom';

const Header: React.FC = () => {
  return (
    <header className="bg-gray-800 text-white shadow-md">
      <div className="container mx-auto px-4 py-3 flex items-center justify-between">
        <div className="flex items-center">
          <h1 className="text-xl font-bold">🛢️ Oil & Gas News Aggregator</h1>
        </div>
        <nav className="flex space-x-6">
          <Link to="/" className="hover:text-blue-300">Dashboard</Link>
          <Link to="/categories" className="hover:text-blue-300">Manage Categories</Link>
          <Link to="/preferences" className="hover:text-blue-300">Category Preferences</Link>
          <Link to="/company-management" className="hover:text-blue-300">Company Management</Link>
          <Link to="/email" className="hover:text-blue-300">Email Settings</Link>
        </nav>
      </div>
    </header>
  );
};

export default Header;
