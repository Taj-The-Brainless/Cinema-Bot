# Cinema Bot

A Telegram bot that searches for movies and TV series information.
@Smart_Cinema_info_bot

## What it does

Search for movies by typing the title. The bot returns movie information, ratings, plot descriptions, posters, and streaming links.

## Commands

- /start - Start the bot
- /help - Show help message
- /history - Show your last 10 searches
- /stats - Show your search statistics (top movies, genres, decades)

To search for a movie, just type the title directly without any command.

## Technologies used

- Python 3.11
- aiogram 3.x - Telegram Bot API library
- aiohttp - Async HTTP requests
- TMDb API - Movie information database
- JustWatch - Streaming availability (web scraping)
- SQLite - Local database for history and stats

## How it works

1. User sends a movie title
2. Bot searches TMDb API for the movie ID
3. Fetches movie details (title, year, genre, rating, description, poster)
4. Scrapes JustWatch to find streaming links
5. Saves search to SQLite database
6. Sends movie info with poster to user

## Database

Two tables:
- movie_history - stores every search with timestamp
- movie_stats - aggregates search counts per user per movie per genre

Stats are calculated from the database queries.

## File structure

- film_bot.py - Main bot handlers and commands
- FilmInfo.py - Movie data class with API calls and database functions
- cinema_bot.db - SQLite database (created automatically)
- .env - Environment variables (BOT_TOKEN, TMDB_API_KEY)

## Setup

1. Install dependencies: pip install aiogram aiohttp python-dotenv
2. Get Telegram bot token from BotFather
3. Get TMDb API key from themoviedb.org
4. Add both to .env file
5. Run: python3 film_bot.py