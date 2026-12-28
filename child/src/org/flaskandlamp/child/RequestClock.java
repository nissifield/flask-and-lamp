package org.flaskandlamp.child;

/** Display only. A request deadline never grants time or sends another request. */
final class RequestClock {
    private static final long EXTRA = 30 * 60_000L;
    final long until;
    private final String state;

    RequestClock(String state, long seconds, long received) {
        this.state = state;
        long max = "pending".equals(state) ? 900 : "declined".equals(state) ? 300
                 : "approved".equals(state) ? 3600 : 0;
        until = seconds > 0 && seconds <= max ? received + seconds * 1000 : 0;
    }

    String text(long now) {
        long left = until - now;
        if (left <= 0) return "";
        String prefix;
        if ("pending".equals(state)) prefix = "Request expires in ";
        else if ("declined".equals(state)) prefix = "Check whether you can ask again in ";
        else if (left > EXTRA) {
            prefix = "Extra time starts in ";
            left -= EXTRA;
        } else prefix = "Extra time ends in ";
        return prefix + (left <= 60000 ? "a minute or less" : ((left - 1) / 60000 + 1) + " min") + ".";
    }
}
