# Subcategory Implementation Documentation

## Overview
This document outlines the implementation of subcategories in the news categorization system. The goal was to enhance the existing categorization mechanism to support hierarchical classification with both categories and subcategories.

## Changes Made

### 1. Configuration Structure
- Added a new `subcategories` top-level structure in `config.json`
- Subcategories are organized by category, with each subcategory containing its own list of keywords
- Example structure:
  ```json
  "subcategories": {
    "Category Name": {
      "Subcategory1": ["keyword1", "keyword2"],
      "Subcategory2": ["keyword3", "keyword4"]
    }
  }
  ```

### 2. Backend Changes

#### News Categorizer (`news_categorizer.py`)
- Updated `load_config()` function to load and return subcategories from config
- Enhanced `categorize_article()` to determine both category and subcategory based on keyword matching
- Modified `fetch_and_categorize()` to include subcategory information in article tuples
- Updated `format_summary_html()` to group articles by subcategory within each category
- Adjusted article tuple structure to include subcategory as the 6th element

#### API Endpoints (`main.py`)
- Updated `/api/news` endpoint to properly load and use subcategories
- Fixed subcategory handling in user configuration loading
- Modified serialization logic to include subcategory in news article responses
- Updated user configuration management to support subcategories

### 3. Frontend Changes

#### Types (`frontend/src/types.ts`)
- Added new `subcategory` field to the `NewsArticle` interface
- Created new interfaces for subcategory data structures:
  - `SubcategoryKeywords` for mapping subcategory names to keyword lists
  - `Subcategories` for mapping category names to their subcategories

#### News Category Component (`frontend/src/components/news/NewsCategory.tsx`)
- Enhanced the component to group articles by subcategory
- Added expandable/collapsible UI for subcategories
- Implemented sorting and display logic for subcategory sections

## Bug Fixes
- Fixed an issue in the `/api/news` endpoint where subcategories weren't being properly loaded from global config
- Ensured proper initialization of `company_search_params` variable in all code paths
- Fixed logic to load subcategories consistently across different user configurations

## How It Works

1. **Configuration**: Subcategories are defined in the config file, grouped by their parent category
2. **Categorization**: 
   - First, articles are categorized by their main category
   - Then, within that category, they're assigned to the best matching subcategory
   - If no subcategory matches, the article is assigned to "Other" within its category
3. **API**: API responses include subcategory information for each article
4. **Frontend**: Articles are displayed grouped by category, then by subcategory, with collapsible sections

## Testing
- API endpoints have been tested to confirm they include subcategory information
- Email summary generation correctly includes subcategory grouping
- Frontend displays articles properly grouped by subcategory

## Future Enhancements
- Add subcategory management UI in the admin panel
- Create analytics to track distribution of articles across subcategories
- Implement customizable subcategory ordering
