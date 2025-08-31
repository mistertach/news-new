// Types for API responses and data structures

export interface NewsArticle {
  title: string;
  link: string;
  company: string;
  published: string; // ISO date string
  subcategory?: string; // Optional subcategory field
}

export interface CategorizedNews {
  [category: string]: NewsArticle[];
}

export interface CompanyInfo {
  name: string;
  ticker?: string;
  inclusion_terms?: string;
  exclusion_terms?: string;
}

export interface CompanySearchParams {
  companies: CompanyInfo[];
}

export interface SubcategoryKeywords {
  [subcategory: string]: string[];
}

export interface Subcategories {
  [category: string]: SubcategoryKeywords;
}

export interface User {
  email: string;
  name: string;
  is_admin: boolean;
  category_preferences: string[];
}

export interface Config {
  companies: string[];
  subcategories: {
    [category: string]: { [subcategory: string]: string[] };
  };
  category_order?: string[]; // Explicit ordering of categories
  company_search_params?: CompanySearchParams;
  user?: User;
}

export interface FilterParams {
  days: number;
  timezone: string;
  companies?: string; // Comma-separated list of companies
}

export interface EmailPreviewRequest {
  days: number;
  timezone: string;
}

export interface EmailPreviewResponse {
  html: string;
}

export interface ApiError {
  error: string;
}
