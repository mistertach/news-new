# News Categorizer

A Python application that fetches and categorizes news articles for oil and gas companies, then sends email summaries.

## Features

- Fetches news from Google News RSS feeds
- Categorizes articles based on keywords
- Sends email summaries with categorized news
- Configurable time periods and timezones
- Web API endpoint for triggering email sends

## Prerequisites

- Python 3.8+
- Gmail account with App Password enabled (for sending emails)

## Setup

1. Clone this repository
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Create a `.env` file in the project root with your email configuration:
   ```
   EMAIL_SENDER=your-email@gmail.com
   EMAIL_PASSWORD=your-app-password
   EMAIL_RECIPIENTS=recipient1@example.com,recipient2@example.com
   ```

   **Note:** For Gmail, you'll need to generate an App Password:
   1. Go to your Google Account settings
   2. Enable 2-Step Verification if not already enabled
   3. Go to Security > App Passwords
   4. Generate a new app password for this application

## Running the Application

1. Start the web server:
   ```bash
   python main.py
   ```

2. The server will start on `http://localhost:8080`

## API Endpoints

- `GET /` - Check if the service is running
- `POST /send-news` - Trigger a news summary email
  - Query parameters:
    - `days` (optional): Number of days to look back (default: 2)
    - `timezone` (optional): Timezone for filtering (default: Asia/Riyadh)

Example:
```bash
curl -X POST "http://localhost:8080/send-news?days=2&timezone=Asia/Riyadh"
```

## Running the Script Directly

You can also run the script directly from the command line:

```bash
python news_categorizer.py --days 2 --timezone Asia/Riyadh --email --sender your-email@gmail.com --password your-app-password --recipients recipient@example.com
```

## License

This project is licensed under the MIT License.
