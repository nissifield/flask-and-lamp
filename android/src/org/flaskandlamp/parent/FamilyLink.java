package org.flaskandlamp.parent;

/** Fixed, public destinations only. No account, child or planner inputs. */
enum FamilyLink {
    OPEN("Open Family Link", "https://families.google/familylink/"),
    INSTALL("Get it on Google Play", "https://play.google.com/store/apps/details?id=com.google.android.apps.kids.familylink"),
    WEBSITE("Family Link website", "https://families.google/familylink/"),
    SUPERVISE("Existing Google Account", "https://support.google.com/families/answer/9055704?hl=en"),
    CREATE("New child account guide", "https://support.google.com/families/answer/7103338?hl=en"),
    SUPPORT("Check device compatibility", "https://families.google/familylink/device-compatibility/");

    static final String APP = "com.google.android.apps.kids.familylink";
    static final String STORE = "com.android.vending";
    static final String OVERLAP = "Extra time here can lift a home internet pause. A Family Link lock or app limit can still apply. Check both if access stays blocked.";
    static final String UNAVAILABLE = "This phone couldn’t open the link. Try another browser or visit families.google/familylink/ later. Your local settings are unchanged.";
    static final String OFFLINE = "Internet access is unavailable. Try again when connected. The local guide and your saved settings are still here.";

    final String title, url;
    FamilyLink(String title, String url) {
        this.title = title;
        this.url = url;
    }

    interface Host {
        void confirm(Runnable proceed);
        boolean launch(String packageName, String url);
        boolean online();
        void explain(String message);
    }

    void choose(Host host) {
        host.confirm(() -> {
            // An installed app can launch without a working internet connection.
            if (this == OPEN && host.launch(APP, null)) return;
            if (!host.online()) {
                host.explain(OFFLINE);
                return;
            }
            if (this == INSTALL && host.launch(STORE, url)) return;
            if (!host.launch(null, url)) host.explain(UNAVAILABLE);
        });
    }
}
