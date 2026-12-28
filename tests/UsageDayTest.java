package org.flaskandlamp.child;

import java.util.HashSet;
import java.util.Set;

/** Pure Java checks for the daily totals and owner-only recovery logic. */
public final class UsageDayTest {
    static long minute(long n) { return n * 60000L; }

    static void check(boolean ok) {
        if (!ok) throw new AssertionError();
    }

    static void totals() {
        UsageDay day = new UsageDay(0, minute(120), Set.of("selected", "other"));
        day.screen(minute(-7), true);
        day.activity(minute(-6), "selected", true);
        day.activity(minute(2), "unshared", true);
        day.activity(minute(5), "other", true);
        day.screen(minute(10), false);
        day.screen(minute(40), true);
        day.activity(minute(45), "other", false);
        day.activity(minute(45), "selected", false);
        day.reset(minute(60));
        day.screen(minute(100), true);
        day.activity(minute(119), "selected", true);
        check(day.minutes(null) == 50);
        check(day.minutes("selected") == 16);
        check(day.minutes("other") == 10);
        check(day.minutes("unshared") == 0);
        UsageDay fallback = new UsageDay(0, minute(1500), Set.of());
        fallback.screen(0, true);
        check(fallback.minutes(null) == 1500);
        UsageDay idle = new UsageDay(0, minute(90), Set.of("one"));
        idle.activity(minute(10), "one", true);
        check(idle.minutes("one") == 0 && idle.minutes(null) == 0);
        UsageDay round = new UsageDay(0, 80000, Set.of("one"));
        round.screen(0, true);
        round.activity(100, "one", true);
        round.screen(31000, false);
        round.screen(50000, true);
        check(round.minutes("one") == 1 && round.minutes(null) == 1);
    }

    static final class Fake implements SuspensionPlan.Device {
        boolean owner, consent = true, releaseFails, writeFails, queryFails, replyLost;
        long deadline;
        Set<String> paused = new HashSet<>(Set.of("external")), saved = Set.of();
        public boolean owner() { return owner; }
        public boolean eligible(String id) { return consent && !id.equals("critical"); }
        public boolean suspended(String id) {
            if (queryFails) throw new IllegalStateException();
            return paused.contains(id);
        }
        public void save(Set<String> ids, long when) {
            if (writeFails) throw new IllegalStateException();
            saved = new HashSet<>(ids);
            deadline = when;
        }
        public Set<String> failed(Set<String> ids, boolean suspend) {
            check(owner && !ids.contains("external") && !ids.contains("critical"));
            check(saved.containsAll(ids) && deadline > 0);
            if (!suspend && releaseFails) return ids;
            if (suspend) {
                paused.addAll(ids);
                if (replyLost) throw new IllegalStateException();
                if (paused.remove("rejected")) return Set.of("rejected");
            } else paused.removeAll(ids);
            return Set.of();
        }
        void apply(Set<String> wanted, long now) { SuspensionPlan.update(this, saved, wanted, now); }
    }

    static void suspensions() {
        long now = 1_800_000_000L;
        check(SuspensionPlan.current(now, now - 2699));
        check(SuspensionPlan.current(now, now + 2699));
        for (long value : new long[]{0, -1, Long.MIN_VALUE, Long.MAX_VALUE, now - 2700, now + 2700})
            check(!SuspensionPlan.current(now, value));
        Fake device = new Fake();
        Set<String> all = Set.of("critical", "external", "game", "rejected");
        device.apply(all, 0);
        check(device.paused.equals(Set.of("external")) && device.saved.isEmpty());
        device.owner = true;
        device.apply(all, 0);
        check(device.saved.equals(Set.of("game")) && device.deadline == minute(45));
        check(device.paused.equals(Set.of("external", "game")));
        device.apply(Set.of("game"), minute(15));
        check(device.deadline == minute(60));
        device.releaseFails = true;
        device.apply(Set.of(), device.deadline);
        check(device.saved.equals(Set.of("game")) && device.deadline == minute(61));
        device.releaseFails = false;
        device.apply(Set.of(), device.deadline);
        check(device.saved.isEmpty() && device.deadline == 0);
        device.apply(all, minute(80));
        device.consent = false;
        device.apply(all, minute(81));
        check(device.paused.equals(Set.of("external")) && device.saved.isEmpty());
        device.consent = true;
        device.replyLost = true;
        try {
            device.apply(Set.of("game"), minute(82));
            throw new AssertionError();
        } catch (IllegalStateException expected) {
            check(device.saved.equals(Set.of("game")) && device.deadline == minute(83));
        }
        // Elapsed time starts again at boot. The first package query fails.
        device.queryFails = true;
        device.apply(Set.of(), 0);
        check(device.saved.equals(Set.of("game")) && device.deadline == minute(1));
        device.queryFails = device.replyLost = false;
        device.apply(Set.of(), device.deadline);
        check(device.saved.isEmpty() && device.paused.equals(Set.of("external")));
        device.writeFails = true;
        try {
            device.apply(all, minute(82));
            throw new AssertionError();
        } catch (IllegalStateException expected) {
            check(device.paused.equals(Set.of("external")));
        }
    }

    public static void main(String[] args) {
        totals();
        suspensions();
        System.out.println("Usage and managed app recovery checks passed");
    }
}
