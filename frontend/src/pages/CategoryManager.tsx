import React, { useState, useEffect } from 'react';
import Layout from '../components/layout/Layout';
import LoginForm from '../components/LoginForm';
import api from '../services/api';

interface Config {
  companies: string[];
  category_keywords: { [key: string]: string[] };
  subcategories?: { [key: string]: { [subcategory: string]: string[] } };
  category_order?: string[];
}

const CategoryManager: React.FC = () => {
  const [config, setConfig] = useState<Config>({ companies: [], category_keywords: {}, subcategories: {} });
  const [selectedCategory, setSelectedCategory] = useState<string | null>(null);
  const [selectedSubcategory, setSelectedSubcategory] = useState<string | null>(null);
  const [newCategory, setNewCategory] = useState<string>('');
  const [newSubcategory, setNewSubcategory] = useState<string>('');
  const [newKeyword, setNewKeyword] = useState<string>('');
  const [testText, setTestText] = useState<string>('');
  const [testResults, setTestResults] = useState<{ [category: string]: number }>({});
  const [error, setError] = useState<string>('');
  const [success, setSuccess] = useState<string>('');
  const [loading, setLoading] = useState<boolean>(false);
  const [activeTab, setActiveTab] = useState<string>('unified');
  const [draggedCategory, setDraggedCategory] = useState<string | null>(null);
  const [hasUnsavedChanges, setHasUnsavedChanges] = useState<boolean>(false);
  const [user, setUser] = useState<any>(null);
  const [isAuthenticated, setIsAuthenticated] = useState<boolean>(false);

  useEffect(() => {
    // Load user from localStorage on component mount
    const savedUser = localStorage.getItem('user');
    if (savedUser) {
      try {
        const parsedUser = JSON.parse(savedUser);
        // Normalize user object to ensure consistent admin property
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
    loadConfig();
  }, []);

  const handleLoginSuccess = (userData: any) => {
    // Normalize user object to ensure consistent admin property
    const normalizedUser = {
      ...userData,
      isAdmin: userData.isAdmin || userData.is_admin || false
    };
    setUser(normalizedUser);
    setIsAuthenticated(true);
    localStorage.setItem('user', JSON.stringify(normalizedUser));
    loadConfig();
  };

  const loadConfig = async () => {
    try {
      setLoading(true);
      const response = await api.getConfig();
      console.log('Loaded config:', JSON.stringify(response, null, 2));
      // Make sure the subcategories structure is preserved
      if (!response.subcategories) {
        response.subcategories = {};
      }
      setConfig(response);
      setIsAuthenticated(true);
    } catch (error: any) {
      console.error('Error loading config:', error);
      if (error.response?.status === 401) {
        setIsAuthenticated(false);
        setError('Please log in to access the configuration');
      } else {
        setError('Failed to load configuration');
      }
    } finally {
      setLoading(false);
    }
  };

  const saveConfig = async () => {
    try {
      setLoading(true);
      
      // Check if user is admin
      if (!user?.isAdmin) {
        setError('Only administrators can modify global configuration');
        return;
      }
      
      // Create the exact structure we want to save
      const configToSave = {
        companies: config.companies || [],
        category_keywords: config.category_keywords || {},
        subcategories: config.subcategories || {},
        category_order: config.category_order || Object.keys(config.subcategories || {})
      };
      
      console.log('=== SAVE GLOBAL CONFIG DEBUG ===');
      console.log('Sending to /api/admin/config PUT:');
      console.log(JSON.stringify(configToSave, null, 2));
      console.log('================================');
      
      const result = await api.updateGlobalConfig(configToSave);
      
      console.log('=== SAVE RESPONSE ===');
      console.log('Server response:', JSON.stringify(result, null, 2));
      console.log('=====================');
      
      setSuccess('Global configuration saved successfully');
      setHasUnsavedChanges(false);
      
    } catch (error) {
      console.error('=== SAVE ERROR ===');
      console.error('Error details:', error);
      console.error('==================');
      setError(`Failed to save configuration: ${error instanceof Error ? error.message : String(error)}`);
    } finally {
      setLoading(false);
    }
  };

  const handleAddCategory = () => {
    if (!newCategory.trim()) {
      setError('Category name cannot be empty');
      return;
    }
    if (config.category_keywords[newCategory]) {
      setError('Category already exists');
      return;
    }

    setConfig(prev => ({
      ...prev,
      category_keywords: { ...prev.category_keywords, [newCategory]: [] },
      subcategories: { ...prev.subcategories, [newCategory]: {} },
      category_order: [...(prev.category_order || []), newCategory]
    }));
    setNewCategory('');
    setHasUnsavedChanges(true);
  };

  const handleDeleteCategory = (category: string) => {
    if (!confirm(`Are you sure you want to delete category "${category}"?`)) return;

    const newConfig = { ...config };
    delete newConfig.category_keywords[category];
    if (newConfig.subcategories) {
      delete newConfig.subcategories[category];
    }
    newConfig.category_order = newConfig.category_order?.filter(c => c !== category) || [];
    
    setConfig(newConfig);
    setSelectedCategory(null);
    setHasUnsavedChanges(true);
  };

  const handleRenameCategory = (oldName: string, newName: string) => {
    if (!newName.trim()) {
      setError('Category name cannot be empty');
      return;
    }
    if (config.category_keywords[newName]) {
      setError('Category name already exists');
      return;
    }

    const newConfig = { ...config };
    newConfig.category_keywords[newName] = newConfig.category_keywords[oldName];
    delete newConfig.category_keywords[oldName];
    
    if (newConfig.subcategories) {
      newConfig.subcategories[newName] = newConfig.subcategories[oldName];
      delete newConfig.subcategories[oldName];
    }
    
    newConfig.category_order = newConfig.category_order?.map(c => c === oldName ? newName : c) || [];
    
    setConfig(newConfig);
    setSelectedCategory(newName);
    setHasUnsavedChanges(true);
  };

  const handleAddKeyword = (category: string, keyword: string, subcategory: string) => {
    if (!keyword.trim()) return;

    setConfig(prev => {
      const newConfig = { ...prev };
      // Only add keywords to subcategories
      newConfig.subcategories = {
        ...newConfig.subcategories,
        [category]: {
          ...newConfig.subcategories?.[category],
          [subcategory]: [...(newConfig.subcategories?.[category]?.[subcategory] || []), keyword]
        }
      };
      return newConfig;
    });
    setNewKeyword('');
    setHasUnsavedChanges(true);
  };

  const handleRemoveKeyword = (category: string, keyword: string, subcategory: string) => {
    setConfig(prev => {
      const newConfig = { ...prev };
      // Only remove keywords from subcategories
      newConfig.subcategories = {
        ...newConfig.subcategories,
        [category]: {
          ...newConfig.subcategories?.[category],
          [subcategory]: newConfig.subcategories?.[category]?.[subcategory]?.filter(k => k !== keyword) || []
        }
      };
      return newConfig;
    });
    setHasUnsavedChanges(true);
  };

  const handleAddSubcategory = () => {
    if (!selectedCategory) {
      setError('Please select a category first');
      return;
    }
    if (!newSubcategory.trim()) {
      setError('Subcategory name cannot be empty');
      return;
    }
    if (config.subcategories?.[selectedCategory]?.[newSubcategory]) {
      setError('Subcategory already exists');
      return;
    }

    setConfig(prev => ({
      ...prev,
      subcategories: {
        ...prev.subcategories,
        [selectedCategory]: {
          ...prev.subcategories?.[selectedCategory],
          [newSubcategory]: []
        }
      }
    }));
    setNewSubcategory('');
    setHasUnsavedChanges(true);
  };

  const handleDeleteSubcategory = (category: string, subcategory: string) => {
    if (!confirm(`Are you sure you want to delete subcategory "${subcategory}"?`)) return;

    setConfig(prev => {
      const newConfig = { ...prev };
      if (newConfig.subcategories && newConfig.subcategories[category]) {
        delete newConfig.subcategories[category][subcategory];
      }
      return newConfig;
    });
    setSelectedSubcategory(null);
    setHasUnsavedChanges(true);
  };

  const handleRenameSubcategory = (category: string, oldName: string, newName: string) => {
    if (!newName.trim()) {
      setError('Subcategory name cannot be empty');
      return;
    }
    if (config.subcategories?.[category]?.[newName]) {
      setError('Subcategory name already exists');
      return;
    }

    setConfig(prev => {
      const newConfig = { ...prev };
      const keywords = newConfig.subcategories?.[category]?.[oldName] || [];
      if (newConfig.subcategories && newConfig.subcategories[category]) {
        delete newConfig.subcategories[category][oldName];
      }
      newConfig.subcategories = {
        ...newConfig.subcategories,
        [category]: {
          ...newConfig.subcategories?.[category],
          [newName]: keywords
        }
      };
      return newConfig;
    });
    setSelectedSubcategory(newName);
    setHasUnsavedChanges(true);
  };

  const handleTestCategorization = () => {
    if (!testText.trim()) {
      setError('Please enter some text to test');
      return;
    }

    const results: { category: string; subcategory: string; score: number }[] = [];
    const text = testText.toLowerCase();

    // Only test against subcategory keywords
    if (config.subcategories) {
      Object.entries(config.subcategories).forEach(([category, subcats]) => {
        Object.entries(subcats).forEach(([subcategory, keywords]) => {
          let score = 0;
          keywords.forEach(keyword => {
            const regex = new RegExp(`\\b${keyword.toLowerCase()}\\b`, 'gi');
            const matches = text.match(regex);
            if (matches) score += matches.length;
          });
          if (score > 0) {
            results.push({ category, subcategory, score });
          }
        });
      });
    }

    // Sort results by score (highest first)
    const sortedResults = results.sort((a, b) => b.score - a.score);
    
    // Convert to the format expected by the component
    const formattedResults: { [key: string]: number } = {};
    sortedResults.forEach(result => {
      formattedResults[`${result.category} > ${result.subcategory}`] = result.score;
    });

    setTestResults(formattedResults);
  };

  const handleDragStart = (e: React.DragEvent, category: string) => {
    setDraggedCategory(category);
    e.dataTransfer.effectAllowed = 'move';
  };

  const handleDragOver = (e: React.DragEvent) => {
    e.preventDefault();
    e.dataTransfer.dropEffect = 'move';
  };

  const handleDrop = (e: React.DragEvent, targetCategory: string) => {
    e.preventDefault();
    if (!draggedCategory || draggedCategory === targetCategory) return;

    const newOrder = [...(config.category_order || Object.keys(config.category_keywords))];
    const draggedIndex = newOrder.indexOf(draggedCategory);
    const targetIndex = newOrder.indexOf(targetCategory);

    newOrder.splice(draggedIndex, 1);
    newOrder.splice(targetIndex, 0, draggedCategory);

    setConfig(prev => ({ ...prev, category_order: newOrder }));
    setDraggedCategory(null);
    setHasUnsavedChanges(true);
  };

  const categories = config.category_order || Object.keys(config.category_keywords);

  // Show login form if not authenticated
  if (!isAuthenticated) {
    return <LoginForm onLoginSuccess={handleLoginSuccess} />;
  }

  return (
    <Layout>
      <div className="max-w-7xl mx-auto px-4 py-8">
        <div className="bg-white rounded-lg shadow-sm border border-gray-200">
          {/* Header Section */}
          <div className="border-b border-gray-200 px-6 py-4">
            <div className="flex justify-between items-center">
              <div>
                <h1 className="text-2xl font-semibold text-gray-900">Category Management</h1>
                <p className="text-sm text-gray-600 mt-1">
                  {user?.isAdmin ? 
                    'Manage global categories and subcategories' : 
                    'View categories and subcategories'
                  }
                </p>
              </div>
              {(user?.isAdmin) && (
                <button
                  onClick={saveConfig}
                  disabled={loading || !hasUnsavedChanges}
                  className="px-4 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
                >
                  {loading ? 'Saving...' : 'Save Changes'}
                </button>
              )}
            </div>
          </div>

          {/* Status Messages */}
          <div className="px-6 py-4 space-y-3">
            {error && (
              <div className="p-3 bg-red-50 border border-red-200 text-red-700 rounded-md text-sm">
                {error}
              </div>
            )}

            {success && (
              <div className="p-3 bg-green-50 border border-green-200 text-green-700 rounded-md text-sm">
                {success}
              </div>
            )}
          </div>

          {/* Mode Indicator */}
          <div className="px-6">
            <div className={`p-3 rounded-md text-sm ${
              user?.isAdmin 
                ? 'bg-green-50 text-green-800 border border-green-200' 
                : 'bg-blue-50 text-blue-800 border border-blue-200'
            }`}>
              <div className="flex items-center">
                <div className={`w-2 h-2 rounded-full mr-2 ${
                  user?.isAdmin ? 'bg-green-400' : 'bg-blue-400'
                }`}></div>
                {user?.isAdmin ? 'Admin Mode: Full editing enabled' : 'View Mode: Read-only access'}
              </div>
            </div>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
            <div className="lg:col-span-2">
              {(user?.isAdmin) && (
                <div className="mb-6 p-4 bg-gray-50 rounded-lg">
                  <h3 className="text-sm font-medium text-gray-700 mb-3">Add New Category</h3>
                  <div className="flex space-x-3">
                    <input
                      type="text"
                      value={newCategory}
                      onChange={(e) => setNewCategory(e.target.value)}
                      placeholder="Enter category name"
                      className="flex-1 px-3 py-2 text-sm border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
                    />
                    <button
                      onClick={handleAddCategory}
                      className="px-4 py-2 bg-green-600 text-white text-sm rounded-md hover:bg-green-700 transition-colors"
                    >
                      Add Category
                    </button>
                  </div>
                </div>
              )}

                <div className="space-y-4">
                  {categories.map(category => (
                    <div key={category} className="border border-gray-200 rounded-lg bg-white overflow-hidden">
                      {/* Category Header */}
                      <div className="px-4 py-3 bg-gray-50 border-b border-gray-200">
                        <div className="flex items-center justify-between">
                          <div className="flex items-center space-x-2">
                            <div className="w-2 h-2 bg-blue-500 rounded-full"></div>
                            <h3 className="text-base font-semibold text-gray-900">{category}</h3>
                          </div>
                          <div className="text-sm text-gray-500">
                            {Object.keys(config.subcategories?.[category] || {}).length} subcategories
                          </div>
                        </div>
                      </div>

                      {/* Subcategories */}
                      <div className="p-4 space-y-3">
                        {Object.entries(config.subcategories?.[category] || {}).map(([subcategory, keywords]) => (
                          <div key={subcategory} className="border border-gray-100 rounded-md p-3 bg-gray-50">
                            <div className="flex items-center justify-between mb-2">
                              <h4 className="text-sm font-medium text-gray-900">{subcategory}</h4>
                              {(user?.isAdmin) && (
                                <div className="flex space-x-1">
                                  <button
                                    onClick={() => {
                                      const newName = prompt('Enter new subcategory name:', subcategory);
                                      if (newName) handleRenameSubcategory(category, subcategory, newName);
                                    }}
                                    className="px-2 py-1 text-xs bg-yellow-100 text-yellow-800 rounded hover:bg-yellow-200 transition-colors"
                                  >
                                    Rename
                                  </button>
                                  <button
                                    onClick={() => handleDeleteSubcategory(category, subcategory)}
                                    className="px-2 py-1 text-xs bg-red-100 text-red-800 rounded hover:bg-red-200 transition-colors"
                                  >
                                    Delete
                                  </button>
                                </div>
                              )}
                            </div>
                            
                            <div className="space-y-2">
                              <div className="flex flex-wrap gap-1">
                                {keywords.map(keyword => (
                                  <span
                                    key={keyword}
                                    className="inline-flex items-center px-2 py-1 text-xs bg-blue-100 text-blue-800 rounded"
                                  >
                                    {keyword}
                                    {(user?.isAdmin) && (
                                      <button
                                        onClick={() => handleRemoveKeyword(category, keyword, subcategory)}
                                        className="ml-1 text-red-600 hover:text-red-800"
                                      >
                                        ×
                                      </button>
                                    )}
                                  </span>
                                ))}
                              </div>
                              {(user?.isAdmin) && (
                                <input
                                  type="text"
                                  placeholder="Add keyword..."
                                  className="w-full text-sm px-2 py-1 border border-gray-300 rounded focus:outline-none focus:ring-1 focus:ring-blue-500"
                                  onKeyPress={(e) => {
                                    if (e.key === 'Enter') {
                                      const value = e.currentTarget.value;
                                      if (value.trim()) {
                                        handleAddKeyword(category, value, subcategory);
                                        e.currentTarget.value = '';
                                      }
                                    }
                                  }}
                                />
                              )}
                            </div>
                          </div>
                        ))}
                        
                        {(user?.isAdmin) && (
                          <div className="border-2 border-dashed border-gray-300 rounded-md p-3">
                            <div className="flex items-center space-x-2">
                              <span className="text-sm text-gray-600">+</span>
                              <input
                                type="text"
                                placeholder={`Add subcategory to ${category}`}
                                className="flex-1 text-sm px-2 py-1 border border-gray-300 rounded focus:outline-none focus:ring-1 focus:ring-blue-500"
                                onKeyPress={(e) => {
                                  if (e.key === 'Enter') {
                                    const value = e.currentTarget.value;
                                    if (value.trim()) {
                                      setConfig(prev => ({
                                        ...prev,
                                        subcategories: {
                                          ...prev.subcategories,
                                          [category]: {
                                            ...prev.subcategories?.[category],
                                            [value]: []
                                          }
                                        }
                                      }));
                                      e.currentTarget.value = '';
                                      setHasUnsavedChanges(true);
                                    }
                                  }
                                }}
                              />
                            </div>
                          </div>
                        )}
                      </div>
                    </div>
                  ))}
                </div>
            </div>

            <div className="lg:col-span-1 space-y-4">
              {/* Test Section */}
              <div className="bg-white border border-gray-200 rounded-lg p-4">
                <h3 className="text-base font-semibold text-gray-900 mb-3">Test Categorization</h3>
                <textarea
                  value={testText}
                  onChange={(e) => setTestText(e.target.value)}
                  placeholder="Enter text to test..."
                  className="w-full h-24 px-3 py-2 text-sm border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                />
                <button
                  onClick={handleTestCategorization}
                  className="mt-3 w-full px-3 py-2 bg-blue-600 text-white text-sm rounded-md hover:bg-blue-700 transition-colors"
                >
                  Test Text
                </button>

                {Object.keys(testResults).length > 0 && (
                  <div className="mt-4">
                    <h4 className="text-sm font-medium text-gray-900 mb-2">Results</h4>
                    <div className="space-y-2">
                      {Object.entries(testResults)
                        .map(([categoryPath, score]) => {
                          const parts = categoryPath.split(' > ');
                          const category = parts[0];
                          const subcategory = parts[1];
                          return (
                            <div key={categoryPath} className="flex justify-between items-center py-2 border-b border-gray-100 last:border-0">
                              <div>
                                <div className="text-sm font-medium text-gray-900">{subcategory}</div>
                                <div className="text-xs text-gray-500">{category}</div>
                              </div>
                              <div className="px-2 py-1 bg-blue-100 text-blue-800 text-xs rounded-full">
                                {score}
                              </div>
                            </div>
                          );
                        })}
                    </div>
                  </div>
                )}
              </div>

              {/* Subcategory controls removed as they're integrated in the main view */}
              {/* Removed redundant subcategory controls */}
            </div>
          </div>
        </div>
      </div>
    </Layout>
  );
};

export default CategoryManager;
