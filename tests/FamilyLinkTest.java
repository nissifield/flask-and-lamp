package org.flaskandlamp.parent;

import java.util.ArrayList;
import java.util.List;

/** Exercise the guide with fictional Android handlers. No phone, accounts or network needed. */
public class FamilyLinkTest {
    static final String APP = "com.google.android.apps.kids.familylink";
    static final String STORE = "com.android.vending";
    static final String PLAY = "https://play.google.com/store/apps/details?id=" + APP;
    static final String WEB = "https://families.google/familylink/";

    static class Phone implements FamilyLink.Host {
        final List<String> events = new ArrayList<>();
        Runnable proceed;
        boolean connected = true, installed, play, browser = true;

        public void confirm(Runnable action) {
            if (proceed != null) throw new AssertionError("Repeated confirmation");
            proceed = action;
        }

        public boolean online() {
            events.add("check connection");
            return connected;
        }

        public boolean launch(String pkg, String url) {
            events.add(pkg + " " + url);
            if (pkg == null) return browser;
            if (APP.equals(pkg)) return installed;
            if (STORE.equals(pkg)) return play;
            throw new AssertionError("Unexpected package " + pkg);
        }

        public void explain(String message) { events.add(message); }

        void check(FamilyLink link, String... expected) {
            events.clear();
            proceed = null;
            link.choose(this);
            if (proceed == null || !events.isEmpty())
                throw new AssertionError("Actions before confirmation for " + link);
            // Stay here discards the continuation, including any network checks.
            if (expected.length > 0) proceed.run();
            if (!events.equals(List.of(expected))) throw new AssertionError(link + " " + events);
        }
    }

    public static void main(String[] args) {
        Phone phone = new Phone();
        for (FamilyLink link : FamilyLink.values()) phone.check(link);
        phone.check(FamilyLink.OPEN, APP + " null", "check connection", "null " + WEB);
        phone.check(FamilyLink.WEBSITE, "check connection", "null " + WEB);
        phone.check(FamilyLink.INSTALL, "check connection", STORE + " " + PLAY, "null " + PLAY);
        phone.check(FamilyLink.SUPERVISE, "check connection", "null https://support.google.com/families/answer/9055704?hl=en");
        phone.check(FamilyLink.CREATE, "check connection", "null https://support.google.com/families/answer/7103338?hl=en");
        phone.check(FamilyLink.SUPPORT, "check connection", "null " + WEB + "device-compatibility/");
        phone.play = true;
        phone.check(FamilyLink.INSTALL, "check connection", STORE + " " + PLAY);
        phone.browser = false;
        phone.check(FamilyLink.SUPERVISE, "check connection", "null https://support.google.com/families/answer/9055704?hl=en", FamilyLink.UNAVAILABLE);
        phone.check(FamilyLink.OPEN, APP + " null", "check connection", "null " + WEB, FamilyLink.UNAVAILABLE);
        phone.connected = false;
        phone.check(FamilyLink.OPEN, APP + " null", "check connection", FamilyLink.OFFLINE);
        for (FamilyLink link : FamilyLink.values()) {
            if (link != FamilyLink.OPEN) phone.check(link, "check connection", FamilyLink.OFFLINE);
        }
        phone.installed = true;
        phone.check(FamilyLink.OPEN, APP + " null");
        phone.connected = true;
        phone.check(FamilyLink.OPEN, APP + " null");
        if (!FamilyLink.OVERLAP.contains("Extra time") || !FamilyLink.OVERLAP.contains("Family Link")
                || !FamilyLink.OVERLAP.contains("can still apply"))
            throw new AssertionError("Explain overlapping restrictions before leaving the planner");
        System.out.println("Family Link consent, fixed destinations, offline and fallback checks passed.");
    }
}
