import re
import urllib.parse

import aiohttp


async def get_streaming_link_justwatch(title: str, year: int) -> str | None:

    query = f"{title} {year}"
    url = f"https://www.justwatch.com/us/search?q={urllib.parse.quote(query)}"
    
    headers = {'User-Agent': 'Mozilla/5.0'}
    
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(url, headers=headers, timeout=10) as response:
                html = await response.text()
        
        
        # Just find ANY URL that looks like a streaming link
        patterns = [
            r'"standardWebURL":"([^"]+)"',
            r'standardWebURL["\s:]+([^"]+)',
            r'https://www\.(netflix|hulu|disney|amazon|primevideo|max|apple)\.com/[^"\s]+',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, html)
            if match:
                url = match.group(1) if match.lastindex else match.group(0)
                # Unescape
                url = url.replace('\\/', '/').replace('\\u002F', '/')
                print(f"Found with pattern: {pattern}")
                return url
        
        print("No match found in JustWatch")
        return None
        
    except Exception as e:
        print(f"JustWatch error: {e}")
        return None

if __name__ == "__main__":
    import asyncio
    
    async def test():
        link = await get_streaming_link_justwatch("Magic in the Moonlight", 2014)
        print(f"Result: {link}\n")
    
    asyncio.run(test())