# Days until Christmas Eve – made with Emkay Blocks (https://blocks.emkay.ai).
# The blocks are in blocks.json in the repository; open it in Emkay Blocks to change them.
from datetime import timedelta
from ovos_utils.time import now_local
from ovos_workshop.decorators import intent_handler
from ovos_workshop.skills import OVOSSkill


def _sound(skill, sound):
    """Play a sound from the little library, and wait while it sounds – on Emkay's synth (ovos-phal-plugin-midi)."""
    import time
    from ovos_bus_client.message import Message
    # (instrument, [(seconds after the start, note, length)])
    sounds = {
        "ding": (14, [(0, 84, 0.8)]),                                                  # tubular bell
        "fanfare": (56, [(0, 67, 0.15), (0.15, 72, 0.15), (0.3, 76, 0.15), (0.45, 79, 0.6)]),   # trumpet
        "oops": (57, [(0, 60, 0.25), (0.25, 56, 0.5)]),                                # trombone
        "level_up": (80, [(0, 72, 0.1), (0.1, 76, 0.1), (0.2, 79, 0.1), (0.3, 84, 0.3)]),     # square lead
        "magic": (8, [(0, 84, 0.1), (0.08, 88, 0.1), (0.16, 91, 0.1), (0.24, 96, 0.4)]),      # celesta
        "doorbell": (14, [(0, 76, 0.5), (0.5, 72, 0.8)]),
    }
    program, notes = sounds.get(sound, sounds["ding"])
    events = [["program", 0, 1, program]] + [["note", at, 1, note, 100, length] for at, note, length in notes]
    skill.bus.emit(Message("ovos.midi.events", {"source": skill.skill_id, "at": time.time() + 0.25, "events": events}))
    time.sleep(max(at + length for at, _, length in notes))


def _next_time(hour, minute):
    """The next time it is hour:minute, where Emkay is."""
    now = now_local()
    then = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
    return then if then > now else then + timedelta(days=1)


def _days_until(skill, day, month):
    """Days from today until the next day/month – 0 on the day itself."""
    from datetime import date
    today = date.today()
    then = date(today.year, int(month), int(day))
    if then < today:
        then = date(today.year + 1, int(month), int(day))
    return (then - today).days


def _show_text(skill, value):
    """Show a text or a number, big, on the screen."""
    skill.gui.show_text(str(value))


class DaysUntilChristmasEveSkill(OVOSSkill):
    def initialize(self):
        # the skill's variables: there between sentences while the skill runs
        self.days = None
        self.schedule_repeating_event(self._on_date, _next_time(8, 0), 24 * 60 * 60, name="_on_date")   # each day; it runs on the day

    @intent_handler("how_many_days_until_christmas.intent")
    def handle_how_many_days_until_christmas(self, message):
        self.days = _days_until(self, 24, 12)
        if self.days == 0:
            self.speak_dialog("say_2")
        else:
            self.speak_dialog("say_3", {"days": self.days})
            _show_text(self, self.days)

    def _on_date(self, message=None):
        if (now_local().day, now_local().month) != (24, 12):   # not the day
            return
        _sound(self, "fanfare")
        self.speak_dialog("say_1")
