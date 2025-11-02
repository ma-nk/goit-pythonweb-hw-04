import os
import argparse
import asyncio
import aioshutil
import logging
from aiopath import AsyncPath
from shutil import SameFileError

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

parser = argparse.ArgumentParser(description="Асинхронне сортування файлів за розширеннями.")
parser.add_argument("--source", type=str, default="source", help="Вихідна папка з файлами.")
parser.add_argument("--output", type=str, default="dist", help="Папка для відсортованих файлів.")

args = parser.parse_args()

source_folder = AsyncPath(args.source)
output_folder = AsyncPath(args.output)


async def copy_file(file_path: AsyncPath, output_path: AsyncPath):
    """
    Асинхронно копіюємо файл у папку, названу за його розширенням
    """
    extension = file_path.suffix[1:]  # Отримати розширення без крапки
    if not extension:
        extension = "no_extension"

    target_dir = output_path / extension
    destination_file = target_dir / file_path.name
    try:
        await target_dir.mkdir(exist_ok=True, parents=True)
        await aioshutil.copyfile(file_path, destination_file)

        logging.info(f"Скопійовано {file_path} до {target_dir}")
    except SameFileError:
        logging.warning(f"Файл {file_path} вже існує у {target_dir}. Пропускаємо.")
    except OSError as e:
        logging.error(f"Помилка при копіюванні файлу {file_path}: {e}")
    except Exception as e:
        logging.error(f"Невідома помилка при роботі з файлом {file_path}: {e}")


async def read_folder(current_path: AsyncPath, output_path: AsyncPath):
    """
    Рекурсивно читаємо вміст папки та запускаємо копіювання файлів
    """
    tasks = []
    try:
        async for item in current_path.iterdir():
            if await item.is_dir():
                # Якщо це папка, рекурсивно викликаємо для неї read_folder
                tasks.append(read_folder(item, output_path))
            elif await item.is_file():
                # Якщо це файл, створюємо завдання на копіювання
                tasks.append(copy_file(item, output_path))
    except OSError as e:
        logging.error(f"Помилка читання папки {current_path}: {e}")

    if tasks:
        await asyncio.gather(*tasks)


async def main():
    """
    Головна асинхронна функція.
    """
    try:
        await output_folder.mkdir(exist_ok=True, parents=True)
        logging.info(f"Початок сортування з {source_folder} до {output_folder}")
        await read_folder(source_folder, output_folder)
        logging.info("Сортування завершено.")
    except Exception as e:
        logging.error(f"Сталася критична помилка: {e}")


if __name__ == "__main__":
    # Створимо тестові папки
    if not os.path.exists("source"):
        os.makedirs("source/images")
        os.makedirs("source/documents")
        with open("source/images/photo.jpg", "w") as f: f.write("dummy content")
        with open("source/documents/report.docx", "w") as f: f.write("dummy content")
        with open("source/some_video.mkv", "w") as f: f.write("dummy content")
        with open("source/archive.zip", "w") as f: f.write("dummy content")
        with open("source/unknown", "w") as f: f.write("dummy content")

    asyncio.run(main())
