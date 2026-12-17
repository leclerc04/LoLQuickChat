from core.platform import foreground_game

GRAVE_KEYS = ("`", "~", "～", "·")
GRAVE = 0x29
ESCAPE = 0x01
# Physical top-row keys 1..9, also when Shift is held.
NUMBER_KEYS = range(0x02, 0x0B)


class HoldShortcut:
    """Handle physical key transitions before Tk processes queued UI actions."""

    def __init__(self, triggers, process_name, show, select, hide):
        self.triggers = triggers
        self.process_name = process_name
        self.show = show
        self.select = select
        self.hide = hide
        self.held = set()
        self.pressed = set()
        self.blocked = set()
        self.active = False
        self.game = None

    def __call__(self, event):
        code = event.scan_code
        down = event.event_type == "down"
        if code in self.triggers:
            if down:
                if not self.held:
                    self.game = foreground_game(self.process_name)
                    self.active = True
                    self.show(self.game)
                self.held.add(code)
                # Do not disable normal modifier keys or typing outside the game.
                return not (self.game and code == GRAVE)
            self.held.discard(code)
            if not self.held and self.active:
                self.active = False
                self.hide()
            return not (self.game and code == GRAVE)

        if code not in NUMBER_KEYS and code != ESCAPE:
            return True
        if not down:
            self.pressed.discard(code)
            # Match key-up to its down even if the trigger was released first.
            blocked = code in self.blocked
            self.blocked.discard(code)
            return not blocked
        if code in self.pressed:
            return code not in self.blocked
        self.pressed.add(code)
        if not self.active:
            return True

        if code == ESCAPE:
            self.active = False
            self.hide()
        elif self.game:
            self.select(code - NUMBER_KEYS.start)
        if self.game:
            self.blocked.add(code)
            return False
        return True
