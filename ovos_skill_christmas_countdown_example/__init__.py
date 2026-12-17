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


def _face_expression(skill, name, seconds):
    """An expression on Emkay's face for a moment – happy, laughing, a wink … (ovos.face.expression). Inside *Emkay does these expressions* it is one of the steps."""
    from ovos_bus_client.message import Message
    step = {"name": name, "seconds": max(0.3, min(30.0, float(seconds or 2)))}
    building = getattr(skill, "_face_steps_building", None)
    if building is not None:
        building.append(step)
    else:
        skill.bus.emit(Message("ovos.face.expression", step))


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


def _page_add(skill, node):
    """Put a part on the page being made – or, outside *show a page*, show it on a page of its own."""
    stack = getattr(skill, "_page_stack", None)
    if stack:
        stack[-1].append(node)
    else:
        _page_show(skill, [node])


def _page_begin(skill):
    """Start a page (or a row on it): the parts after this go on it."""
    if getattr(skill, "_page_stack", None) is None:
        skill._page_stack = []
    skill._page_stack.append([])


def _page_end(skill):
    """The parts put on the page (or the row) since _page_begin."""
    stack = getattr(skill, "_page_stack", None)
    return stack.pop() if stack else []


def _page_show(skill, nodes):
    """Show a page made of blocks on the screen (ovos-page/1, as SYSTEM_page). A tap on one of its buttons is as if its words were said."""
    import time
    from ovos_bus_client.message import Message

    def tidy(parts):
        out = []
        for n in parts:
            if n.get("type") == "row":
                n = {**n, "children": tidy(n.get("children") or [])}
            if n.get("type") == "button":
                if out and out[-1].get("type") == "buttons":
                    out[-1]["children"].append(n)
                    continue
                n = {"type": "buttons", "children": [n]}
            out.append(n)
        return out

    flat = []
    for n in nodes:
        flat += (n.get("children") or []) if n.get("type") == "row" else [n]
    skill.gui["page"] = {"format": "ovos-page/1", "align": "top", "children": tidy(nodes)}
    # for a screen that doesn't know pages: the heading and the texts
    skill.gui["title"] = next((n["text"] for n in flat if n.get("type") == "heading"), "")
    skill.gui["text"] = "\n".join(n["text"] for n in flat if n.get("type") in ("text", "big", "markdown"))
    if not getattr(skill, "_page_taps", None):
        skill._page_taps = {"words": "", "at": 0.0}

        def tapped(message):
            if message.msg_type == "gui.interaction":
                if message.data.get("namespace") != skill.skill_id or message.data.get("event") != "say":
                    return
                data = message.data.get("data") or {}
            else:
                data = message.data or {}
            words = str(data.get("utterance") or "").strip()
            last = skill._page_taps
            # the same tap can come both ways (ovos-gui and GUI-1): once is enough
            if not words or (words == last["words"] and time.monotonic() - last["at"] < 1.5):
                return
            last["words"], last["at"] = words, time.monotonic()
            skill.bus.emit(Message("recognizer_loop:utterance", {"utterances": [words], "lang": skill.lang}))

        skill.add_event(f"{skill.skill_id}.say", tapped)
        skill.add_event("gui.interaction", tapped)
    skill.gui.show_page("SYSTEM_page")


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
            _face_expression(self, "loving", 3)
        else:
            self.speak_dialog("say_3", {"days": self.days})
            _page_begin(self)
            try:
                _page_add(self, {"type": "heading", "text": self.load_lang(lang=self.lang).render_dialog("page_1", None)})
                _page_add(self, {"type": "big", "text": self.load_lang(lang=self.lang).render_dialog("page_2", {"days": self.days})})
            finally:
                _page_parts = _page_end(self)
            _page_show(self, _page_parts)

    def _on_date(self, message=None):
        if (now_local().day, now_local().month) != (24, 12):   # not the day
            return
        _sound(self, "fanfare")
        _face_expression(self, "singing", 4)
        self.speak_dialog("say_1")
