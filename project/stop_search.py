# Provides a Swedish keyboard and local stop search functionality.
import lvgl as lv


# Swedish keyboard layout
keys = [
    "q", "w", "e", "r", "t", "y", "u", "i", "o", "p", "å", "\n",
    "a", "s", "d", "f", "g", "h", "j", "k", "l", "ö", "ä", "\n",
    "z", "x", "c", "v", "b", "n", "m", lv.SYMBOL.BACKSPACE, "\n",
    " ", None
]


# Relative width of each key
widths = [
    1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1,
    1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1,
    1, 1, 1, 1, 1, 1, 1, 2,
    1
]


# Creates a Swedish keyboard connected to the specified text input.
def create_keyboard(parent, text_box):
    keyboard = lv.keyboard(parent)

    keyboard.set_map(lv.keyboard.MODE.USER_1, keys, widths)
    keyboard.set_mode(lv.keyboard.MODE.USER_1)

    keyboard.set_textarea(text_box)

    return keyboard


# Searches for stops without distinguishing between uppercase and lowercase.
# Prioritizes names that start with the search text.
def search_stops(stops, text):
    text = text.lower()
    #text = text.replace("Å", "å").replace("Ä", "ä").replace("Ö", "ö")

    first_matches = []
    other_matches = []

    for stop in stops:
        name = stop["name"].lower()
        
        # Separate prefix matches from other matches
        if name.startswith(text):
            first_matches.append(stop)

        elif text in name:
            other_matches.append(stop)

    return first_matches + other_matches