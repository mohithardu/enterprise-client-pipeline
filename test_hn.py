import requests
import json
import re

def test_fetch_latest_hn_hiring():
    search_url = "https://hn.algolia.com/api/v1/search_by_date?tags=story,author_whoishiring&query=Ask%20HN:%20Who%20is%20hiring"
    headers = {"User-Agent": "Mozilla/5.0"}
    res = requests.get(search_url, headers=headers, timeout=10)
    data = res.json()
    hits = data.get("hits", [])
    print(f"Found {len(hits)} 'Who is hiring' threads:")
    for h in hits[:3]:
        print(f"ID: {h['objectID']} | Title: {h['title']} | Date: {h['created_at']}")
        
    if hits:
        top_id = hits[0]['objectID']
        print(f"\nFetching top thread details for {top_id}...")
        item_url = f"https://hn.algolia.com/api/v1/items/{top_id}"
        item_res = requests.get(item_url, headers=headers, timeout=15)
        item_data = item_res.json()
        children = item_data.get("children", [])
        print(f"Total comments/companies: {len(children)}")
        for c in children[:5]:
            text = c.get("text") or ""
            author = c.get("author")
            first_line = text.split("\n")[0] if text else ""
            clean_first = re.sub(r'<[^>]+>', ' ', first_line)[:120]
            print(f" - Author: {author} | Header: {clean_first}")

if __name__ == "__main__":
    test_fetch_latest_hn_hiring()
