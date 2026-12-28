package org.flaskandlamp.child;

import android.app.AlarmManager;
import android.app.PendingIntent;
import android.app.admin.DevicePolicyManager;
import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.ApplicationInfo;
import android.content.pm.PackageInfo;
import android.content.pm.PackageManager;
import android.content.pm.ServiceInfo;
import android.os.SystemClock;
import android.provider.Settings;
import android.provider.Telephony;
import android.telecom.TelecomManager;

import java.util.Arrays;
import java.util.Collections;
import java.util.HashSet;
import java.util.List;
import java.util.Set;

/** Owner-only controls. Never adopt a suspension imposed by somebody else. */
final class AppSuspensions implements SuspensionPlan.Device {
    private final Context ctx;
    private AppSuspensions(Context ctx) { this.ctx = ctx; }

    private static ComponentName admin(Context ctx) {
        return new ComponentName(ctx, Wellbeing.Admin.class);
    }

    static boolean managed(Context ctx) {
        DevicePolicyManager policy = ctx.getSystemService(DevicePolicyManager.class);
        String self = ctx.getPackageName();
        return policy != null && (policy.isDeviceOwnerApp(self) || policy.isProfileOwnerApp(self))
            && policy.isAdminActive(admin(ctx));
    }

    // Only recovery metadata needs to be available before the first unlock after reboot.
    private static SharedPreferences ledger(Context ctx) {
        return ctx.createDeviceProtectedStorageContext().getSharedPreferences("release", Context.MODE_PRIVATE);
    }

    private static Set<String> owned(Context ctx) {
        return new HashSet<>(ledger(ctx).getStringSet("owned", Collections.emptySet()));
    }

    static synchronized Set<String> confirmed(Context ctx) {
        Set<String> result = new HashSet<>();
        if (!managed(ctx)) return result;
        for (String id : owned(ctx)) {
            try {
                if (ctx.getPackageManager().isPackageSuspended(id)) result.add(id);
            } catch (PackageManager.NameNotFoundException removed) {
                // Android removes suspensions with the package.
            }
        }
        return result;
    }

    static synchronized String description(Context ctx) {
        try {
            if (!managed(ctx)) {
                return "My Lamp can’t pause apps on this device. For app timers, open Android Settings and choose Digital Wellbeing and parental controls.";
            }
            int count = confirmed(ctx).size();
            return "On this managed device, your parent can pause selected apps and hide their notifications. "
                + (count == 0 ? "No My Lamp app pauses confirmed." :
                    "Android confirms " + count + (count == 1 ? " app pause." : " app pauses.")
                    + " Ask your parent to clear the limit, then refresh My Lamp.");
        } catch (RuntimeException unavailable) {
            return "Can’t check app pauses right now. Ask your parent for help if an app stays paused.";
        }
    }

    private static boolean safe(Context ctx, String id) {
        if (id.startsWith("org.flaskandlamp.") || id.equals(ctx.getPackageName())) return false;
        PackageManager pm = ctx.getPackageManager();
        try {
            PackageInfo info = pm.getPackageInfo(id, PackageManager.GET_SERVICES | PackageManager.GET_PERMISSIONS);
            if ((info.applicationInfo.flags &
                    (ApplicationInfo.FLAG_SYSTEM | ApplicationInfo.FLAG_UPDATED_SYSTEM_APP)) != 0) return false;
            if (info.services != null) for (ServiceInfo service : info.services) {
                String permission = service.permission;
                if (permission != null && permission.matches("android.permission.BIND_(INPUT_METHOD|VPN_SERVICE|"
                        + "ACCESSIBILITY_SERVICE|INCALL_SERVICE|TELECOM_CONNECTION_SERVICE|AUTOFILL_SERVICE)"))
                    return false;
            }
            if (info.requestedPermissions != null) for (String permission : info.requestedPermissions) {
                if (permission.matches("android.permission.(CALL_PHONE|SEND_SMS|READ_SMS|REQUEST_INSTALL_PACKAGES"
                        + "|SCHEDULE_EXACT_ALARM|USE_EXACT_ALARM)")) return false;
            }
            List<ComponentName> admins = ctx.getSystemService(DevicePolicyManager.class).getActiveAdmins();
            if (admins != null) for (ComponentName active : admins) {
                if (id.equals(active.getPackageName())) return false;
            }
            Intent home = new Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_HOME).setPackage(id);
            if (!pm.queryIntentActivities(home, 0).isEmpty()) return false;
            String keyboard = Settings.Secure.getString(ctx.getContentResolver(), Settings.Secure.DEFAULT_INPUT_METHOD);
            TelecomManager telecom = ctx.getSystemService(TelecomManager.class);
            return (keyboard == null || !keyboard.startsWith(id + "/"))
                && (telecom == null || !id.equals(telecom.getDefaultDialerPackage()))
                && !id.equals(Telephony.Sms.getDefaultSmsPackage(ctx));
        } catch (PackageManager.NameNotFoundException | RuntimeException unavailable) {
            return false;
        }
    }

    private static void alarm(Context ctx, long when) {
        AlarmManager alarms = ctx.getSystemService(AlarmManager.class);
        PendingIntent release = PendingIntent.getBroadcast(ctx, 0, new Intent(ctx, Wellbeing.Release.class),
            PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT);
        if (when == 0) alarms.cancel(release);
        else alarms.setAndAllowWhileIdle(AlarmManager.ELAPSED_REALTIME_WAKEUP, when, release);
    }

    static synchronized void expire(Context ctx) {
        long until = ledger(ctx).getLong("until", 0);
        if (until <= SystemClock.elapsedRealtime()) release(ctx);
        else alarm(ctx, until);
    }

    static void release(Context ctx) {
        update(ctx, Collections.emptySet());
    }

    static synchronized void update(Context ctx, Set<String> requested) {
        SuspensionPlan.update(new AppSuspensions(ctx), owned(ctx), requested, SystemClock.elapsedRealtime());
    }

    @Override public boolean owner() { return managed(ctx); }

    @Override public boolean eligible(String id) {
        return Wellbeing.sharing(ctx) && Wellbeing.selected(ctx).contains(id) && safe(ctx, id);
    }

    @Override public boolean suspended(String id) {
        try {
            return ctx.getPackageManager().isPackageSuspended(id);
        } catch (PackageManager.NameNotFoundException removed) {
            return false;
        }
    }

    @Override public Set<String> failed(Set<String> ids, boolean suspend) {
        DevicePolicyManager policy = ctx.getSystemService(DevicePolicyManager.class);
        try {
            return new HashSet<>(Arrays.asList(policy.setPackagesSuspended(
                admin(ctx), ids.toArray(new String[0]), suspend)));
        } catch (RuntimeException unavailable) {
            if (suspend) {
                // A lost reply can follow a successful suspension. Keep the pre-armed release.
                throw unavailable;
            }
            return ids;
        }
    }

    @Override public void save(Set<String> held, long deadline) {
        if (held.isEmpty()) {
            ledger(ctx).edit().clear().apply();
            alarm(ctx, 0);
            return;
        }
        alarm(ctx, deadline);
        if (!ledger(ctx).edit().putStringSet("owned", new HashSet<>(held)).putLong("until", deadline).commit())
            throw new IllegalStateException("Cannot save recovery state.");
    }
}
