import React, { useState, useEffect } from 'react';
import Layout from '../components/layout/Layout';
import LoginForm from '../components/LoginForm';

interface Config {
  companies: string[];
  category_keywords: { [key: string]: string[] };
  subcategories?: { [key: string]: { [subcategory: string]: string[] } };
  category_order?: string[];
}

interface User {
  email: string;
  isAdmin: boolean;
  is_admin?: boolean;
}

interface ApiResponse {
  success: boolean;
  message?: string;
  data?: any;
  selected_categories?: string[];
}

const CategoryPreferences: React.FC = () => {
  const [user, setUser] = useState<User | null>(null);
  const [configData, setConfigData] = useState<Config | null>(null);
  const [selectedCategories, setSelectedCategories] = useState<string[]>([]);
  const [isAuthenticated, setIsAuthenticated] = useState<boolean>(false);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string>('');
  const [successMessage, setSuccessMessage] = useState<string>('');
  const [isSaving, setIsSaving] = useState<boolean>(false);
  const [categories, setCategories] = useState<string[]>([]);

  useEffect(() => {
    loadConfig();
    loadUserPreferences();
  }, []);

  useEffect(() => {
    const savedUser = localStorage.getItem('user');
    if (savedUser) {
      try {
        const parsedUser = JSON.parse(savedUser);
        const normalizedUser = {
          ...parsedUser,
          isAdmin: parsedUser.isAdmin || parsedUser.is_admin || false
        };
        setUser(normalizedUser);
        setIsAuthenticated(true);
      } catch (err) {
        console.error('Error parsing user from localStorage:', err);
      }
    }
  }, []);

  // Extract and sort categories when config data changes
  useEffect(() => {
    if (configData) {
      // Use category_order if available, otherwise sort alphabetically
      let sortedCategories: string[] = [];
      
      if (configData.subcategories) {
        if (configData.category_order && Array.isArray(configData.category_order)) {
          // Filter category_order to only include categories that exist in subcategories
          sortedCategories = configData.category_order.filter(
            category => configData.subcategories && category in configData.subcategories
          );
          
          // Add any categories from subcategories that aren't in category_order
          const remainingCategories = Object.keys(configData.subcategories).filter(
            category => !sortedCategories.includes(category)
          ).sort();
          
          sortedCategories = [...sortedCategories, ...remainingCategories];
        } else {
          // If no category_order, just use sorted subcategory keys
          sortedCategories = Object.keys(configData.subcategories).sort();
        }
      }
      
      setCategories(sortedCategories);
    }
  }, [configData]);

  const loadConfig = async () => {
    try {
      setLoading(true);
      const response = await fetch('/api/config');
      if (!response.ok) throw new Error(`Failed to load config (${response.status})`);
      const data = await response.json();
      setConfigData(data);
      console.log('Config loaded successfully');
    } catch (err: any) {
      console.error('Failed to load configuration:', err);
      setError(`Failed to load configuration: ${err.message || 'Unknown error'}`);
    } finally {
      setLoading(false);
    }
  };

  const loadUserPreferences = async () => {
    try {
      const response = await fetch('/api/config');
      if (response.ok) {
        const data = await response.json();
        if (data.user && data.user.category_preferences && Array.isArray(data.user.category_preferences)) {
          setSelectedCategories(data.user.category_preferences);
          console.log('User preferences loaded:', data.user.category_preferences);
        }
      } else {
        console.warn('Failed to load user preferences, status:', response.status);
      }
    } catch (err: any) {
      console.error('Failed to load user preferences:', err.message || err);
    }
  };

  const handleLoginSuccess = (userData: any) => {
    const normalizedUser = {
      ...userData,
      isAdmin: userData.isAdmin || userData.is_admin || false
    };
    setUser(normalizedUser);
    setIsAuthenticated(true);
    localStorage.setItem('user', JSON.stringify(normalizedUser));
    
    // Reload config and preferences after successful login
    loadConfig();
    loadUserPreferences();
  };

  const toggleCategory = (category: string) => {
    setSelectedCategories(prev => {
      if (prev.includes(category)) {
        return prev.filter(cat => cat !== category);
      } else {
        return [...prev, category];
      }
    });
  };

  const savePreferences = async () => {
    try {
      setIsSaving(true);
      setError('');
      setSuccessMessage('');

      console.log('Saving categories:', selectedCategories);
      
      const preferences = {
        category_preferences: selectedCategories,
        timestamp: new Date().toISOString()
      };

      const response = await fetch('/api/user/preferences', {
        method: 'PUT',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(preferences),
        credentials: 'include' // Include cookies for authentication
      });

      console.log('Save response status:', response.status);
      
      if (!response.ok) {
        const errorText = await response.text();
        console.error('Error response:', errorText);
        throw new Error(`Failed to save preferences (${response.status}): ${errorText || 'No error details'}`);
      }

      const result = await response.json();
      console.log('Save result:', result);
      
      setSuccessMessage('Preferences saved successfully!');
      setTimeout(() => setSuccessMessage(''), 3000);
      
    } catch (err: any) {
      const errorMessage = err.message || 'Unknown error occurred';
      setError(`Failed to save preferences. ${errorMessage}`);
      console.error('Error saving preferences:', err);
    } finally {
      setIsSaving(false);
    }
  };

  // Function to chunk the categories into groups for column layout
  const chunkCategories = (categories: string[], chunkSize: number = 3): string[][] => {
    const chunks: string[][] = [];
    const totalCategories = categories.length;
    const itemsPerChunk = Math.ceil(totalCategories / chunkSize);
    
    for (let i = 0; i < chunkSize; i++) {
      chunks.push(categories.slice(i * itemsPerChunk, (i + 1) * itemsPerChunk));
    }
    
    return chunks;
  };

  if (loading) {
    return (
      <Layout>
        <div className="max-w-5xl mx-auto p-4 md:p-6 lg:p-8">
          <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-8">
            <div className="flex items-center justify-center">
              <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600"></div>
              <span className="ml-3 text-gray-600">Loading preferences...</span>
            </div>
          </div>
        </div>
      </Layout>
    );
  }

  if (!isAuthenticated) {
    return <LoginForm onLoginSuccess={handleLoginSuccess} />;
  }

  // Divide categories into 3 columns
  const categoryColumns = chunkCategories(categories, 3);

  return (
    <Layout>
      <div className="max-w-5xl mx-auto p-4 md:p-6 lg:p-8">
        <h1 className="text-3xl font-bold text-gray-900 mb-4">Category Preferences</h1>
        
        {error && (
          <div className="mb-4 p-4 bg-red-50 border border-red-200 text-red-700 rounded">
            {error}
          </div>
        )}

        {successMessage && (
          <div className="mb-4 p-4 bg-green-50 border border-green-200 text-green-700 rounded">
            {successMessage}
          </div>
        )}

        <div className="mb-6 bg-white rounded-lg shadow-sm border border-gray-200 p-6">
          <p className="mb-4 text-gray-700">Select the categories you're interested in:</p>
          
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            {categoryColumns.map((columnCategories, colIndex) => (
              <div key={colIndex} className="space-y-3">
                {columnCategories.map((category) => (
                  <div key={category} className="border border-gray-200 rounded-lg p-3 bg-white hover:shadow-sm transition-shadow">
                    <label className="flex items-center space-x-3 cursor-pointer w-full">
                      <input
                        type="checkbox"
                        checked={selectedCategories.includes(category)}
                        onChange={() => toggleCategory(category)}
                        className="w-5 h-5 text-blue-600 rounded focus:ring-2 focus:ring-blue-500"
                      />
                      <span className="text-base font-medium text-gray-900">{category}</span>
                    </label>
                  </div>
                ))}
              </div>
            ))}
          </div>
        </div>
        
        <div className="mt-6">
          <button
            onClick={savePreferences}
            disabled={isSaving}
            className="w-full px-4 py-2 bg-blue-600 text-white font-medium rounded-md hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
          >
            {isSaving ? 'Saving...' : 'Save Preferences'}
          </button>
        </div>
      </div>
    </Layout>
  );
};

export default CategoryPreferences;
