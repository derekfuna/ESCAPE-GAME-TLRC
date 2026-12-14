import random


def show_instructions():
    story = """
    =============================================================
                        THE LOUNGE ESCAPE
    =============================================================
    It is 2:00 PM in the TLRC Lounge. Your goal is to slip past the
    crowded tables, keep your anxiety below 100%, and reach EXT
    before 3:00 PM while building up the highest escape score.

    Pick up gear like GLS (glasses), GL+ (glasses+), CRD (card),
    TMB (tumbler), and CHD (chord) to uncover hidden tiles and
    boost your final winnings/score.
    """

    controls = """
    -------------------------------------------------------------
                           HOW TO PLAY
    -------------------------------------------------------------
    * Move: W (Up), A (Left), S (Down), D (Right)
      Chain moves with commas, e.g.: D, D, S, A
    * Special Moves:
      - [Q] Excuse : Lower anxiety by 15 (costs 1 move)
      - [E] Slow   : Careful step - no crowd anxiety gain (costs 2 moves)
    * Inventory Slots:
      - [1], [2], [3] : Use/activate the item in slot 1, 2, or 3
    * Legend:
      - ^ v < > : You (facing direction)
      - [=]     : Table (blocks movement)
      - PPL     : People nearby (+10% anxiety if adjacent/on tile)
      - GLS/GL+ : Glasses / Glasses+ (reveals hidden TMB / CHD)
      - CRD     : Card (use slot key to drop anxiety by 20% + pts)
      - EXT     : Escape exit
    -------------------------------------------------------------
    """
    print(story)
    print(controls)


def create_board():
    """Create a fixed 5x7 lounge grid with tables, items, people, and an exit."""
    rows, cols = 5, 7
    grid = [["floor" for _ in range(cols)] for _ in range(rows)]

    start_pos = (2, 0)
    exit_pos = (0, 6)
    grid[exit_pos[0]][exit_pos[1]] = "exit"

    table_spots = [
        (0, 2), (0, 4),
        (1, 1), (1, 5),
        (2, 3),
        (3, 1), (3, 4),
        (4, 2), (4, 5),
    ]
    for r, c in table_spots:
        if (r, c) not in (start_pos, exit_pos):
            grid[r][c] = "table"

    open_tiles = [
        (r, c)
        for r in range(rows)
        for c in range(cols)
        if grid[r][c] == "floor" and (r, c) != start_pos
    ]
    random.shuffle(open_tiles)

    special_tiles = [
        "glasses",
        "glasses+",
        "card",
        "tumbler",
        "chord",
        "people",
        "people",
        "people",
        "people",
    ]
    for tile_type in special_tiles:
        if open_tiles:
            r, c = open_tiles.pop()
            grid[r][c] = tile_type

    crowd_labels = {}
    for r in range(rows):
        for c in range(cols):
            if grid[r][c] == "people":
                crowd_labels[(r, c)] = "PPL"

    return grid, crowd_labels, start_pos, exit_pos


def sync_effects(items, curr_effects):
    curr_effects["see_tumbler"] = "glasses" in items or "glasses+" in items
    curr_effects["see_chord"] = "glasses+" in items
    curr_effects["1st_item"] = len(items) >= 1
    curr_effects["2nd_item"] = len(items) >= 2
    curr_effects["3rd_item"] = len(items) >= 3


def get_nearby_tiles(grid, coord):
    r, c = coord
    directions = [(-1, 0), (1, 0), (0, -1), (0, 1)]
    nearby = []
    for dr, dc in directions:
        nr, nc = r + dr, c + dc
        if 0 <= nr < len(grid) and 0 <= nc < len(grid[0]):
            nearby.append(grid[nr][nc])
    return nearby


def use_item_slot(slot_index, player_info, status_messages):
    items = player_info["items"]
    if slot_index >= len(items):
        status_messages.append(f"No item in slot [{slot_index + 1}].")
        return

    item = items[slot_index]
    if item == "card":
        player_info["anxiety"] = max(0, player_info["anxiety"] - 20)
        player_info["score"] += 30
        items.pop(slot_index)
        status_messages.append("Used Card! -20% anxiety, +30 pts.")
    elif item in ("glasses", "glasses+"):
        player_info["anxiety"] = max(0, player_info["anxiety"] - 5)
        player_info["score"] += 15
        status_messages.append(f"Adjusted {item}: -5% anxiety, +15 pts.")
    else:
        player_info["score"] += 10
        status_messages.append(f"Inspected {item} (+10 pts).")


def apply_step(step, player_info, grid, status_messages):
    location = player_info["location"]
    r, c = location["coordinate"]
    rows, cols = len(grid), len(grid[0])

    deltas = {
        "W": (-1, 0),
        "S": (1, 0),
        "A": (0, -1),
        "D": (0, 1),
    }

    if step in deltas:
        dr, dc = deltas[step]
        nr, nc = r + dr, c + dc
        player_info["moves"] += 1
        location["active_status"] = [step]

        if not (0 <= nr < rows and 0 <= nc < cols):
            player_info["anxiety"] += 5
            status_messages.append("Hit the wall! (+5% anxiety)")
            return

        target_tile = grid[nr][nc]
        if target_tile == "table":
            player_info["anxiety"] += 5
            status_messages.append("Table blocks the way! (+5% anxiety)")
            return

        location["coordinate"] = (nr, nc)
        location["current_tile"] = target_tile
        location["nearby_tiles"] = get_nearby_tiles(grid, (nr, nc))

        if target_tile in ("glasses", "glasses+", "card", "tumbler", "chord"):
            if len(player_info["items"]) < 3:
                player_info["items"].append(target_tile)
                player_info["score"] += 25
                grid[nr][nc] = "floor"
                status_messages.append(f"Collected {target_tile} (+25 pts)!")
            else:
                status_messages.append(f"Found {target_tile}, but slots [1-3] are full.")

        if target_tile == "people" or "people" in location["nearby_tiles"]:
            player_info["anxiety"] += 10
            status_messages.append("People nearby! Anxiety +10%.")

    elif step == "Q":
        player_info["moves"] += 1
        player_info["anxiety"] = max(0, player_info["anxiety"] - 15)
        location["active_status"] = ["EXCUSE"]
        status_messages.append("Made an excuse! Anxiety -15%.")

    elif step == "E":
        player_info["moves"] += 2
        location["active_status"] = ["SLOW"]
        status_messages.append("Moved slowly (+2 moves, no crowd anxiety).")

    elif step in ("1", "2", "3"):
        use_item_slot(int(step) - 1, player_info, status_messages)

    else:
        status_messages.append(f"Unknown command '{step}' ignored.")

    sync_effects(player_info["items"], player_info["curr_effects"])


def format_cell(r, c, grid, crowd_labels, player_info):
    coord = player_info["location"]["coordinate"]
    active = player_info["location"]["active_status"]
    sprites = player_info["player_sprites"]
    effects = player_info["curr_effects"]

    if (r, c) == coord:
        facing = "D"
        for act in reversed(active):
            if act in sprites:
                facing = act
                break
        return f" {sprites[facing]} "

    tile = grid[r][c]
    if tile == "table":
        return "[=]"
    if tile == "exit":
        return "EXT"
    if tile == "people":
        return f"{crowd_labels.get((r, c), 'PPL')[:3]:^3}"
    if tile == "glasses":
        return "GLS"
    if tile == "glasses+":
        return "GL+"
    if tile == "card":
        return "CRD"
    if tile == "tumbler":
        return "TMB" if effects.get("see_tumbler") else " . "
    if tile == "chord":
        return "CHD" if effects.get("see_chord") else " . "
    return " . "


def build_map_string(grid, crowd_labels, player_info):
    tumbler_vis = str(player_info["curr_effects"]["see_tumbler"])
    chord_vis = str(player_info["curr_effects"]["see_chord"])

    lounge_header = (
        f"    |  TLRC LOUNGE (Top-Right EXT = Exit)                       |\n"
        f"    |  +------+ +------+ +------+ +---+  see_tumbler: {tumbler_vis:<5}    |\n"
        f"    |  | =v=  | | =oo= | | =ooo | | o=|  see_chord:   {chord_vis:<5}    |\n"
        f"    |  +------+ +------+ +------+ +---+                             |"
    )

    board_lines = []
    for r in range(len(grid)):
        cells = " ".join(format_cell(r, c, grid, crowd_labels, player_info) for c in range(len(grid[0])))
        board_lines.append(f"    |  {cells}  |")

    return lounge_header + "\n" + "\n".join(board_lines)


def render_hud(player_info, status_messages):
    anxiety = max(0, min(100, player_info["anxiety"]))
    moves = player_info["moves"]
    items = player_info["items"]
    score = player_info["score"]

    anxiety_bar = "#" * (anxiety // 10) + "-" * (10 - anxiety // 10)
    anxiety_str = f"ANXIETY: [{anxiety_bar}] {anxiety}%"

    total_mins = int(moves * 0.5)
    hrs = total_mins // 60
    mins = total_mins % 60
    time_str = f"TIME: {2 + hrs}:{mins:02d} PM"

    items_display = ", ".join(f"[{i + 1}]{name}" for i, name in enumerate(items)) if items else "None"
    status_line = status_messages[-1][:50] if status_messages else "Ready."

    hud = f"""
    +-------------------------------------------------------------+
    | {anxiety_str:<38} {time_str:>19} |
    +-------------------------------------------------------------+
    | ITEMS: {items_display:<39} PTS: {score:<7} |
    +-------------------------------------------------------------+
{build_map_string(player_info["_grid"], player_info["_crowds"], player_info)}
    +-------------------------------------------------------------+
    | Status: {status_line:<50} |
    | Move: [W] Up [A] Left [S] Down [D] Right (comma ok)         |
    | [1] 1st Item [2] 2nd Item [3] 3rd Item [Q] Excuse [E] Slow  |
    +-------------------------------------------------------------+"""
    print(hud)


def show_end_screen(won, reason, player_info):
    anxiety = max(0, min(100, player_info["anxiety"]))
    moves = min(120, player_info["moves"])
    items = player_info["items"]

    escape_bonus = 200 if won else 0
    calm_bonus = (100 - anxiety) * 2 if won else 0
    speed_bonus = (120 - moves) * 2 if won else 0
    total_score = max(0, player_info["score"] + escape_bonus + calm_bonus + speed_bonus)

    if not won:
        rank = "F - Caught / Overwhelmed"
        reward = "No winnings - try using [Q] Excuse or [E] Slow."
    elif total_score >= 420:
        rank = "S - Smooth Escape Master"
        reward = "Winnings: Gold Lounge Pass + Full Points!"
    elif total_score >= 320:
        rank = "A - Clean Getaway"
        reward = "Winnings: Silver Lounge Pass!"
    else:
        rank = "B - Barely Made It"
        reward = "Winnings: Bronze Escape Badge!"

    print("\n" + "=" * 61)
    print("                    GAME OVER - SUMMARY")
    print("=" * 61)
    print(f" Outcome       : {'VICTORY!' if won else 'DEFEAT'}")
    print(f" Reason        : {reason}")
    print(f" Final Time    : {2 + (int(moves * 0.5) // 60)}:{int(moves * 0.5) % 60:02d} PM ({moves} moves)")
    print(f" Final Anxiety : {anxiety}%")
    print(f" Items Held    : {', '.join(items) if items else 'None'}")
    print("-" * 61)
    print(f" Base/Item Pts : {player_info['score']}")
    print(f" Escape Bonus  : +{escape_bonus}")
    print(f" Calm Bonus    : +{calm_bonus}")
    print(f" Speed Bonus   : +{speed_bonus}")
    print(f" TOTAL SCORE   : {total_score}")
    print(f" Rank          : {rank}")
    print(f" {reward}")
    print("=" * 61)


def play_session():
    grid, crowd_labels, start_pos, exit_pos = create_board()

    player_info = {
        "player_sprites": {"W": "^", "A": "<", "S": "v", "D": ">"},
        "anxiety": 10,
        "moves": 0,
        "score": 0,
        "items": [],
        "curr_effects": {
            "see_chord": False,
            "see_tumbler": False,
            "1st_item": False,
            "2nd_item": False,
            "3rd_item": False,
        },
        "location": {
            "coordinate": start_pos,
            "current_tile": "floor",
            "nearby_tiles": get_nearby_tiles(grid, start_pos),
            "active_status": ["D"],
        },
        "_grid": grid,
        "_crowds": crowd_labels,
    }

    status_messages = ["2:00 PM - Reach EXT before 3:00 PM and keep anxiety < 100%!"]

    while True:
        render_hud(player_info, status_messages)

        if player_info["location"]["coordinate"] == exit_pos:
            show_end_screen(True, "You reached the EXIT safely!", player_info)
            break
        if player_info["anxiety"] >= 100:
            show_end_screen(False, "Your anxiety hit 100%.", player_info)
            break
        if player_info["moves"] >= 120:
            show_end_screen(False, "The clock hit 3:00 PM.", player_info)
            break

        move_input = input("Move: ").strip()
        if not move_input:
            continue

        move_set = [m.strip().upper() for m in move_input.split(",") if m.strip()]
        for step in move_set:
            apply_step(step, player_info, grid, status_messages)
            if (
                player_info["location"]["coordinate"] == exit_pos
                or player_info["anxiety"] >= 100
                or player_info["moves"] >= 120
            ):
                break


def main():
    show_instructions()
    input("Press Enter to start...")

    while True:
        play_session()
        again = input("\nPlay again? (y/n): ").strip().lower()
        if again != "y":
            print("Thanks for playing!")
            break


if __name__ == "__main__":
    main()
