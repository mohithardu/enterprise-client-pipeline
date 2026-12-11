import requests
import html
import re

def inspect_comments():
    item_url = "https://hn.algolia.com/api/v1/items/49522897"
    headers = {"User-Agent": "Mozilla/5.0"}
    res = requests.get(item_url, headers=headers, timeout=15)
    data = res.json()
    children = data.get("children", [])
    
    parsed = 0
    for c in children:
        raw_text = c.get("text") or ""
        # unescape HTML entities like &#x2F; -> /, &amp; -> &, etc.
        text = html.unescape(raw_text)
        # convert <p> to newlines and strip other tags
        text = re.sub(r'<p>', '\n\n', text)
        clean_text = re.sub(r'<[^>]+>', ' ', text).strip()
        
        # look for emails
        emails = re.findall(r'[\w\.-]+@[\w\.-]+\.\w+', clean_text)
        # look for urls
        urls = re.findall(r'https?://[^\s<>"]+', clean_text)
        
        lines = [line.strip() for line in clean_text.split('\n') if line.strip()]
        header = lines[0] if lines else "Unknown"
        
        # Check if remote or relevant tech
        is_remote = bool(re.search(r'\b(remote|anywhere|contract|part-time|consulting)\b', clean_text, re.I))
        has_tech = bool(re.search(r'\b(postgres|database|backend|cloud|aws|python|distributed|scale|sync|etl|architecture)\b', clean_text, re.I))
        
        if is_remote and has_tech and (emails or urls):
            parsed += 1
            print(f"=== [LEAD #{parsed}] ===")
            print(f"Header: {header[:100]}")
            print(f"Emails found: {emails}")
            print(f"URLs found: {urls[:2]}")
            print(f"Snippet: {clean_text[:250]}...\n")
            if parsed >= 6:
                break

if __name__ == "__main__":
    inspect_comments()
