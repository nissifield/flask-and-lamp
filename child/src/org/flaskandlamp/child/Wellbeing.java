package org.flaskandlamp.child;

import android.app.Activity;
import android.app.AlertDialog;
import android.app.AppOpsManager;
import android.app.admin.DeviceAdminReceiver;
import android.app.job.JobInfo;
import android.app.job.JobParameters;
import android.app.job.JobScheduler;
import android.app.job.JobService;
import android.app.usage.UsageEvents;
import android.app.usage.UsageEventsQuery;
import android.app.usage.UsageStatsManager;
import android.content.BroadcastReceiver;
import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.ApplicationInfo;
import android.content.pm.PackageManager;
import android.content.pm.ResolveInfo;
import android.os.Build;
import android.os.Handler;
import android.os.Looper;
import android.os.Process;
import android.provider.Settings;
import android.widget.Toast;

import java.time.Instant;
import java.time.LocalDate;
import java.time.ZoneId;
import java.util.ArrayList;
import java.util.Collections;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;
import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

/** Only the learner's locally chosen apps and aggregate daily totals leave this device. */
public final class Wellbeing {
    private static final int MAX_APPS = 60, JOB = 2813;
    private static final long INTERVAL = 15 * 60_000L;
    private Wellbeing() {}

    private static SharedPreferences prefs(Context ctx) {
        return ctx.getSharedPreferences("wellbeing", Context.MODE_PRIVATE);
    }

    private static boolean access(Context ctx) {
        try {
            return ctx.getSystemService(AppOpsManager.class).checkOpNoThrow(
                AppOpsManager.OPSTR_GET_USAGE_STATS, Process.myUid(), ctx.getPackageName())
                == AppOpsManager.MODE_ALLOWED;
        } catch (RuntimeException unavailable) {
            return false;
        }
    }

    static boolean sharing(Context ctx) {
        return prefs(ctx).getBoolean("share", false) && access(ctx);
    }

    static Set<String> selected(Context ctx) {
        return prefs(ctx).getStringSet("apps", Collections.emptySet());
    }

    // Query launcher activities only. Do not request QUERY_ALL_PACKAGES.
    private static Map<String, String> apps(Context ctx, Set<String> only) {
        Map<String, String> result = new LinkedHashMap<>();
        PackageManager pm = ctx.getPackageManager();
        Intent launcher = new Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_LAUNCHER);
        Set<String> candidates = AppSuspensions.confirmed(ctx);
        for (ResolveInfo entry : pm.queryIntentActivities(launcher, 0))
            candidates.add(entry.activityInfo.packageName);
        for (String id : candidates) {
            if ((only != null && !only.contains(id)) || id.length() > 180 ||
                    !id.matches("[A-Za-z][A-Za-z0-9_]*(?:[.][A-Za-z][A-Za-z0-9_]*)+")) continue;
            ApplicationInfo app;
            try {
                app = pm.getApplicationInfo(id, 0);
            } catch (PackageManager.NameNotFoundException removed) {
                continue;
            }
            if (id.startsWith("org.flaskandlamp.") || !app.enabled
                    || (app.flags & (ApplicationInfo.FLAG_SYSTEM | ApplicationInfo.FLAG_UPDATED_SYSTEM_APP)) != 0)
                continue;
            String name = app.loadLabel(pm).toString().replaceAll("[\\p{C}\\p{Z}\\s]+", " ").trim();
            if (name.isEmpty()) name = id;
            if (name.codePointCount(0, name.length()) > 48) name = name.substring(0, name.offsetByCodePoints(0, 48));
            result.put(id, name);
            if (only != null && result.size() == MAX_APPS) break;
        }
        return result;
    }

    private static UsageDay totals(Context ctx, Set<String> apps, long start, long now) {
        UsageStatsManager service = ctx.getSystemService(UsageStatsManager.class);
        // Look back for an uninterrupted session spanning midnight. Count only today's intervals.
        long from = start - 86_400_000L;
        UsageEvents events;
        if (Build.VERSION.SDK_INT >= 35) {
            events = service.queryEvents(new UsageEventsQuery.Builder(from, now).setEventTypes(
                UsageEvents.Event.SCREEN_INTERACTIVE, UsageEvents.Event.SCREEN_NON_INTERACTIVE,
                UsageEvents.Event.DEVICE_SHUTDOWN, UsageEvents.Event.DEVICE_STARTUP,
                UsageEvents.Event.ACTIVITY_RESUMED, UsageEvents.Event.ACTIVITY_PAUSED).build());
        } else {
            events = service.queryEvents(from, now);
        }
        if (events == null) return null;
        UsageDay day = new UsageDay(start, now, apps);
        UsageEvents.Event event = new UsageEvents.Event();
        while (events.getNextEvent(event)) {
            long at = event.getTimeStamp();
            switch (event.getEventType()) {
                case UsageEvents.Event.SCREEN_INTERACTIVE: day.screen(at, true); break;
                case UsageEvents.Event.SCREEN_NON_INTERACTIVE: day.screen(at, false); break;
                case UsageEvents.Event.DEVICE_SHUTDOWN:
                case UsageEvents.Event.DEVICE_STARTUP: day.reset(at); break;
                // Android 9 names these same event values MOVE_TO_FOREGROUND / BACKGROUND.
                case UsageEvents.Event.ACTIVITY_RESUMED: day.activity(at, event.getPackageName(), true); break;
                case UsageEvents.Event.ACTIVITY_PAUSED: day.activity(at, event.getPackageName(), false); break;
            }
        }
        return day;
    }

    static JSONObject report(Context ctx) {
        JSONObject result = new JSONObject();
        long now = System.currentTimeMillis();
        ZoneId zone = ZoneId.systemDefault();
        LocalDate date = Instant.ofEpochMilli(now).atZone(zone).toLocalDate();
        try {
            result.put("day", date.toString()).put("minutes", JSONObject.NULL)
                .put("apps", new JSONArray()).put("suspended", new JSONArray())
                .put("managed", AppSuspensions.managed(ctx));
            if (!sharing(ctx)) {
                AppSuspensions.release(ctx);
                return result;
            }
            AppSuspensions.expire(ctx);
            Set<String> chosen = selected(ctx);
            Map<String, String> names = apps(ctx, chosen);
            UsageDay day = totals(ctx, names.keySet(), date.atStartOfDay(zone).toInstant().toEpochMilli(), now);
            if (day == null || !sharing(ctx) || !chosen.equals(selected(ctx))) return result;
            JSONArray list = new JSONArray();
            for (Map.Entry<String, String> app : names.entrySet()) {
                list.put(new JSONObject().put("id", app.getKey()).put("label", app.getValue())
                    .put("minutes", day.minutes(app.getKey())));
            }
            Set<String> suspended = AppSuspensions.confirmed(ctx);
            suspended.retainAll(names.keySet());
            result.put("minutes", day.minutes(null)).put("apps", list).put("suspended", new JSONArray(suspended));
        } catch (JSONException | RuntimeException unavailable) {
            // Keep the classroom usable if Android cannot return usage data.
        }
        return result;
    }

    static void apply(Context ctx, JSONObject status) {
        Set<String> wanted = new HashSet<>();
        JSONArray blocked = status == null ? null : status.optJSONArray("blocked_apps");
        long now = System.currentTimeMillis() / 1000;
        if (blocked != null && blocked.length() <= MAX_APPS && sharing(ctx) && AppSuspensions.managed(ctx)
                && SuspensionPlan.current(now, status.optLong("now", 0))) {
            Set<String> chosen = selected(ctx);
            for (int i = 0; i < blocked.length(); i++) {
                String id = blocked.optString(i);
                if (chosen.contains(id)) wanted.add(id);
            }
            if (!wanted.isEmpty()) wanted.retainAll(apps(ctx, wanted).keySet());
        }
        AppSuspensions.update(ctx, wanted);
    }

    static void schedule(Context ctx) {
        JobScheduler jobs = ctx.getSystemService(JobScheduler.class);
        if (!sharing(ctx)) {
            jobs.cancel(JOB);
            AppSuspensions.release(ctx);
            return;
        }
        AppSuspensions.expire(ctx);
        if (jobs.getPendingJob(JOB) == null) {
            jobs.schedule(new JobInfo.Builder(JOB, new ComponentName(ctx, Update.class))
                .setRequiredNetworkType(JobInfo.NETWORK_TYPE_ANY)
                .setPeriodic(INTERVAL).setPersisted(true).build());
        }
    }

    public static final class Update extends JobService {
        private Thread worker;
        @Override public boolean onStartJob(JobParameters params) {
            worker = new Thread(() -> {
                try {
                    if (!sharing(this)) schedule(this);
                    else if (getSharedPreferences("child", MODE_PRIVATE).contains("data"))
                        ChildApi.post(this, "status");
                } catch (ChildRoutes.Unpaired denied) {
                    AppSuspensions.release(this);
                } catch (Exception offline) {
                    AppSuspensions.expire(this);
                } finally {
                    Thread done = Thread.currentThread();
                    new Handler(Looper.getMainLooper()).post(() -> {
                        if (worker == done) {
                            worker = null;
                            jobFinished(params, false);
                        }
                    });
                }
            }, "My Lamp daily totals");
            worker.start();
            return true;
        }
        @Override public boolean onStopJob(JobParameters params) {
            if (worker != null) worker.interrupt();
            worker = null;
            return false;
        }
    }

    public static final class Admin extends DeviceAdminReceiver {}

    public static final class Release extends BroadcastReceiver {
        @Override public void onReceive(Context ctx, Intent intent) {
            if (intent.getAction() != null) AppSuspensions.release(ctx);
            else AppSuspensions.expire(ctx);
        }
    }

    private static void open(Activity activity, String action) {
        try {
            activity.startActivity(new Intent(action));
        } catch (RuntimeException absent) {
            Toast.makeText(activity, "Open Android Settings on this device.", Toast.LENGTH_LONG).show();
        }
    }

    static String summary(Context ctx) {
        if (!prefs(ctx).getBoolean("share", false)) return "Screen time sharing is off.";
        if (!access(ctx)) return "Sharing is paused. Android Usage access is off. Your choices are saved.";
        int count = selected(ctx).size();
        if (count == 0) return "Sharing is on for total screen time only.";
        return "Sharing is on for total screen time and " + count + (count == 1 ? " selected app." : " selected apps.");
    }

    private static void choose(Activity activity, Runnable changed) {
        Map<String, String> names;
        try {
            names = apps(activity, null);
        } catch (RuntimeException unavailable) {
            Toast.makeText(activity, "Can’t check apps right now. Your choices haven’t changed.", Toast.LENGTH_LONG).show();
            return;
        }
        List<String> ids = new ArrayList<>(names.keySet());
        Collections.sort(ids, (a,b) -> names.get(a).compareToIgnoreCase(names.get(b)));
        Set<String> chosen = new HashSet<>(selected(activity));
        chosen.retainAll(ids);
        String[] labels = new String[ids.size()];
        boolean[] checked = new boolean[ids.size()];
        for (int i = 0; i < ids.size(); i++) {
            String id = ids.get(i);
            labels[i] = names.get(id) + "\n" + id;
            checked[i] = chosen.contains(id);
        }
        new AlertDialog.Builder(activity).setTitle("Screen time and up to 60 apps")
            .setMultiChoiceItems(labels, checked, (dialog, i, yes) -> {
                if (!yes) chosen.remove(ids.get(i));
                else if (chosen.size() < MAX_APPS) chosen.add(ids.get(i));
                else {
                    ((AlertDialog)dialog).getListView().setItemChecked(i, false);
                    Toast.makeText(activity, "Choose up to 60 apps.", Toast.LENGTH_SHORT).show();
                }
            })
            .setNegativeButton("Cancel", null)
            .setPositiveButton("Share totals", (dialog, which) -> {
                AppSuspensions.release(activity);
                prefs(activity).edit().putBoolean("share", true).putStringSet("apps", chosen).apply();
                schedule(activity);
                changed.run();
                if (!access(activity)) open(activity, Settings.ACTION_USAGE_ACCESS_SETTINGS);
            }).show();
    }

    static void settings(Activity activity, Runnable changed) {
        boolean enabled = prefs(activity).getBoolean("share", false);
        String state = summary(activity) + "\n\n" + AppSuspensions.description(activity) + "\n\n";
        String routes = activity.getString(R.string.tail_server).isEmpty()
            ? "over home Wi-Fi" : "over home Wi-Fi or Tailscale";
        AlertDialog.Builder prompt = new AlertDialog.Builder(activity).setTitle("Daily screen time")
            .setMessage(state + "With Usage access, My Lamp sends your parent today’s screen-on minutes and "
                + "the names, app IDs and foreground minutes of apps you choose, even when you use them for zero minutes. "
                + "It updates " + routes + " while open and about every 15 minutes in the background. "
                + "Android may delay updates. No browsing history is sent. Your family server keeps only "
                + "the latest summary until the next report or the end of the day. "
                + "Stop sharing here or revoke Usage access in Android Settings. "
                + "Your summary clears on the next sync.")
            .setPositiveButton("Choose apps", (dialog, which) -> choose(activity, changed))
            .setNeutralButton("Settings", (dialog, which) -> open(activity, Settings.ACTION_SETTINGS));
        if (enabled) prompt.setNegativeButton("Stop sharing", (dialog, which) -> {
            prefs(activity).edit().clear().apply();
            schedule(activity);
            changed.run();
            Toast.makeText(activity, "Sharing stopped. Your summary clears on the next sync.", Toast.LENGTH_LONG).show();
        });
        else prompt.setNegativeButton("Cancel", null);
        prompt.show();
    }
}
