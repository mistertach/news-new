import React, { useState, useEffect } from 'react';
import Header from '../components/layout/Header';
import { Config, CompanyInfo } from '../types';
import api from '../services/api';

const CompanyManagement: React.FC = () => {
  const [loading, setLoading] = useState<boolean>(true);
  const [saving, setSaving] = useState<boolean>(false);
  const [companies, setCompanies] = useState<CompanyInfo[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [newCompany, setNewCompany] = useState<CompanyInfo>({
    name: '',
    ticker: '',
    inclusion_terms: '',
    exclusion_terms: ''
  });

  useEffect(() => {
    fetchConfig();
  }, []);

  const fetchConfig = async () => {
    try {
      setLoading(true);
      const config: Config = await api.getConfig();
      
      // Create a map of company search params for easy lookup
      const companyParamsMap = new Map();
      if (config.company_search_params?.companies) {
        config.company_search_params.companies.forEach(company => {
          companyParamsMap.set(company.name, company);
        });
      }
      
      // Initialize companies list with all companies from the main list
      // and their corresponding search params if available
      const initializedCompanies: CompanyInfo[] = config.companies.map(companyName => {
        const existingParams = companyParamsMap.get(companyName);
        if (existingParams) {
          return existingParams;
        } else {
          // Create default params for companies without existing params
          return {
            name: companyName,
            ticker: '',
            inclusion_terms: '',
            exclusion_terms: ''
          };
        }
      });
      
      setCompanies(initializedCompanies);
      setError(null);
    } catch (err) {
      setError('Failed to load configuration. Please try again.');
      console.error('Error fetching config:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleCompanyChange = (index: number, field: keyof CompanyInfo, value: string) => {
    const updatedCompanies = [...companies];
    updatedCompanies[index] = {
      ...updatedCompanies[index],
      [field]: value
    };
    setCompanies(updatedCompanies);
  };

  const handleNewCompanyChange = (field: keyof CompanyInfo, value: string) => {
    setNewCompany({
      ...newCompany,
      [field]: value
    });
  };

  const addCompany = () => {
    if (!newCompany.name.trim()) {
      alert('Company name is required');
      return;
    }
    
    setCompanies([...companies, { ...newCompany }]);
    setNewCompany({
      name: '',
      ticker: '',
      inclusion_terms: '',
      exclusion_terms: ''
    });
  };

  const removeCompany = (index: number) => {
    const updatedCompanies = [...companies];
    updatedCompanies.splice(index, 1);
    setCompanies(updatedCompanies);
  };

  const handleSave = async () => {
    try {
      setSaving(true);
      
      // Get current config first
      const currentConfig = await api.getConfig();
      
      // Extract company names to keep the main companies list in sync
      const companyNames = companies.map(company => company.name);
      
      // Update with new search parameters and synchronized companies list
      const updatedConfig: Config = {
        ...currentConfig,
        // Update the main companies list to match the companies in search params
        companies: companyNames,
        company_search_params: {
          companies: companies
        }
      };
      
      await api.updateConfig(updatedConfig);
      setError(null);
      // Show success message
      const successMessage = 'Search parameters saved successfully!';
      alert(successMessage);
    } catch (err) {
      const errorMessage = 'Failed to save search parameters. Please try again.';
      setError(errorMessage);
      alert(errorMessage);
      console.error('Error saving config:', err);
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="min-h-screen bg-gray-50">
      <Header />
      <div className="container mx-auto px-4 py-8">
        <h1 className="text-2xl font-bold mb-6">Company Management</h1>
        
        {loading ? (
          <div className="text-center py-8">
            <p className="text-gray-600">Loading search parameters...</p>
          </div>
        ) : error ? (
          <div className="bg-red-100 border-l-4 border-red-500 text-red-700 p-4 mb-6">
            <p>{error}</p>
            <button 
              onClick={fetchConfig}
              className="mt-2 text-sm text-red-700 underline"
            >
              Try Again
            </button>
          </div>
        ) : (
          <div className="space-y-8">
            <div className="bg-white shadow rounded-lg p-6">
              <h2 className="text-xl font-semibold mb-4">Company Search Parameters</h2>
              <p className="text-gray-600 mb-4">
                Configure company-specific search parameters including ticker symbols, inclusion terms, and exclusion terms.
              </p>
              
              {companies.length > 0 ? (
                <div className="mb-8">
                  <div className="grid grid-cols-12 gap-4 mb-2 font-medium text-gray-700 border-b pb-2">
                    <div className="col-span-2">Company</div>
                    <div className="col-span-2">Ticker</div>
                    <div className="col-span-3">Inclusion Terms</div>
                    <div className="col-span-4">Exclusion Terms</div>
                    <div className="col-span-1">Actions</div>
                  </div>
                  
                  {companies.map((company, index) => (
                    <div key={index} className="grid grid-cols-12 gap-4 items-center py-2 border-b border-gray-100">
                      <div className="col-span-2">
                        <input
                          type="text"
                          className="w-full border rounded-md p-2"
                          value={company.name}
                          onChange={(e) => handleCompanyChange(index, 'name', e.target.value)}
                          placeholder="Company name"
                        />
                      </div>
                      <div className="col-span-2">
                        <input
                          type="text"
                          className="w-full border rounded-md p-2"
                          value={company.ticker || ''}
                          onChange={(e) => handleCompanyChange(index, 'ticker', e.target.value)}
                          placeholder="NYSE: XYZ"
                        />
                      </div>
                      <div className="col-span-3">
                        <input
                          type="text"
                          className="w-full border rounded-md p-2"
                          value={company.inclusion_terms || ''}
                          onChange={(e) => handleCompanyChange(index, 'inclusion_terms', e.target.value)}
                          placeholder="oil gas energy"
                        />
                      </div>
                      <div className="col-span-4">
                        <input
                          type="text"
                          className="w-full border rounded-md p-2"
                          value={company.exclusion_terms || ''}
                          onChange={(e) => handleCompanyChange(index, 'exclusion_terms', e.target.value)}
                          placeholder="-term1 -term2 -term3"
                        />
                      </div>
                      <div className="col-span-1 text-center">
                        <button
                          onClick={() => removeCompany(index)}
                          className="text-red-600 hover:text-red-800"
                          title="Remove company"
                        >
                          ✕
                        </button>
                      </div>
                    </div>
                  ))}
                </div>
              ) : (
                <div className="text-center py-6 bg-gray-50 rounded-md mb-6">
                  <p className="text-gray-500">No companies configured. Add your first company below.</p>
                </div>
              )}
              
              <div className="bg-gray-50 p-4 rounded-md">
                <h3 className="text-lg font-medium mb-3">Add New Company</h3>
                <div className="grid grid-cols-12 gap-4 items-end">
                  <div className="col-span-2">
                    <label className="block text-sm font-medium text-gray-700 mb-1">Company Name*</label>
                    <input
                      type="text"
                      className="w-full border rounded-md p-2"
                      value={newCompany.name}
                      onChange={(e) => handleNewCompanyChange('name', e.target.value)}
                      placeholder="Company name"
                    />
                  </div>
                  <div className="col-span-2">
                    <label className="block text-sm font-medium text-gray-700 mb-1">Ticker Symbol</label>
                    <input
                      type="text"
                      className="w-full border rounded-md p-2"
                      value={newCompany.ticker}
                      onChange={(e) => handleNewCompanyChange('ticker', e.target.value)}
                      placeholder="NYSE: XYZ"
                    />
                  </div>
                  <div className="col-span-3">
                    <label className="block text-sm font-medium text-gray-700 mb-1">Inclusion Terms</label>
                    <input
                      type="text"
                      className="w-full border rounded-md p-2"
                      value={newCompany.inclusion_terms}
                      onChange={(e) => handleNewCompanyChange('inclusion_terms', e.target.value)}
                      placeholder="oil gas energy"
                    />
                  </div>
                  <div className="col-span-4">
                    <label className="block text-sm font-medium text-gray-700 mb-1">Exclusion Terms</label>
                    <input
                      type="text"
                      className="w-full border rounded-md p-2"
                      value={newCompany.exclusion_terms}
                      onChange={(e) => handleNewCompanyChange('exclusion_terms', e.target.value)}
                      placeholder="-term1 -term2 -term3"
                    />
                  </div>
                  <div className="col-span-1">
                    <button
                      onClick={addCompany}
                      className="w-full px-3 py-2 bg-green-600 text-white rounded-md hover:bg-green-700"
                    >
                      Add
                    </button>
                  </div>
                </div>
                <p className="text-xs text-gray-500 mt-2">* Required field</p>
              </div>
              
              <div className="mt-6 bg-blue-50 p-4 rounded-md">
                <h3 className="text-md font-medium mb-2">Tips</h3>
                <ul className="text-sm text-gray-700 list-disc pl-5 space-y-1">
                  <li>Inclusion terms are specific keywords that will be combined with the company name using OR operators</li>
                  <li>Exclusion terms should start with a minus sign (e.g., -term) to exclude irrelevant results</li>
                  <li>For Shell, consider exclusions like: -seashell -egg -beach</li>
                  <li>For BP, consider exclusions like: -blood -pressure -measurement</li>
                </ul>
              </div>
            </div>

            <div className="flex justify-end">
              <button
                onClick={handleSave}
                disabled={saving}
                className={`px-6 py-2 rounded-md text-white ${
                  saving ? 'bg-blue-400' : 'bg-blue-600 hover:bg-blue-700'
                }`}
              >
                {saving ? 'Saving...' : 'Save Changes'}
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

export default CompanyManagement;
