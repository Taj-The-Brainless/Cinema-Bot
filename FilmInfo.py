import os
import aiohttp
import sqlite3
from datetime import datetime
from dotenv import load_dotenv

import urllib.parse
import re

load_dotenv()


class filmInfo:
    
    DB_PATH = 'cinema_bot.db'
    
    def __init__(self, info_dict):
        """Initialize from a dict returned by get_film_info"""
        self.movie_id = info_dict['movie_id']
        self.title = info_dict['title']
        self.description = info_dict['description']
        self.year = info_dict['year']
        self.genre = info_dict['genre']
        self.rating = info_dict['rating']
        self.poster_url = info_dict.get('poster_url')
        self.streaming_link = None
        self.streaming_service = None
    
    @staticmethod
    def init_database():
        """Initialize the database with required tables"""
        conn = sqlite3.connect(filmInfo.DB_PATH)
        cursor = conn.cursor()
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS movie_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                movie_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                year TEXT,
                genre TEXT,
                rating REAL,
                searched_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS movie_stats (
                user_id INTEGER NOT NULL,
                movie_id INTEGER NOT NULL,
                genre TEXT NOT NULL,
                title TEXT NOT NULL,
                year TEXT,
                search_count INTEGER DEFAULT 1,
                last_searched TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (user_id, movie_id, genre)
            )
        ''')
        
        conn.commit()
        conn.close()
    
    @staticmethod
    async def create_from_title(title):
        """
        SIMPLIFIED: One method to create a complete filmInfo object from a title.
        Returns filmInfo object or None if not found.
        """

        movie_id = await filmInfo.get_film_id(title)
        if not movie_id:
            return None
        

        info = await filmInfo.get_film_info(movie_id)
        if not info:
            return None
        
        film = filmInfo(info)
        
  
        streaming_result = await film.get_streaming_link()
        
        if streaming_result:
            film.streaming_link = streaming_result
        
        return film
    
    @staticmethod
    async def get_film_id(title):
        """Search for a movie by title and return its TMDb ID"""
        api_key = os.environ.get('TMDB_API_KEY')
        if not api_key:
            return None
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    "https://api.themoviedb.org/3/search/movie",
                    params={'api_key': api_key, 'query': title}
                ) as response:
                    if response.status == 200:
                        data = await response.json()
                        results = data.get('results', [])
                        if results:
                            return results[0]['id']
            return None
        except:
            return None
    
    @staticmethod
    async def get_film_info(movie_id):
        """Fetch all movie information from TMDb"""
        api_key = os.environ.get('TMDB_API_KEY')
        if not api_key:
            return None
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    f"https://api.themoviedb.org/3/movie/{movie_id}",
                    params={'api_key': api_key}
                ) as response:
                    if response.status != 200:
                        return None
                    
                    data = await response.json()
                    
                    # Extract what we need
                    genres = data.get('genres', [])
                    genre = ', '.join([g['name'] for g in genres]) if genres else 'Unknown'
                    
                    year = data.get('release_date', '')[:4] if data.get('release_date') else 'Unknown'
                    
                    poster_path = data.get('poster_path')
                    poster_url = f"https://image.tmdb.org/t/p/w500{poster_path}" if poster_path else None
                    
                    return {
                        'movie_id': movie_id,
                        'title': data.get('title', 'Unknown'),
                        'description': data.get('overview', 'No description available'),
                        'year': year,
                        'genre': genre,
                        'rating': data.get('vote_average', 0),
                        'poster_url': poster_url
                    }
        except:
            return None
    
    async def get_streaming_link(self) -> str | None:
        """Get streaming link from JustWatch."""

        title = self.title
        year = self.year
        query = f"{title} {year}"
        url = f"https://www.justwatch.com/us/search?q={urllib.parse.quote(query)}"
        
        headers = {'User-Agent': 'Mozilla/5.0'}
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(url, headers=headers, timeout=10) as response:
                    html = await response.text()
            
            patterns = [
                r'"standardWebURL":"([^"]+)"',
                r'standardWebURL["\s:]+([^"]+)',
                r'https://www\.(netflix|hulu|disney|amazon|primevideo|max|apple)\.com/[^"\s]+',
            ]
            
            for pattern in patterns:
                match = re.search(pattern, html)
                if match:
                    url = match.group(1) if match.lastindex else match.group(0)

                    url = url.replace('\\/', '/').replace('\\u002F', '/')
                    print(f"Found with pattern: {pattern}")
                    return url
            
            print("No match found in JustWatch")
            return None
            
        except Exception as e:
            print(f"JustWatch error: {e}")
            return None
    
    def save_to_db(self, user_id):
        """Save this movie search to database"""
        conn = sqlite3.connect(self.DB_PATH)
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
                INSERT INTO movie_history (user_id, movie_id, title, year, genre, rating)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (user_id, self.movie_id, self.title, self.year, self.genre, self.rating))
            

            genres = [g.strip() for g in self.genre.split(',') if g.strip() != 'Unknown']
            if not genres:
                genres = ['Unknown']
            
            now = datetime.now()
            for genre in genres:
                cursor.execute('''
                    INSERT INTO movie_stats 
                    (user_id, movie_id, genre, title, year, search_count, last_searched)
                    VALUES (?, ?, ?, ?, ?, 1, ?)
                    ON CONFLICT(user_id, movie_id, genre) 
                    DO UPDATE SET search_count = search_count + 1, last_searched = ?
                ''', (user_id, self.movie_id, genre, self.title, self.year, now, now))
            
            conn.commit()
        except Exception as e:
            print(f"Database error: {e}")
        finally:
            conn.close()
    
    @staticmethod
    def get_user_history(user_id, limit=10):
        """Get user's search history"""
        conn = sqlite3.connect(filmInfo.DB_PATH)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT title, year, genre, rating, searched_at
            FROM movie_history
            WHERE user_id = ?
            ORDER BY searched_at DESC
            LIMIT ?
        ''', (user_id, limit))
        
        results = cursor.fetchall()
        conn.close()
        
        return [{'title': r[0], 'year': r[1], 'genre': r[2], 'rating': r[3], 'searched_at': r[4]} 
                for r in results]
    
    @staticmethod
    def get_top_searched_movies(user_id, limit=5):
        """Get top searched movies"""
        conn = sqlite3.connect(filmInfo.DB_PATH)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT title, MAX(search_count) as total
            FROM movie_stats
            WHERE user_id = ?
            GROUP BY movie_id, title
            ORDER BY total DESC
            LIMIT ?
        ''', (user_id, limit))
        
        results = cursor.fetchall()
        conn.close()
        
        return [{'title': r[0], 'count': r[1]} for r in results]
    
    @staticmethod
    def get_top_searched_genres(user_id, limit=5):
        """Get top searched genres"""
        conn = sqlite3.connect(filmInfo.DB_PATH)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT genre, SUM(search_count) as total
            FROM movie_stats
            WHERE user_id = ? AND genre != 'Unknown'
            GROUP BY genre
            ORDER BY total DESC
            LIMIT ?
        ''', (user_id, limit))
        
        results = cursor.fetchall()
        conn.close()
        
        return [{'genre': r[0], 'count': r[1]} for r in results]
    
    @staticmethod
    def get_top_searched_decades(user_id, limit=5):
        """Get top searched decades"""
        conn = sqlite3.connect(filmInfo.DB_PATH)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT (CAST(year AS INTEGER) / 10) * 10 as decade, MAX(search_count) as total
            FROM movie_stats
            WHERE user_id = ? AND year != 'Unknown'
            GROUP BY decade
            ORDER BY total DESC
            LIMIT ?
        ''', (user_id, limit))
        
        results = cursor.fetchall()
        conn.close()
        
        return [{'decade': f"{r[0]}s", 'count': r[1]} for r in results if r[0]]
    
    def format_for_telegram(self):
        """Format movie info for Telegram message"""
        text = f"*{self.title}* ({self.year})\n\n"
        text += f"{self.description[:200]}{'...' if len(self.description) > 200 else ''}\n\n"
        text += f"*Genre:* {self.genre}\n"
        text += f"*Rating:* {self.rating}/10\n"
        
        if self.streaming_link:
            text += f"\n[Watch on {self.streaming_link}]"
        else:
            text += f"\n[No streaming link found]"
        
        return text
    
    def __str__(self):
        return self.format_for_telegram()