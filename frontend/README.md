# Oil & Gas News Aggregator Frontend

This is the frontend application for the Oil & Gas News Aggregator. It provides a user interface for reading categorized news, filtering by parameters, and managing categories and keywords.

## Features

- Dashboard showing categorized news articles with collapsible sections
- Category and keyword management UI
- Email preview and sending capabilities
- Filters for days, timezone, and companies

## Getting Started

### Prerequisites

- Node.js (v14 or later)
- npm or yarn
- Backend API running at http://localhost:8080

### Installation

1. Install dependencies:
```bash
npm install
# or
yarn
```

2. Start the development server:
```bash
npm start
# or
yarn start
```

3. Open http://localhost:5173 in your browser

## Building for Production

To build the app for production:

```bash
npm run build
# or
yarn build
```

This will create a `dist` folder with the compiled assets.

## Technology Stack

- React with TypeScript
- Tailwind CSS for styling
- React Router for navigation
- Axios for API requests
- Vite as the build tool
