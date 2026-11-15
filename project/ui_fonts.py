# Loads our fonts from the fonts/ folder. They include the Swedish letters
# å, ä and ö, which LVGL's built-in fonts do not have.
import lvgl as lv
import fs_driver


def load_fonts():
    # Let LVGL read files from the board's storage, using the drive letter "S".
    driver = lv.fs_drv_t()
    fs_driver.fs_register(driver, "S")
    small = lv.binfont_create("S:fonts/noto_20.bin")  # normal text, 20 px
    large = lv.binfont_create("S:fonts/noto_28.bin")  # titles, 28 px
    if small is None or large is None:
        raise RuntimeError("Upload the fonts folder together with main.py")
    # Symbols such as arrows are not in our fonts, so borrow them from LVGL's own.
    small.fallback = lv.font_montserrat_20
    large.fallback = lv.font_montserrat_28
    # The driver must be kept too, otherwise the fonts stop working.
    return driver, small, large
