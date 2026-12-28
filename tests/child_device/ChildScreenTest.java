package org.flaskandlamp.child;

import android.app.Activity;
import android.app.Instrumentation;
import android.content.Context;
import android.content.Intent;
import android.os.Bundle;
import android.os.SystemClock;
import android.view.View;
import android.view.ViewGroup;
import android.view.accessibility.AccessibilityNodeInfo;
import android.widget.TextView;
import java.io.IOException;
import java.util.Collections;
import org.json.JSONObject;

// The test APK omits the real transport and has no permissions.
final class ChildApi {
    static volatile String state = "ready";
    static volatile int requests;

    static JSONObject post(Context ctx, String action) throws Exception {
        if ("request".equals(action)) {
            requests++;
            state = "offline"; // Request accepted, reply lost.
        }
        String mode = state;
        if ("offline".equals(mode)) throw new IOException();
        if ("setup".equals(mode)) throw new ChildRoutes.Unpaired();
        boolean approved = mode.startsWith("approved");
        JSONObject status = new JSONObject().put("now", 1800000000L)
            .put("state", approved ? "available" : "paused").put("next", JSONObject.NULL)
            .put("request", "ready".equals(mode) ? "none" : approved ? "approved" : mode)
            .put("can_request", "ready".equals(mode)).put("daily", 60).put("remaining", 5);
        if ("pending".equals(mode)) status.put("request_seconds", 900).put("next", 1800001800L);
        if ("expiring".equals(mode)) {
            status.put("request", "pending").put("request_seconds", 1);
            state = "offline";
        }
        if ("legacy".equals(mode)) status.put("request", "pending");
        if (approved) status.put("request_seconds", "approved-soon".equals(mode) ? 3000 : 1800);
        if ("declined".equals(mode)) {
            status.put("request_seconds", 2);
            state = "ready";
        }
        return status;
    }
}

public final class ChildScreenTest extends Instrumentation {
    private Activity screen;

    @Override public void onCreate(Bundle args) {
        super.onCreate(args);
        start();
    }

    private static TextView find(View v, String text) {
        if (v.getVisibility() != View.VISIBLE) return null;
        if (v instanceof TextView && ((TextView)v).getText().toString().startsWith(text)) return (TextView)v;
        if (v instanceof ViewGroup) {
            ViewGroup group = (ViewGroup)v;
            for (int i = 0; i < group.getChildCount(); i++) {
                TextView found = find(group.getChildAt(i), text);
                if (found != null) return found;
            }
        }
        return null;
    }

    private boolean control(String text, boolean click) {
        boolean[] found = {false};
        runOnMainSync(() -> {
            TextView view = find(screen.getWindow().getDecorView(), text);
            found[0] = view != null && view.isEnabled() && (!click || view.performClick());
        });
        return found[0];
    }

    private void await(String text) {
        long end = SystemClock.elapsedRealtime() + 5000;
        do {
            if (control(text, false)) return;
            SystemClock.sleep(50);
        } while (SystemClock.elapsedRealtime() < end);
        throw new AssertionError("Missing " + text);
    }

    private void click(String text) {
        if (!control(text, true)) throw new AssertionError("Cannot activate " + text);
    }

    private void accessible(String text, boolean click) {
        for (int i = 0; i < 30; i++) {
            AccessibilityNodeInfo root = getUiAutomation().getRootInActiveWindow();
            if (root != null && root.getPackageName() != null && getTargetContext().getPackageName().contentEquals(root.getPackageName())) {
                for (AccessibilityNodeInfo node : root.findAccessibilityNodeInfosByText(text)) {
                    if (!click || (node.isEnabled() && node.performAction(AccessibilityNodeInfo.ACTION_CLICK))) return;
                }
            }
            SystemClock.sleep(80);
        }
        throw new AssertionError("Missing accessible control " + text);
    }

    private void launch() {
        Context ctx = getTargetContext();
        screen = startActivitySync(new Intent(ctx, MainActivity.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
        waitForIdleSync();
    }

    @Override public void onStart() {
        Bundle result = new Bundle();
        int code = Activity.RESULT_CANCELED;
        try {
            launch();
            await("Internet paused");
            accessible("Open classroom", false);
            await("Nearly there. 5 of 60");
            await("Screen time sharing is off");
            click("Ask for more time");
            await("We couldn’t check if your request arrived");
            click("Retry");
            await("We couldn’t check if your request arrived");
            await("Retry");
            ChildApi.state = "pending";
            click("Retry");
            await("Request expires in 15 min");
            await("Back in 30 min");
            if (control("Ask for more time", false)) throw new AssertionError("Duplicate button");
            ChildApi.state = "approved-soon";
            click("Refresh");
            await("Extra time starts in 20 min");
            ChildApi.state = "approved";
            click("Refresh");
            await("Extra time ends in 30 min");
            ChildApi.state = "declined";
            click("Refresh");
            await("Check whether you can ask again");
            await("Ask for more time"); // Expiry triggers a status check even with no scheduled change.
            if (ChildApi.requests != 1) throw new AssertionError("Request replayed");
            ChildApi.state = "legacy";
            click("Refresh");
            await("Request sent");
            if (control("Request expires", false)) throw new AssertionError("Invented legacy expiry");
            ChildApi.state = "expiring";
            click("Refresh");
            await("Request expires in a minute or less");
            await("Can’t check right now");
            if (control("Request sent", false) || control("Ask for more time", false))
                throw new AssertionError("Stale request");
            Activity main = screen;
            ActivityMonitor classroom = addMonitor(ClassroomActivity.class.getName(), null, false);
            click("Open classroom");
            screen = waitForMonitorWithTimeout(classroom, 5000);
            removeMonitor(classroom);
            if (screen == null) throw new AssertionError("Classroom missing");
            await("Check home Wi-Fi");
            click("Retry");
            await("Check home Wi-Fi");
            accessible("Close classroom and clear sign-in", true);
            screen = main;
            waitForIdleSync();
            await("Can’t check right now");
            ChildApi.state = "setup";
            await("Retry");
            click("Retry");
            await("Let’s get connected");
            if (control("Today’s screen time", false)) throw new AssertionError("Stale budget");
            runOnMainSync(() -> screen.finish());
            waitForIdleSync();
            getTargetContext().getSharedPreferences("wellbeing", Context.MODE_PRIVATE).edit()
                .putBoolean("share", true).putStringSet("apps", Collections.singleton("example.game")).commit();
            ChildApi.state = "ready";
            launch();
            await("Sharing is paused");
            click("Screen time settings");
            accessible("My Lamp can’t pause apps", false);
            accessible("Stop sharing", true);
            await("Screen time sharing is off");
            if (!Wellbeing.selected(screen).isEmpty()) throw new AssertionError("Selection retained");
            if (ChildApi.requests != 1) throw new AssertionError("Request replayed on restart");
            result.putString("child_checks", "passed");
            code = Activity.RESULT_OK;
        } catch (AssertionError error) {
            result.putString("child_checks", error.getMessage());
        } catch (Exception error) {
            result.putString("child_checks", error.getClass().getName());
        } finally {
            if (screen != null) runOnMainSync(() -> screen.finish());
            finish(code, result);
        }
    }
}
