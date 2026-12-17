# analytics.py
# Разбор выгрузки игры world_save.json: проверка, статистика, рейтинг, хранение файлов.

import json
import session

from config import SAVES_DIR, BACKUPS_DIR, WORLD_SIZE


def validate_save(text):
    # Проверяем содержимое файла. Возвращаем пару (данные, ошибка).
    # Если всё хорошо, ошибка равна None.
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        return None, "файл не является правильным JSON"

    try:
        world = data["world"]
        player = data["player"]
        inventory = player["inventory"]
        data["stats"]["built_blocks"]
    except (KeyError, TypeError):
        return None, "в файле нет нужных полей (world, player, inventory, stats)"

    if len(world) != WORLD_SIZE:
        return None, "мир должен быть размером 50x50"
    for line in world:
        if len(line) != WORLD_SIZE:
            return None, "мир должен быть размером 50x50"
        for block in line:
            if block not in (0, 1, 2):
                return None, "в мире могут быть только блоки 0, 1, 2"

    for name in ("wood", "stone"):
        count = inventory.get(name)
        if not isinstance(count, int) or count < 0:
            return None, "инвентарь должен содержать wood и stone (целые числа от 0)"
    return data, None


def save_player_file(user_id, text):
    # Сохраняем файл игрока. Старый файл перед заменой копируем в backups
    SAVES_DIR.mkdir(parents=True, exist_ok=True)
    BACKUPS_DIR.mkdir(parents=True, exist_ok=True)
    path = SAVES_DIR / (str(user_id) + ".json")
    if path.exists():
        backup = BACKUPS_DIR / (str(user_id) + ".json")
        backup.write_text(path.read_text(encoding="utf-8"), encoding="utf-8")
    path.write_text(text, encoding="utf-8")


def load_player_file(user_id):
    path = SAVES_DIR / (str(user_id) + ".json")
    if not path.exists():
        return None
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def load_all_saves():
    # Все загруженные сохранения: список пар (user_id, данные)
    result = []
    if not SAVES_DIR.exists():
        return result
    for path in SAVES_DIR.glob("*.json"):
        with open(path, "r", encoding="utf-8") as f:
            result.append((int(path.stem), json.load(f)))
    return result


def count_blocks(world, block):
    count = 0
    for line in world:
        count += line.count(block)
    return count


def stats_text(data):
    inv = data["player"]["inventory"]
    stats = data["stats"]
    lines = [
        "Статистика игрока " + str(data.get("player_name", "Игрок")),
        "Сохранено: " + str(data.get("saved_at", "?")),
        "",
        "Инвентарь: дерево {}, камень {}".format(inv["wood"], inv["stone"]),
        "Добыто блоков: {}".format(stats.get("mined", 0)),
        "Построено блоков: {}".format(stats["built_blocks"]),
        "",
        "В мире сейчас: дерево {}, камень {}".format(
            count_blocks(data["world"], 1), count_blocks(data["world"], 2)),
    ]
    return "\n".join(lines)


def top_text():
    # Рейтинг игроков по числу построенных блоков
    saves = load_all_saves()
    if not saves:
        return "Пока никто не загрузил сохранение."
    saves.sort(key=lambda item: item[1]["stats"]["built_blocks"], reverse=True)
    lines = ["Рейтинг по построенным блокам:"]
    sessions = session.load_sessions()
    place = 1
    for user_id, data in saves[:10]:
        name = sessions.get(str(user_id), {}).get("name") or data.get("player_name", "Игрок")
        lines.append("{}. {} - {}".format(place, name, data["stats"]["built_blocks"]))
        place += 1
    return "\n".join(lines)
