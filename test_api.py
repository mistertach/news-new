import requests
import json
from pprint import pprint

# Test /api/news endpoint
def test_news_api():
    print("Testing /api/news endpoint...")
    try:
        # First login to get session
        login_resp = requests.post(
            'http://localhost:8086/api/auth/login',
            json={"email": "agustin.rubini@gmail.com", "password": "password123"},
            allow_redirects=False
        )
        
        if login_resp.status_code != 200:
            print(f"Login failed: {login_resp.status_code}")
            print("Trying to test endpoint directly without authentication...")
            
            # Let's test the endpoint directly to see if there's a backend issue
            direct_resp = requests.get('http://localhost:8086/api/news', params={
                'days': 2,
                'timezone': 'UTC'
            })
            
            if direct_resp.status_code == 200:
                print("Direct request succeeded without authentication!")
                data = direct_resp.json()
                for category, articles in data.items():
                    print(f"{category}: {len(articles)} articles")
                return
            else:
                print(f"Direct request also failed: {direct_resp.status_code}")
                print(direct_resp.text)
                return
        
        cookies = login_resp.cookies
        
        # Now fetch news with session cookies
        resp = requests.get(
            'http://localhost:8086/api/news',
            params={
                'days': 2,
                'timezone': 'UTC'
            },
            cookies=cookies
        )
        
        if resp.status_code == 200:
            data = resp.json()
            print("Success! API returned data:")
            # Print the categories and number of articles
            for category, articles in data.items():
                print(f"{category}: {len(articles)} articles")
                
            # Check if any articles have subcategories
            for category, articles in data.items():
                if articles:
                    sample_article = articles[0]
                    print("\nSample article:")
                    print(f"Title: {sample_article['title']}")
                    print(f"Company: {sample_article['company']}")
                    print(f"Subcategory: {sample_article.get('subcategory', 'None')}")
                    break
        else:
            print(f"Failed to fetch news: {resp.status_code}")
            print(resp.text)
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    test_news_api()
