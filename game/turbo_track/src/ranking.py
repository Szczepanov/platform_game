"""Race standings: finishers by time, everyone else by progress."""


def standings(karts, track):
    """Karts ordered first to last. Finishers by time (ties: further past the line).

    Everyone else is ranked by gates passed, then by distance driven along the lap.
    """
    done = sorted(
        (k for k in karts if k.finished), key=lambda k: (k.finish_time, -k.arc)
    )
    rest = sorted(
        (k for k in karts if not k.finished),
        key=lambda k: (-k.gates_done, -k.arc, k.index),
    )
    return done + rest


def laps_completed(kart, track, laps):
    """Whole laps done (0 until the start line has been crossed once)."""
    if kart.gates_done < 1:
        return 0
    return min(laps, (kart.gates_done - 1) // len(track.gates))


def result_rows(race):
    """(label, colour, finish time or None, progress text) in finishing order."""
    rows = []
    for kart in race.standings():
        laps = laps_completed(kart, race.track, race.laps)
        progress = "DNF  " + f"{laps}/{race.laps} laps"
        rows.append((kart.label, kart.color, kart.finish_time, progress))
    return rows
