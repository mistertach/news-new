import React, { useState, useEffect } from 'react';
import Layout from '../components/layout/Layout';
import NewsCategory from '../components/news/NewsCategory';
import api from '../services/api';
import { CategorizedNews, FilterParams, Config } from '../types';
import { useAuth } from '../contexts/AuthContext';

const Dashboard: React.FC = () => {
  const { user, logout } = useAuth();
  const [news, setNews] = useState<CategorizedNews>({});
  const [loading, setLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  const [filters, setFilters] = useState<FilterParams>({
    days: 2,
    timezone: Intl.DateTimeFormat().resolvedOptions().timeZone,
    companies: ''
  });
  const [availableCompanies, setAvailableCompanies] = useState<string[]>([]);
  const [categoryOrder, setCategoryOrder] = useState<string[]>([]);
  const [userPreferredCategories, setUserPreferredCategories] = useState<string[]>([]);
  const [searchInitiated, setSearchInitiated] = useState<boolean>(false);
  const [searchStatus, setSearchStatus] = useState<string>('');
  const [searchProgress, setSearchProgress] = useState<string>('');

  // Fetch available companies, category order, and user preferences
  useEffect(() => {
    const fetchConfig = async () => {
      try {
        const config: Config = await api.getConfig();
        setAvailableCompanies(config.companies);
        
        // Set category order from config (prefer explicit order if present)
        const order = config.category_order;
        setCategoryOrder(order && order.length > 0 ? order : Object.keys(config.subcategories));
        
        // Get user preferences if authenticated
        if (user?.email) {
          try {
            const userResponse = await api.getUserPreferences();
            
            // Check for user's preferred categories
            if (userResponse && userResponse.user) {
              // Use the category_preferences from the simplified user structure
              if (Array.isArray(userResponse.user.category_preferences) && userResponse.user.category_preferences.length > 0) {
                setUserPreferredCategories(userResponse.user.category_preferences);
                console.log('Using user category_preferences:', userResponse.user.category_preferences);
              }
            }
          } catch (userErr) {
            console.error('Failed to load user preferences:', userErr);
          }
        }
      } catch (err) {
        console.error('Failed to load config:', err);
      }
    };
    fetchConfig();
  }, [user?.email]);

  // Fetch news only when search is initiated
  useEffect(() => {
    const fetchNews = async () => {
      if (!searchInitiated) return;
      
      setLoading(true);
      setSearchStatus('Searching for news...');
      setError(null);
      
      try {
        // Show a message about which companies are being searched
        const companyList = filters.companies ? 
          filters.companies.split(',').filter(c => c.trim()).join(', ') : 
          'all companies';
        setSearchStatus(`Searching for news from ${companyList}...`);
        setSearchProgress('Initializing search...');
        
        setSearchProgress('Fetching news articles...');
        const data = await api.getNews(filters);
        setSearchProgress('Processing and categorizing articles...');
        
        // Sort articles in each category by most recent first
        const sortedData: CategorizedNews = {};
        Object.entries(data).forEach(([category, articles]) => {
          sortedData[category] = [...articles].sort((a, b) => {
            return new Date(b.published).getTime() - new Date(a.published).getTime();
          });
        });
        
        setNews(sortedData);
        setSearchStatus('Search completed successfully!');
        setSearchProgress('');
        
        // Clear status message after 3 seconds
        setTimeout(() => {
          setSearchStatus('');
        }, 3000);
      } catch (err) {
        console.error('Failed to fetch news:', err);
        setError('Failed to load news. Please try again later.');
        setSearchStatus('Search failed. Please try again.');
        setSearchProgress('');
      } finally {
        setLoading(false);
        setSearchInitiated(false);
      }
    };
    
    fetchNews();
  }, [searchInitiated, filters]);

  const handleFilterChange = (e: React.ChangeEvent<HTMLSelectElement | HTMLInputElement>) => {
    const { name, value } = e.target;
    setFilters(prev => ({
      ...prev,
      [name]: name === 'days' ? parseInt(value) : value
    }));
  };

  const handleCompanySelection = (company: string) => {
    const currentCompanies = filters.companies?.split(',').filter(c => c) || [];
    
    if (currentCompanies.includes(company)) {
      // Remove company if already selected
      const newCompanies = currentCompanies.filter(c => c !== company);
      setFilters(prev => ({
        ...prev,
        companies: newCompanies.join(',')
      }));
    } else {
      // Add company if not selected
      const newCompanies = [...currentCompanies, company];
      setFilters(prev => ({
        ...prev,
        companies: newCompanies.join(',')
      }));
    }
  };
  
  const handleSearch = () => {
    setSearchInitiated(true);
  };
  
  const handleSearchAll = () => {
    setFilters(prev => ({
      ...prev,
      companies: ''
    }));
    setSearchInitiated(true);
  };

  const handleLogout = async () => {
    try {
      await logout();
    } catch (error) {
      console.error('Logout failed:', error);
    }
  };

  // Count total articles
  const totalArticles = Object.values(news).reduce(
    (sum, articles) => sum + articles.length, 
    0
  );

  return (
    <Layout>
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="mb-8">
          <div className="flex justify-between items-start">
            <div>
              <h1 className="text-3xl font-bold text-gray-900 mb-2">
                Oil & Gas News Dashboard
              </h1>
              <p className="text-gray-600">
                Stay updated with the latest news from major oil and gas companies
              </p>
            </div>
            <div className="text-right">
              <p className="text-sm text-gray-600">Welcome, {user?.name}</p>
              <p className="text-xs text-gray-500">{user?.email}</p>
              <button
                onClick={handleLogout}
                className="mt-2 text-sm text-indigo-600 hover:text-indigo-900"
              >
                Logout
              </button>
              {user?.isAdmin && (
                <a 
                  href="/admin" 
                  className="ml-4 text-sm text-purple-600 hover:text-purple-900"
                >
                  Admin
                </a>
              )}
            </div>
          </div>
        </div>

        {searchStatus && (
          <div className="mb-4">
            <div className="flex items-center justify-between mb-1">
              <span className="text-sm text-gray-600">{searchStatus}</span>
            </div>
            {searchProgress && (
              <div className="w-full bg-gray-200 rounded-full h-2.5">
                <div className="bg-blue-600 h-2.5 rounded-full animate-pulse" style={{ width: '75%' }}></div>
              </div>
            )}
          </div>
        )}

      {/* Filters */}
      <div className="mb-8 p-4 bg-gray-50 border rounded-lg">
        <h2 className="text-xl font-semibold mb-4">Filters</h2>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div>
            <label htmlFor="days" className="block text-sm font-medium text-gray-700 mb-1">
              Time Range
            </label>
            <select
              id="days"
              name="days"
              className="block w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-blue-500 focus:border-blue-500"
              value={filters.days}
              onChange={handleFilterChange}
            >
              <option value="1">Last 24 hours</option>
              <option value="2">Last 2 days</option>
              <option value="7">Last week</option>
              <option value="30">Last month</option>
            </select>
          </div>
          
          <div>
            <label htmlFor="timezone" className="block text-sm font-medium text-gray-700 mb-1">
              Timezone
            </label>
            <input
              type="text"
              id="timezone"
              name="timezone"
              className="block w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-blue-500 focus:border-blue-500"
              value={filters.timezone}
              onChange={handleFilterChange}
            />
          </div>

          <div className="md:col-span-3">
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Companies
            </label>
            <div className="flex flex-wrap gap-2 mb-4">
              {availableCompanies.map(company => (
                <button
                  key={company}
                  onClick={() => handleCompanySelection(company)}
                  className={`px-3 py-1 rounded-full text-sm ${
                    filters.companies?.includes(company)
                      ? 'bg-blue-500 text-white'
                      : 'bg-gray-200 text-gray-700 hover:bg-gray-300'
                  }`}
                >
                  {company}
                </button>
              ))}
            </div>
            <div className="flex gap-2 mt-4">
              {filters.companies && (
                <button
                  onClick={handleSearch}
                  className="px-4 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700 disabled:bg-blue-300"
                  disabled={loading}
                >
                  Search Selected Companies
                </button>
              )}
              {!filters.companies && (
                <button
                  onClick={handleSearchAll}
                  className="px-4 py-2 bg-green-600 text-white rounded-md hover:bg-green-700 disabled:bg-green-300"
                  disabled={loading}
                >
                  Search All Companies
                </button>
              )}
            </div>
          </div>
        </div>
      </div>

      {/* News Content */}
      {error ? (
        <div className="bg-red-100 border border-red-400 text-red-700 px-4 py-3 rounded">
          {error}
        </div>
      ) : loading ? (
        <div className="flex justify-center items-center h-64">
          <div className="animate-spin rounded-full h-12 w-12 border-t-2 border-b-2 border-blue-500"></div>
        </div>
      ) : (
        <>
          {/* Summary */}
          <div className="mb-6 bg-white border rounded-lg p-4 shadow-sm">
            <h2 className="text-xl font-semibold mb-2">Summary</h2>
            <ul>
              <li className="mb-1">Total articles: <strong>{totalArticles}</strong></li>
              {Object.entries(news).map(([category, articles]) => (
                articles.length > 0 && (
                  <li key={category} className="mb-1">
                    {category}: <strong>{articles.length}</strong>
                  </li>
                )
              ))}
            </ul>
          </div>
          
          {/* Categories */}
          {/* Only show categories that are in user preferences (if available) or default category order */}
          {(userPreferredCategories.length > 0 ? userPreferredCategories : categoryOrder)
            .filter(category => news[category] && news[category].length > 0)
            .map(category => (
              <NewsCategory 
                key={category}
                category={category}
                articles={news[category]}
              />
            ))
          }
          {/* Removed additional categories section to strictly show only preferred categories */}
        </>
      )}
      </div>
    </Layout>
  );
};

export default Dashboard;
