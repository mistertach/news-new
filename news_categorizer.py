"""
news_categorizer.py
-------------------

This script collects recent news articles from Google News RSS feeds for a
list of oil and gas companies and classifies them into a set of
predefined categories. It then produces a simple textual summary (suitable
for inclusion in an email) that groups the articles by category, lists
each headline and includes a hyperlink to the original article.

Key features:

* Uses the `feedparser` library to parse RSS feeds.
* Respects a configurable time window (default: last 2 days) and
  filters out older articles.
* Categorizes articles by matching keywords in the title and summary
  against a dictionary of categories and keywords.
* Outputs a plaintext summary grouped by category.

Usage:

    python news_categorizer.py \
        --days 2 \
        --timezone Asia/Riyadh \
        --company "ADNOC" "ExxonMobil" ...

If no companies are specified on the command line the script defaults
to the Top 20 competitors of Aramco.

"""

import argparse
import feedparser
import time
import re
import html
import urllib.request
import urllib.parse
import calendar
from datetime import datetime, timedelta
from dateutil import parser
from collections import defaultdict
import pytz
from email.mime.text import MIMEText
import smtplib
import json
import os
import logging
from bs4 import BeautifulSoup
from url_resolver_service import url_resolver_service

try:
    import feedparser
except ImportError as exc:
    raise SystemExit(
        "The 'feedparser' library is required for this script. "
        "Install it with 'pip install feedparser'."
    ) from exc


def load_config(config_path: str = "config.json") -> tuple[list[str], dict[str, list[str]], dict, list[str], dict]:
    """Load companies, category keywords, search parameters, and category order from a JSON config file.
    Automatically synchronizes companies in company_search_params with the main companies list.
    Derives category_keywords from subcategories."""
    try:
        with open(config_path, 'r') as f:
            config = json.load(f)
        
        # Get the main companies list
        companies = config["companies"]
        
        # Get company_search_params if it exists, otherwise create empty dict
        company_search_params = config.get("company_search_params", {})
        
        # Get subcategories if it exists
        subcategories = config.get("subcategories", {})
        
        # Generate category_keywords from subcategories
        # This combines all subcategory keywords into category level keywords
        category_keywords = {}
        for category, subcats in subcategories.items():
            # Combine all keywords from subcategories into a flat list for this category
            all_keywords = []
            for subcat_name, keywords in subcats.items():
                all_keywords.extend(keywords)
            # Remove duplicates while preserving order
            seen = set()
            category_keywords[category] = [kw for kw in all_keywords if not (kw in seen or seen.add(kw))]
        
        # Get category_order if it exists, otherwise use keys from category_keywords
        category_order = config.get("category_order", list(category_keywords.keys()))
        
        # If company_search_params exists, synchronize it with the main companies list
        if "companies" in company_search_params:
            # Create a map of existing company search params for easy lookup
            existing_params_map = {company["name"]: company for company in company_search_params["companies"]}
            
            # Create updated list with all companies from main list
            # and their corresponding search params if available
            updated_companies = []
            for company_name in companies:
                if company_name in existing_params_map:
                    # Use existing params
                    updated_companies.append(existing_params_map[company_name])
                else:
                    # Create default params for companies without existing params
                    updated_companies.append({
                        "name": company_name,
                        "ticker": "",
                        "inclusion_terms": "",
                        "exclusion_terms": ""
                    })
            
            # Update company_search_params with synchronized list
            company_search_params["companies"] = updated_companies
        
        return companies, category_keywords, company_search_params, category_order, subcategories
    except FileNotFoundError:
        print(f"Error: Configuration file not found at {config_path}")
        exit(1)
    except json.JSONDecodeError:
        print(f"Error: Could not decode JSON from {config_path}")
        exit(1)


def categorize_article(title: str, summary: str, category_keywords: dict[str, list[str]], subcategories: dict = None) -> tuple[str, str]:
    """
    Categorize an article by matching keywords against its title and summary.
    Prioritizes subcategory keywords for more precise categorization.
    
    Args:
        title: The article title.
        summary: The article summary.
        category_keywords: Dictionary mapping categories to keywords.
        subcategories: Dictionary mapping categories to subcategory dictionaries.
    
    Returns:
        A tuple containing (category, subcategory).
        If no category matches, returns ("Other", None).
        If no subcategory matches but category does, returns (category, None).
    """
    # Split text into words for whole-word matching
    text = (title + " " + summary).lower()
    words = set(text.split())
    
    best_category = None
    best_subcategory = None
    best_combined_score = 0
    
    # If we have subcategories, prioritize them for categorization
    if subcategories:
        # Find the best matching category+subcategory combination
        for category, subcats in subcategories.items():
            for subcategory, keywords in subcats.items():
                # Count matches at the subcategory level
                score = sum(1 for k in keywords if k.lower() in words)
                if score > 0 and score > best_combined_score:
                    best_category = category
                    best_subcategory = subcategory
                    best_combined_score = score
    
    # If we haven't found a match by subcategory (or if subcategories aren't provided),
    # fall back to the generated category_keywords
    if best_combined_score == 0:
        best_category_score = 0
        for category, keywords in category_keywords.items():
            score = sum(1 for k in keywords if k.lower() in words)
            if score > best_category_score:
                best_category = category
                best_category_score = score
                best_combined_score = score
    
    # If still no match, return "Other"
    if best_combined_score == 0:
        return "Other", None
    
    return best_category, best_subcategory


def normalize_title(title: str) -> str:
    """Normalize a title for deduplication by lowercasing and removing common words."""
    # Remove common words that don't add meaning for deduplication
    common_words = {'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by', 'is', 'are', 'was', 'were', 'be', 'been', 'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would', 'could', 'should', 'may', 'might', 'must', 'can', 'report', 'reports', 'reported', 'says', 'said'}
    words = title.lower().split()
    return ' '.join(word for word in words if word not in common_words)


def sanitize_html_summary(html_content: str) -> str:
    """Convert HTML content to plain text by removing HTML tags and unescaping entities."""
    import re
    # Remove HTML tags
    clean_text = re.sub(r'<[^>]+>', '', html_content)
    # Unescape HTML entities
    clean_text = html.unescape(clean_text)
    # Clean up extra whitespace
    clean_text = re.sub(r'\s+', ' ', clean_text).strip()
    return clean_text


def fetch_and_categorize(
    companies: list[str],
    days: int,
    tz: str,
    category_keywords: dict[str, list[str]],
    company_search_params: dict = None,
    subcategories: dict = None,
) -> dict[str, list[tuple[str, str, str, datetime, str, str]]]:
    """Fetch news from Google News RSS feeds, filter by date, and categorize.

    Args:
        companies: A list of company names to search for.
        days: The number of past days to search for news.
        tz: The timezone for date filtering.
        category_keywords: A dictionary mapping categories to keywords.
        company_search_params: Optional dictionary with company-specific search parameters.
        subcategories: Optional dictionary mapping categories to subcategory dictionaries.

    Returns:
        A dictionary where keys are category names and values are lists of
        (title, link, company_name, published_date, summary, subcategory) tuples.
    """
    # Use pytz for timezone handling instead of ZoneInfo
    tz_obj = pytz.timezone(tz)
    now = datetime.now(tz_obj)
    cutoff = now - timedelta(days=days)
    results: dict[str, list[tuple[str, str, str, datetime, str, str]]] = defaultdict(list)
    
    # Track normalized titles we've already seen to avoid duplicates
    seen_titles = set()
    
    # Create a mapping of company names to their search parameters
    company_params = {}
    if company_search_params and "companies" in company_search_params:
        for company_info in company_search_params["companies"]:
            company_params[company_info["name"]] = {
                "ticker": company_info.get("ticker", ""),
                "inclusion_terms": company_info.get("inclusion_terms", ""),
                "exclusion_terms": company_info.get("exclusion_terms", "")
            }

    for company in companies:
        # Check if we have specific search parameters for this company
        if company in company_params:
            params = company_params[company]
            company_name = company
            
            # If ticker is provided, include it in the search with OR
            company_query = f'"{company}"'
            if params["ticker"]:
                company_query = f'({company_query} OR "{params["ticker"]}")'
                
            # Add inclusion terms if available
            inclusion_terms = ""
            if params["inclusion_terms"]:
                inclusion_terms = f' AND ({params["inclusion_terms"]})'
                
            # Add exclusion terms if available
            exclusion_terms = ""
            if params["exclusion_terms"]:
                exclusion_terms = f' {params["exclusion_terms"]}'
                
            query = f'{company_query}{inclusion_terms}{exclusion_terms} when:{days}d'
        else:
            # Fallback to simple search if no specific parameters
            query = f'intitle:"{company}" when:{days}d'
            
        encoded_query = urllib.parse.quote(query)
        url = (
            f"https://news.google.com/rss/search?q={encoded_query}"
            "&hl=en-US&gl=US&ceid=US:en"
        )
        req = urllib.request.Request(
            url,
            headers={
                'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.114 Safari/537.36'
            }
        )
        try:
            with urllib.request.urlopen(req) as response:
                feed_content = response.read()
        except urllib.error.URLError as e:
            print(f"Error fetching feed for {company}: {e}")
            continue

        feed = feedparser.parse(feed_content)

        for entry in feed.entries:
            # Convert published time to a timezone-aware datetime object (UTC)
            # Convert UTC struct_time to a timestamp, then to a timezone-aware datetime
            published_timestamp = calendar.timegm(entry.published_parsed)
            published_date_utc = datetime.fromtimestamp(published_timestamp, tz=pytz.utc)

            # Now, the comparison is between two timezone-aware datetime objects
            if published_date_utc < cutoff:
                continue

            # For storing and returning, we can use the timezone-aware UTC date
            published_date = published_date_utc

            title = entry.title.replace(f" - {entry.source.title}", "")
            
            # Ensure the article is relevant to the company
            if company.lower() not in (title.lower() + entry.summary.lower()):
                continue

            # Normalize the title for deduplication check
            normalized_title = normalize_title(title)
            
            # Only add the article if we haven't seen a similar title
            if normalized_title not in seen_titles:
                seen_titles.add(normalized_title)
                category, subcategory = categorize_article(title, entry.summary, category_keywords, subcategories)
                # Sanitize HTML summary to plain text
                sanitized_summary = sanitize_html_summary(entry.summary)
                results[category].append((title, entry.link, company, published_date, sanitized_summary, subcategory))
            else:
                print(f"Skipping duplicate: {title}")

    # Trigger background URL resolution for all collected articles
    try:
        all_articles = []
        for category_articles in results.values():
            all_articles.extend(category_articles)
        
        if all_articles:
            print(f"Starting background URL resolution for {len(all_articles)} articles...")
            url_resolver_service.pre_resolve_articles(all_articles)
    except Exception as e:
        print(f"Warning: Background URL resolution failed: {e}")
        # Don't fail the entire operation if URL resolution fails

    return results


def format_summary_html(results: dict[str, list[tuple[str, str, str, datetime, str, str]]], category_order: list[str], days: int) -> str:
    """Format the categorized news into an HTML string for email.

    Args:
        results: A dictionary of categorized news with (title, link, company, published_date).
        category_order: The list of categories in desired order.
        days: The number of days the summary covers.

    Returns:
        An HTML-formatted string.
    """
    total_articles = sum(len(articles) for articles in results.values())
    
    summary_lines = [
        f"<li>Total articles: <strong>{total_articles}</strong></li>"
    ]
    for category, articles in sorted(results.items()):
        if articles:
            summary_lines.append(f"<li>{category}: <strong>{len(articles)}</strong></li>")

    html = f"""
    <html>
    <head>
    <style>
        body {{ font-family: sans-serif; margin: 20px; }}
        h1 {{ color: #2c3e50; }}
        h2 {{ color: #34495e; border-bottom: 2px solid #3498db; padding-bottom: 5px; }}
        h3.subcategory {{ color: #2980b9; margin-top: 10px; margin-bottom: 5px; font-size: 16px; }}
        table {{ width: 100%; border-collapse: collapse; margin-bottom: 20px; }}
        th, td {{ text-align: left; padding: 8px; border-bottom: 1px solid #ddd; }}
        a {{ color: #3498db; text-decoration: none; }}
        a:hover {{ text-decoration: underline; }}
        .summary {{ list-style-type: none; padding-left: 0; }}
        .footer {{ margin-top: 30px; font-style: italic; color: #7f8c8d; }}
    </style>
    </head>
    <body>
    <h1>🛢️ Oil & Gas News Summary ({days}-Day)</h1>
    <h2>Summary</h2>
    <ul class="summary">
        {''.join(summary_lines)}
    </ul>
    """

    sorted_categories = sorted(results.keys(), key=lambda k: category_order.index(k) if k in category_order else float('inf'))

    for category in sorted_categories:
        if not results[category]:
            continue
        html += f"<h2>{category}</h2>"
        html += "<table>"
        
        # Group articles by subcategory
        subcategory_articles = {}
        for article in results[category]:
            title, link, company, published_date, summary, subcategory = article
            subcategory_name = subcategory if subcategory else "Other"
            if subcategory_name not in subcategory_articles:
                subcategory_articles[subcategory_name] = []
            subcategory_articles[subcategory_name].append(article)
        
        # Display articles by subcategory
        for subcategory, articles in sorted(subcategory_articles.items()):
            html += f'<tr><td colspan="2"><h3 class="subcategory">{subcategory}</h3></td></tr>'
            for title, link, company, published_date, summary, _ in articles:
                date_str = published_date.strftime('%Y-%m-%d')
                html += f'<tr><td><strong>{company}:</strong> <a href="{link}">{title}</a> <em>({date_str})</em></td></tr>'
        html += "</table>"

    html += """
    <p class="footer">That's all folks for today, see you tomorrow!</p>
    </body></html>
    """
    return html


def send_email(
    subject: str,
    html_content: str,
    sender: str,
    password: str,
    recipients: list[str],
    smtp_server: str = "smtp.gmail.com",
    smtp_port: int = 587,
) -> None:
    """Send the given body as an HTML email."""
    msg = MIMEText(html_content, "html")
    msg["Subject"] = subject
    msg["From"] = sender
    msg["To"] = ", ".join(recipients)

    with smtplib.SMTP(smtp_server, smtp_port) as server:
        server.starttls()
        server.login(sender, password)
        server.sendmail(sender, recipients, msg.as_string())


def generate_news_summary(days: int, timezone: str) -> str:
    """
    Generate a news summary for the given number of days and timezone.
    
    Args:
        days: Number of days to look back for news
        timezone: Timezone for filtering news
        
    Returns:
        Formatted news summary as an HTML string.
    """
    # Load companies, category keywords and other config from config.json
    companies, category_keywords, company_search_params, category_order, subcategories = load_config()
    
    # Use companies from company_search_params if available
    search_companies = companies
    if company_search_params and "companies" in company_search_params:
        search_companies = [company_info["name"] for company_info in company_search_params["companies"]]
    
    results = fetch_and_categorize(search_companies, days, timezone, category_keywords, company_search_params, subcategories)
    return format_summary_html(results, category_order, days)


def run_news_categorizer(
    days: int,
    timezone: str,
    companies: list[str],
    category_keywords: dict[str, list[str]],
    company_search_params: dict = None,
    send_email_flag: bool = False,
    sender: str = None,
    password: str = None,
    recipients: list[str] = None,
    subcategories: dict = None,
    category_order: list[str] = None,
) -> str:
    """Run the core logic of the news categorizer.
    
    Args:
        days: Number of days to look back for news
        timezone: Timezone for filtering news
        companies: List of company names to search for
        category_keywords: Dictionary mapping categories to keywords
        company_search_params: Optional dictionary with company-specific search parameters
        send_email_flag: Whether to send an email
        sender: Email sender address
        password: Email password
        recipients: List of email recipients
        subcategories: Dictionary mapping categories to subcategory dictionaries
        category_order: List of categories in desired order
        
    Returns:
        HTML formatted news summary
    """
    # Use companies from company_search_params if available
    search_companies = companies
    if company_search_params and "companies" in company_search_params:
        search_companies = [company_info["name"] for company_info in company_search_params["companies"]]
    
    results = fetch_and_categorize(search_companies, days, timezone, category_keywords, company_search_params, subcategories)
    html_summary = format_summary_html(results, category_order, days)
    
    if send_email_flag:
        if not (sender and password and recipients):
            raise ValueError("Email sending requires sender, password, and recipients")
            
        subject = f"🛢️ Oil & Gas News Summary - Last {days} Days"
        try:
            send_email(subject, html_summary, sender, password, recipients)
            print("Email sent successfully!")
        except smtplib.SMTPAuthenticationError:
            print("Error: SMTP authentication failed. Check your email and password.")
        except smtplib.SMTPException as e:
            print(f"Error sending email: {e}")
            
    return html_summary


def main():
    parser = argparse.ArgumentParser(
        description="Fetch and categorize news articles for oil & gas companies."
    )
    parser.add_argument(
        "--days", type=int, default=2,
        help="Number of days back to search for news (default: 2)",
    )
    parser.add_argument(
        "--timezone", type=str, default="Asia/Riyadh",
        help="Timezone for filtering article dates (default: Asia/Riyadh)",
    )
    parser.add_argument(
        "--company", nargs="*",
        help="Company names to search for (default: companies from config)",
    )
    parser.add_argument(
        "--email", action="store_true",
        help="Send the summary via email",
    )
    parser.add_argument(
        "--sender", type=str,
        help="Email sender address (Gmail)",
    )
    parser.add_argument(
        "--password", type=str,
        help="Email account app password",
    )
    parser.add_argument(
        "--recipients", nargs="+",
        help="Recipient email addresses",
    )
    args = parser.parse_args()

    default_companies, category_keywords, company_search_params, category_order, subcategories = load_config()
    
    # Use companies from company_search_params if available
    if company_search_params and "companies" in company_search_params:
        default_companies = [company_info["name"] for company_info in company_search_params["companies"]]
        
    companies = args.company if args.company else default_companies
    
    try:
        html_summary = run_news_categorizer(
            days=args.days,
            timezone=args.timezone,
            companies=companies,
            category_keywords=category_keywords,
            company_search_params=company_search_params,
            send_email_flag=args.email,
            sender=args.sender,
            password=args.password,
            recipients=args.recipients,
            subcategories=subcategories,
            category_order=category_order
        )
    except ValueError as e:
        parser.error(str(e))


if __name__ == "__main__":
    main()
