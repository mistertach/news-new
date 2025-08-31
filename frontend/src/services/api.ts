import axios from 'axios';
import { Config, CategorizedNews, FilterParams, EmailPreviewRequest, EmailPreviewResponse, CompanySearchParams } from '../types';

const axiosInstance = axios.create({
  withCredentials: true,
  baseURL: 'http://localhost:8086'
});

// Auth Service
export const login = async (credentials: any) => {
  const response = await axiosInstance.post('/api/auth/login', credentials);
  return response;
};

export const logout = async () => {
  return axiosInstance.post('/api/auth/logout');
};

export const getCurrentUser = async () => {
  return axiosInstance.get('/api/auth/me');
};

// Config Service
export const getConfig = async (): Promise<Config> => {
  const response = await axiosInstance.get('/api/config');
  return response.data;
};

export const updateConfig = async (config: Config): Promise<Config> => {
  console.log('Updating config with axiosInstance:', JSON.stringify(config, null, 2));
  const response = await axiosInstance.put('/api/config', config);
  return response.data;
};

// News Service
export const getNews = async (filters: FilterParams): Promise<CategorizedNews> => {
  const response = await axiosInstance.get('/api/news', { params: filters });
  return response.data;
};


// Admin Services
export const getUsers = async () => {
    const response = await axiosInstance.get('/api/admin/users');
    return response.data;
};

export const createUser = async (userData: any) => {
    const response = await axiosInstance.post('/api/admin/users', userData);
    return response.data;
};

export const deleteUser = async (email: string) => {
    const response = await axiosInstance.delete(`/api/admin/users?email=${email}`);
    return response.data;
};

// Email Preview Service
export const getEmailPreview = async (request: EmailPreviewRequest): Promise<EmailPreviewResponse> => {
    const response = await axiosInstance.post('/api/email-preview', request);
    return response.data;
};

// Company Search Params Service
export const getCompanySearchParams = async (): Promise<CompanySearchParams[]> => {
    const response = await axiosInstance.get('/api/company-search-params');
    return response.data;
};

export const updateCompanySearchParams = async (params: CompanySearchParams[]): Promise<CompanySearchParams[]> => {
    const response = await axiosInstance.post('/api/company-search-params', { params });
    return response.data;
};


const api = {
  // Auth endpoints
  login: async (credentials: any) => {
    const response = await axiosInstance.post('/api/auth/login', credentials);
    return response;
  },
  
  // Config endpoints
  getConfig: async (): Promise<Config> => {
    const response = await axiosInstance.get('/api/config');
    return response.data;
  },
  
  updateConfig: async (config: Config): Promise<Config> => {
    console.log('Updating config with api object:', JSON.stringify(config, null, 2));
    const response = await axiosInstance.put('/api/config', config);
    return response.data;
  },
  
  updateGlobalConfig: async (config: Config): Promise<any> => {
    console.log('Updating global config:', JSON.stringify(config, null, 2));
    const response = await axiosInstance.put('/api/admin/config', config);
    return response.data;
  },
  
  // News endpoints
  getNews: async (params: FilterParams): Promise<CategorizedNews> => {
    const response = await axios.get('/api/news', { params });
    return response.data;
  },
  
  // Email preview endpoint
  previewEmail: async (params: EmailPreviewRequest): Promise<EmailPreviewResponse> => {
    const response = await axios.post('/api/preview-email', params);
    return response.data;
  },
  
  // Send email
  sendEmail: async (params: FilterParams): Promise<string> => {
    const queryString = new URLSearchParams({
      days: params.days.toString(),
      timezone: params.timezone
    }).toString();
    
    const response = await axios.post(`/send-news?${queryString}`);
    return response.data;
  },
  
  // User preferences endpoints
  getUserPreferences: async (): Promise<any> => {
    const response = await axiosInstance.get('/api/user/preferences');
    return response.data;
  },
  
  updateUserPreferences: async (preferences: any): Promise<any> => {
    console.log('Updating user preferences:', JSON.stringify(preferences, null, 2));
    const response = await axiosInstance.put('/api/user/preferences', preferences);
    return response.data;
  }
};

export default api;
