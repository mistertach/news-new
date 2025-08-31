import React, { useState, useMemo } from 'react';
import { NewsArticle } from '../../types';

interface NewsCategoryProps {
  category: string;
  articles: NewsArticle[];
}

const NewsCategory: React.FC<NewsCategoryProps> = ({ category, articles }) => {
  const [isExpanded, setIsExpanded] = useState(false);
  const [expandedSubcategories, setExpandedSubcategories] = useState<Set<string>>(new Set());
  
  // Group articles by subcategory
  const articlesBySubcategory = useMemo(() => {
    const grouped: Record<string, NewsArticle[]> = {};
    
    // Sort all articles by date
    const sorted = [...articles].sort((a, b) => {
      return new Date(b.published).getTime() - new Date(a.published).getTime();
    });
    
    // Group by subcategory
    sorted.forEach(article => {
      const subcategory = article.subcategory || 'Other';
      if (!grouped[subcategory]) {
        grouped[subcategory] = [];
      }
      grouped[subcategory].push(article);
    });
    
    return grouped;
  }, [articles]);
  
  // Get sorted subcategories
  const subcategories = useMemo(() => {
    return Object.keys(articlesBySubcategory).sort();
  }, [articlesBySubcategory]);
  

  // Format date to be more readable
  const formatDate = (dateString: string): string => {
    const date = new Date(dateString);
    return date.toLocaleDateString('en-US', {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    });
  };
  
  const toggleSubcategory = (subcategory: string) => {
    setExpandedSubcategories(prev => {
      const newSet = new Set(prev);
      if (newSet.has(subcategory)) {
        newSet.delete(subcategory);
      } else {
        newSet.add(subcategory);
      }
      return newSet;
    });
  };
  
  // Auto-expand subcategories when category is expanded
  React.useEffect(() => {
    if (isExpanded) {
      // Add all subcategories to expanded set when category is expanded
      setExpandedSubcategories(new Set(subcategories));
    }
  }, [isExpanded, subcategories]);

  return (
    <div className="mb-6 border border-gray-200 rounded-lg shadow-sm">
      <div 
        className="flex justify-between items-center p-4 bg-gray-50 cursor-pointer"
        onClick={() => setIsExpanded(!isExpanded)}
      >
        <h2 className="text-xl font-semibold flex items-center">
          {category}
          <span className="ml-2 bg-blue-500 text-white text-sm rounded-full px-2 py-1">
            {articles.length}
          </span>
        </h2>
        <button className="text-gray-500 focus:outline-none">
          {isExpanded ? (
            <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 15l7-7 7 7" />
            </svg>
          ) : (
            <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
            </svg>
          )}
        </button>
      </div>
      
      {isExpanded && (
        <div className="p-4 bg-white">
          {subcategories.length > 0 ? (
            <div className="space-y-4">
              {subcategories.map(subcategory => (
                <div key={subcategory} className="border-b border-gray-100 pb-2 last:border-b-0">
                  <div 
                    className="flex justify-between items-center py-2 px-2 bg-gray-50 rounded cursor-pointer"
                    onClick={() => toggleSubcategory(subcategory)}
                  >
                    <h3 className="text-md font-medium flex items-center">
                      {subcategory}
                      <span className="ml-2 bg-blue-400 text-white text-xs rounded-full px-2 py-0.5">
                        {articlesBySubcategory[subcategory].length}
                      </span>
                    </h3>
                    <button className="text-gray-400 focus:outline-none">
                      {expandedSubcategories.has(subcategory) ? (
                        <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 15l7-7 7 7" />
                        </svg>
                      ) : (
                        <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
                        </svg>
                      )}
                    </button>
                  </div>
                  
                  {expandedSubcategories.has(subcategory) && (
                    <ul className="divide-y divide-gray-100 pl-4 mt-2">
                      {articlesBySubcategory[subcategory].map((article, index) => (
                        <li key={index} className="py-2">
                          <div className="flex flex-col">
                            <div className="flex items-start">
                              <a 
                                href={article.link} 
                                target="_blank" 
                                rel="noopener noreferrer"
                                className="text-blue-600 hover:text-blue-800 font-medium"
                              >
                                {article.title}
                              </a>
                            </div>
                            <div className="text-sm text-gray-500 mt-1">
                              <span className="font-medium">{article.company}</span> • {formatDate(article.published)}
                            </div>
                          </div>
                        </li>
                      ))}
                    </ul>
                  )}
                </div>
              ))}
            </div>
          ) : (
            <p className="text-gray-500 italic">No articles in this category.</p>
          )}
        </div>
      )}
    </div>
  );
};

export default NewsCategory;
