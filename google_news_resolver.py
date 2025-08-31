import requests
import json
import base64
import re
import logging
from urllib.parse import unquote

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def resolve_google_news(url: str) -> str:
    """
    Resolves a Google News URL to the final article URL using a fast,
    non-Selenium approach by querying an internal Google API endpoint.
    """
    logger.info(f"Attempting to resolve Google News URL: {url}")

    # Extract the token from the URL, which is the part after 'articles/'
    match = re.search(r'articles/([^?]+)', url)
    if not match:
        logger.warning(f"Could not extract article token from URL: {url}")
        return url

    token = match.group(1)
    
    # This seems to be the most reliable non-browser way using the batchexecute endpoint.
    rpc_payload = [[["Usv6sf", f"[\\\"{token}\\\"]", None, "1"]]]
    
    headers = {
        'Content-Type': 'application/x-www-form-urlencoded;charset=UTF-8',
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
    }
    
    try:
        response = requests.post(
            'https://news.google.com/_/DotsSplashUi/data/batchexecute',
            headers=headers,
            data={'f.req': json.dumps(rpc_payload)}
        )
        response.raise_for_status()
        
        # The response starts with ")]}'", which needs to be stripped to parse the JSON.
        response_text = response.text.lstrip(")]}'")
        
        data = json.loads(response_text)
        
        # The actual content is nested deep inside a JSON string within the response
        inner_json_str = data[0][2]
        inner_data = json.loads(inner_json_str)
        
        # The URL is usually the first element in one of the nested lists
        if inner_data and inner_data[0] and inner_data[0][0]:
            final_url = inner_data[0][0]
            logger.info(f"Successfully resolved Google News URL to: {final_url}")
            return final_url
        else:
            logger.warning("Could not find final URL in batchexecute response.")
            
    except requests.exceptions.RequestException as e:
        logger.error(f"HTTP request to batchexecute failed: {e}")
    except (json.JSONDecodeError, IndexError, TypeError) as e:
        logger.error(f"Failed to parse batchexecute response: {e}")

    # Fallback if batchexecute fails
    logger.warning("batchexecute method failed. Trying simple redirect.")
    try:
        # A simple HEAD request can sometimes resolve the redirect
        redirect_response = requests.head(url, allow_redirects=True, timeout=5)
        if redirect_response.url != url:
            logger.info(f"Resolved via redirect to: {redirect_response.url}")
            return redirect_response.url
    except requests.exceptions.RequestException as e:
        logger.error(f"Redirect fallback failed: {e}")

    logger.error("All resolution methods failed. Returning original URL.")
    return url

if __name__ == '__main__':
    # Example usage for testing
    test_url_1 = "https://news.google.com/rss/articles/CBMiogFBVV95cUxQXzVmN2dLckZjaktSa2Q0VEVRZXp0RDBEQUxlRWNSejlKZjZDcHlQZDhQQ3pDUXNvVkxCcHdBZ1lMblZEb1QtYTVzVkotSTFSNF9TVVd2V3FzQXg4Y1QwaTZENFlBdkxyaGdFUXowcWt6YVE4eFA0VGZQeVR2MG1HSFpSVFpVZFdBQ2FkVFhyMXVCbHNseTJqUjdOSE1Mb1pyUnfSAacBQVVfeXFMUE12Rm9fVHFKVENmR2UtNlB1Y3Y2X3RfQ0NwbkFpNTZ6ZGZYb00xU3R3ZERXVG1mWFRRSHdpOTRxUk9lMUc5RVotellzcG9SQWItRlVlNlg1Y0JpTnJ4eDB6UGRveFhZUjZkc0NkdlFUeTc0U3lQSHhrd1pvU1JjeWN2QmZYbmJ5eHE3cml3RVhSR0V1M1VkaWU4RVphTUQ5b1JzY29zNjA?oc=5"
    resolved = resolve_google_news(test_url_1)
    print(f"Original: {test_url_1}")
    print(f"Resolved: {resolved}")

    test_url_2 = "https://news.google.com/articles/CBMiYWh0dHBzOi8vd3d3LmJsdW1iZXJlLmNvbS9uZXdzL2FydGljbGVzLzIwMjQtMDctMjMvaGVkZ2UtZnVuZC1zZWd1cnJhLWlzLXNhaWQtdG8tYmUtd2luZGluZy1kb3du0gEA?hl=en-US&gl=US&ceid=US%3Aen"
    resolved_2 = resolve_google_news(test_url_2)
    print(f"Original: {test_url_2}")
    print(f"Resolved: {resolved_2}")