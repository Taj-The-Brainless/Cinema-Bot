import os
from dotenv import load_dotenv
import asyncio
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from FilmInfo import filmInfo

load_dotenv()

bot = Bot(token=os.environ['BOT_TOKEN'])
dp = Dispatcher()


@dp.message(Command('start'))
async def cmd_start(message: types.Message):
    """Welcome message"""
    await message.reply(
        "*Welcome to Film Helper Bot!*\n\n"
        "Just send me a movie title and I'll find it for you!\n\n"
        "Try: `Venom` or `Inception`\n\n"
        "Use /help to see all commands.",
        parse_mode="Markdown"
    )


@dp.message(Command('help'))
async def cmd_help(message: types.Message):
    """Show help"""
    await message.reply(
        "🎬 *How to use:*\n\n"
        "*Search:* Just type a movie title\n"
        "*Commands:*\n"
        "/start - Welcome message\n"
        "/help - This help message\n"
        "/history - Your last 10 searches\n"
        "/stats - Your statistics\n\n"
        "*What you get:*\n"
        "- Movie info & ratings\n"
        "- Plot descriptions\n"
        "- Streaming links\n"
        "- Movie posters",
        parse_mode="Markdown"
    )


@dp.message(Command('history'))
async def cmd_history(message: types.Message):
    """Show search history"""
    history = filmInfo.get_user_history(message.from_user.id, limit=10)
    
    if not history:
        await message.reply("📭 No search history yet. Try searching for a movie!")
        return
    
    text = "*Your Search History*\n\n"
    for i, item in enumerate(history, 1):
        text += f"{i}. *{item['title']}* ({item['year']})\n"
        text += f"   ⭐ {item['rating']}/10 • {item['genre']}\n\n"
    
    await message.reply(text, parse_mode="Markdown")


@dp.message(Command('stats'))
async def cmd_stats(message: types.Message):
    """Show statistics"""
    user_id = message.from_user.id
    
    movies = filmInfo.get_top_searched_movies(user_id)
    genres = filmInfo.get_top_searched_genres(user_id)
    decades = filmInfo.get_top_searched_decades(user_id)
    
    if not movies:
        await message.reply("No statistics yet. Start searching for movies!")
        return
    
    text = "*Your Statistics*\n\n"
    
    text += "*Top Movies:*\n"
    for i, item in enumerate(movies, 1):
        text += f"{i}. {item['title']} ({item['count']}x)\n"
    text += "\n"
    

    if genres:
        text += "*Top Genres:*\n"
        for i, item in enumerate(genres, 1):
            text += f"{i}. {item['genre']} ({item['count']}x)\n"
        text += "\n"
    

    if decades:
        text += "*Top Decades:*\n"
        for i, item in enumerate(decades, 1):
            text += f"{i}. {item['decade']} ({item['count']}x)\n"
    
    await message.reply(text, parse_mode="Markdown")


@dp.message(F.text & ~F.text.startswith('/'))
async def search_movie(message: types.Message):
    """Search for a movie"""
    
    film = await filmInfo.create_from_title(message.text)
    
    if not film:
        await message.reply(f"Movie not found: *{message.text}*", parse_mode="Markdown")
        return
    
    # Save to database
    film.save_to_db(message.from_user.id)
    
    # Send response
    try:
        if film.poster_url:
            await message.answer_photo(
                photo=film.poster_url,
                caption=film.format_for_telegram(),
                parse_mode="Markdown"
            )
        else:
            await message.reply(film.format_for_telegram(), parse_mode="Markdown")
    except Exception as e:
        print(f"Error: {e}")
        await message.reply("Error sending movie info. Try again.")


async def main():
    """Start the bot"""
    filmInfo.init_database()
    print("Bot started!")
    await dp.start_polling(bot)


if __name__ == '__main__':
    asyncio.run(main())