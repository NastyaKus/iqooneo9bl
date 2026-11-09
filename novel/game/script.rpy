## Точка входа.

label start:
    $ quick_menu = True
    jump prologue

label after_load:
    $ camera_reset()
    return
