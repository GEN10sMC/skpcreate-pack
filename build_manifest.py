"""
Инструмент для админа сервера: генерирует manifest.json для лаунчера SKPCreate.

Как этим пользоваться (весь процесс обновления сборки):
  1. Кладёшь/удаляешь/меняешь файлы модов и конфигов в папке pack/
     (структура внутри pack/ повторяет структуру папки .minecraft — то есть
     pack/mods/x.jar станет mods/x.jar у игрока, pack/config/y.toml -> config/y.toml).
  2. Открываешь pack_meta.json и, если нужно, поднимаешь "version"
     (например с "1.0.0" на "1.0.1") и/или "neoforge_version".
  3. Запускаешь:  python build_manifest.py
     Скрипт посчитает хэши всех файлов и создаст manifest.json в корне репозитория.
  4. Делаешь git add, git commit, git push в GitHub.
  5. Всё. У игроков при следующем запуске лаунчер сам увидит новую версию,
     скачает только изменившиеся файлы и удалит убранные моды.

Никакого сайта или панели администратора не нужно — весь "аплоад сборки"
это обычный git push.
"""

import hashlib
import json
import os

PACK_DIR = "pack"
META_FILE = "pack_meta.json"
OUTPUT_FILE = "manifest.json"

# Файлы/папки внутри pack/, которые НЕ нужно включать в сборку игроков
IGNORE_NAMES = {".gitkeep", ".DS_Store", "Thumbs.db"}


def sha1_of_file(path: str) -> str:
    h = hashlib.sha1()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def load_meta() -> dict:
    if not os.path.exists(META_FILE):
        raise SystemExit(
            f"Не найден {META_FILE}. Скопируй pack_meta.example.json в {META_FILE} и заполни его."
        )
    with open(META_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def build_raw_url(meta: dict, rel_path: str) -> str:
    # https://raw.githubusercontent.com/ORG/REPO/BRANCH/pack/<rel_path>
    rel_path = rel_path.replace(os.sep, "/")
    return (
        f"https://raw.githubusercontent.com/{meta['github_owner']}/"
        f"{meta['github_repo']}/{meta['github_branch']}/{PACK_DIR}/{rel_path}"
    )


def main():
    meta = load_meta()

    if not os.path.isdir(PACK_DIR):
        raise SystemExit(f"Не найдена папка {PACK_DIR}/ — создай её и положи туда файлы сборки.")

    files = []
    for root, _dirs, filenames in os.walk(PACK_DIR):
        for filename in filenames:
            if filename in IGNORE_NAMES:
                continue
            full_path = os.path.join(root, filename)
            rel_to_pack = os.path.relpath(full_path, PACK_DIR)

            files.append(
                {
                    "path": rel_to_pack.replace(os.sep, "/"),
                    "url": build_raw_url(meta, rel_to_pack),
                    "sha1": sha1_of_file(full_path),
                    "size": os.path.getsize(full_path),
                }
            )

    manifest = {
        "version": meta["version"],
        "minecraft_version": meta["minecraft_version"],
        "fabric_loader_version": meta["fabric_loader_version"],
        "changelog": meta.get("changelog", ""),
        "files": sorted(files, key=lambda f: f["path"]),
    }

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)

    print(f"Готово: {OUTPUT_FILE}")
    print(f"  Версия сборки: {manifest['version']}")
    print(f"  Minecraft: {manifest['minecraft_version']}, Fabric: {manifest['fabric_loader_version']}")
    print(f"  Файлов в сборке: {len(files)}")
    print()
    print("Дальше: git add -A && git commit -m \"update pack\" && git push")


if __name__ == "__main__":
    main()
