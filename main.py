from __future__ import annotations

import asyncio
from pathlib import Path

from aiohttp import ClientSession
from bs4 import BeautifulSoup
from html_to_markdown import convert_to_markdown
from loguru import logger

ALLOWED_ALPHABET = " qwertyuiopasdfghjklzxcvbnmйцукенгшщзфывапролджэячсмитьбюхъё"
BASE_URL = "https://habr.com/"
START = 954050


async def get_article(num: int) -> dict | None:
    link = f"ru/articles/{num}"
    logger.info(f"Download article by link: {link}")

    async with ClientSession(base_url=BASE_URL) as session:
        async with session.get(link) as response:
            logger.info(response.status)
            text = await response.text()

            soup = BeautifulSoup(text, "html.parser")

            title = soup.find("h1", attrs={"class": "tm-title tm-title_h1"})
            if not title:
                return None

            text = convert_to_markdown(soup.find("div", attrs={"class": "tm-layout__wrapper"}))

            views = soup.find("span", attrs={"class": "tm-icon-counter__value"})['title']
            time = soup.find(
                "span",
                attrs={"class": "tm-article-reading-time__label"},
            ).text
            data = soup.find(
                "span",
                attrs={"class": "tm-article-datetime-published"},
            ).text

            author = None
            a = soup.find("a", attrs={"class": "tm-user-info__username"})
            if a:
                author = a.text.replace('"', "").strip()

            difficulty = None
            a = soup.find("span", attrs={"class": "tm-article-complexity__label"})
            if a:
                difficulty = a.text

            return {
                "title": title.text,
                "text": text,
                "difficulty": difficulty,
                "views": views,
                "time": time,
                "data": data,
                "author": author,
            }


def save(a: dict) -> None:
    filename = "".join([i for i in a["title"] if i.lower() in ALLOWED_ALPHABET])

    with Path(f"articles/{filename}.md").open("w", encoding="UTF-8") as f:
        f.write(
            "---\n"
            f"{'tags: ' + a['difficulty'] if a['difficulty'] else ''}\n"
            f"views: {a['views']}\n"
            f"time: {a['time']}\n"
            f"data: {a['data']}\n"
            "---\n\n"
            f"{'автор: [[users/' + a['author'] + ']]\n\n' if a['author'] else ''}"
            f"{a['text'].replace('https://habr.ru/users/', 'users/')}",
        )


async def fetch(i: int) -> None:
    try:
        a = await get_article(i)
        if not a:
            logger.debug("[{}:{}] 404", i, START - i)
            return

        logger.success("[{}:{}] ok", i, START - i)
        save(a)

    except Exception as e:  # noqa: BLE001
        logger.error("[{}:{}] {}", i, START - i, e)
        await asyncio.sleep(15)


async def main() -> None:
    logger.add("obsa-habr.log")

    await fetch(START)

    # for i in range(START, 0, -2):
    #     await fetch(i)


if __name__ == "__main__":
    asyncio.run(main())
