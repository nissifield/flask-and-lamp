package org.flaskandlamp.child;

import java.util.HashMap;
import java.util.HashSet;
import java.util.Map;
import java.util.Set;

/** Millisecond intervals clipped to today. Overlapping foreground apps share screen time. */
final class UsageDay {
    private final long end;
    private long cursor, screen;
    private boolean interactive;
    private final Set<String> active = new HashSet<>();
    private final Map<String, Long> totals = new HashMap<>();

    UsageDay(long start, long now, Set<String> selected) {
        cursor = start;
        end = now;
        for (String id : selected) totals.put(id, 0L);
    }

    private void advance(long timestamp) {
        long stop = Math.min(end, timestamp);
        if (stop <= cursor) return;
        if (interactive) {
            long duration = stop - cursor;
            screen += duration;
            for (String id : active) totals.put(id, totals.get(id) + duration);
        }
        cursor = stop;
    }

    void screen(long timestamp, boolean on) {
        advance(timestamp);
        interactive = on;
    }

    void activity(long timestamp, String id, boolean resumed) {
        if (!totals.containsKey(id)) return;
        advance(timestamp);
        if (resumed) active.add(id);
        else active.remove(id);
    }

    void reset(long timestamp) {
        screen(timestamp, false);
        active.clear();
    }

    int minutes(String id) {
        advance(end);
        return (int)((id == null ? screen : totals.getOrDefault(id, 0L)) / 60000L);
    }
}
