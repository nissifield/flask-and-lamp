package org.flaskandlamp.child;

import android.app.Activity;
import android.app.Instrumentation;
import android.content.ContentProvider;
import android.content.ContentValues;
import android.content.Context;
import android.content.IntentFilter;
import android.database.Cursor;
import android.net.Uri;
import android.os.ParcelFileDescriptor;
import android.provider.DocumentsContract;
import android.content.Intent;
import android.os.Bundle;
import android.os.SystemClock;
import android.view.View;
import android.view.ViewGroup;
import android.view.accessibility.AccessibilityNodeInfo;
import android.widget.CheckBox;
import android.widget.TextView;
import java.io.FileNotFoundException;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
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
    private String sample;

    /** In-memory fictional SAF result. No files, permissions or external picker. */
    public static final class DayFiles extends ContentProvider {
        static volatile ParcelFileDescriptor.AutoCloseOutputStream delayed;
        static volatile Thread reader;

        @Override public boolean onCreate() { return true; }
        @Override public String getType(Uri uri) { return "application/json"; }
        @Override public Cursor query(Uri u, String[] p, String s, String[] a, String order) { return null; }
        @Override public Uri insert(Uri u, ContentValues v) { throw new UnsupportedOperationException(); }
        @Override public int update(Uri u, ContentValues v, String s, String[] a) { throw new UnsupportedOperationException(); }
        @Override public int delete(Uri u, String s, String[] a) { throw new UnsupportedOperationException(); }
        @Override public ParcelFileDescriptor openFile(Uri uri, String mode) throws FileNotFoundException {
            String json = "{\"schema\":\"my-lamp-day-1\",\"day\":\"2028-03-07\"," +
                "\"tasks\":[{\"title\":\"Sketch a bridge\",\"minutes\":10},{\"title\":\"Try folding\",\"minutes\":5}]," +
                "\"assessment\":\"Show a fair test\",\"feedback\":\"Careful measuring!\"}";
            if (uri.getPath().equals("/bad")) json = "{\"name\":\"Private name\"}";
            if (uri.getPath().equals("/missing")) throw new FileNotFoundException();
            try {
                ParcelFileDescriptor[] pipe = ParcelFileDescriptor.createPipe();
                if (uri.getPath().equals("/slow")) {
                    // Withhold EOF until the activity has been covered and resumed.
                    reader = Thread.currentThread();
                    delayed = new ParcelFileDescriptor.AutoCloseOutputStream(pipe[1]);
                    delayed.write(json.getBytes(StandardCharsets.UTF_8));
                    return pipe[0];
                }
                try (ParcelFileDescriptor.AutoCloseOutputStream out = new ParcelFileDescriptor.AutoCloseOutputStream(pipe[1])) {
                    out.write(json.getBytes(StandardCharsets.UTF_8));
                }
                return pipe[0];
            } catch (IOException e) { throw new FileNotFoundException(); }
        }
    }

    public static final class Cover extends Activity {}


    @Override public void onCreate(Bundle args) {
        super.onCreate(args);
        sample = args.getString("sample");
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
            if (view == null || !view.isEnabled()) return;
            if (click && view instanceof CheckBox) {
                // CompoundButton toggles before delegating to View.performClick().
                // With only a checked-change listener the latter can return false.
                CheckBox task = (CheckBox)view;
                boolean before = task.isChecked();
                task.performClick();
                found[0] = task.isChecked() != before;
            } else {
                found[0] = !click || view.performClick();
            }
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

    private void pickDay(String name) throws Exception {
        IntentFilter filter = new IntentFilter(Intent.ACTION_OPEN_DOCUMENT);
        filter.addCategory(Intent.CATEGORY_OPENABLE);
        filter.addDataType("*/*");
        Intent data = new Intent().setData(Uri.parse("content://org.flaskandlamp.test.childscreen.files/" + name));
        boolean cancel = name.equals("cancel");
        ActivityMonitor picker = addMonitor(filter, new ActivityResult(
            cancel ? Activity.RESULT_CANCELED : Activity.RESULT_OK, cancel ? null : data), true);
        try {
            click("Choose my day");
            waitForIdleSync();
            if (picker.getHits() != 1) throw new AssertionError("Missing day picker");
        } finally {
            removeMonitor(picker);
        }
    }

    // Opt-in only. Start in our own test folder and click only our random file
    // in Android Files. Never log filenames or interact with unrelated windows.
    private void openLocalFile() {
        if (!sample.matches("Lamp[0-9a-f]{10}")) throw new AssertionError("Invalid sample ID");
        ActivityMonitor initialFolder = new ActivityMonitor() {
            @Override public ActivityResult onStartActivity(Intent intent) {
                if (Intent.ACTION_OPEN_DOCUMENT.equals(intent.getAction())
                        && intent.getBooleanExtra(Intent.EXTRA_LOCAL_ONLY, false)) {
                    intent.putExtra(DocumentsContract.EXTRA_INITIAL_URI, DocumentsContract.buildDocumentUri(
                        "com.android.externalstorage.documents", "primary:Download/" + sample));
                }
                return null;
            }
        };
        addMonitor(initialFolder);
        try {
            click("Choose my day");
        } finally {
            removeMonitor(initialFolder);
        }
        String filename = sample + ".json";
        String status = "picker not visible";
        long end = SystemClock.elapsedRealtime() + 8000;
        while (SystemClock.elapsedRealtime() < end) {
            AccessibilityNodeInfo root = getUiAutomation().getRootInActiveWindow();
            if (root != null && ("com.google.android.documentsui".equals(root.getPackageName())
                    || "com.android.documentsui".equals(root.getPackageName()))) {
                status = "folder missing";
                for (AccessibilityNodeInfo file : root.findAccessibilityNodeInfosByText(sample)) {
                    status = "filename missing";
                    if (!filename.equals(String.valueOf(file.getText()))) continue;
                    status = "file not clickable";
                    while (file != null && !file.isClickable()) file = file.getParent();
                    if (file != null && file.isEnabled() && file.performAction(AccessibilityNodeInfo.ACTION_CLICK)) {
                        await("Sample file opened");
                        await("0 of 1 done");
                        if (control("Sketch a bridge", false) || control("Careful measuring!", false))
                            throw new AssertionError("Previous learner visible");
                        click("Check the paper list");
                        await("All done!");
                        return;
                    }
                }
            }
            SystemClock.sleep(100);
        }
        throw new AssertionError("Could not select the temporary file in Android Files: " + status);
    }

    private void checkDayAccess(boolean checked) {
        boolean[] ok = {false};
        runOnMainSync(() -> {
            View root = screen.getWindow().getDecorView();
            TextView first = find(root, "Sketch a bridge");
            AccessibilityNodeInfo task = first.createAccessibilityNodeInfo();
            AccessibilityNodeInfo second = find(root, "Try folding").createAccessibilityNodeInfo();
            AccessibilityNodeInfo progress = find(root, checked ? "1 of 2" : "0 of 2").createAccessibilityNodeInfo();
            ok[0] = find(root, "My tasks").createAccessibilityNodeInfo().isHeading()
                && task.isCheckable() && task.isChecked() == checked && task.isClickable()
                && String.valueOf(task.getContentDescription()).endsWith("Task 1 of 2")
                && String.valueOf(second.getContentDescription()).endsWith("Task 2 of 2")
                && first.getMinHeight() >= 48 * first.getResources().getDisplayMetrics().density
                && progress.getLiveRegion() == View.ACCESSIBILITY_LIVE_REGION_POLITE;
        });
        if (!ok[0]) throw new AssertionError("Missing task position, state, heading, target size or progress");
    }

    private void lateDay() throws Exception {
        pickDay("slow");
        await("Opening your day");
        long end = SystemClock.elapsedRealtime() + 5000;
        while (DayFiles.delayed == null && SystemClock.elapsedRealtime() < end) SystemClock.sleep(30);
        if (DayFiles.delayed == null) throw new AssertionError("Delayed file never opened");
        try {
            Activity cover = startActivitySync(new Intent(getTargetContext(), Cover.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
            waitForIdleSync();
            runOnMainSync(cover::finish);
            waitForIdleSync();
            await("Choose my day");
        } finally {
            DayFiles.delayed.close();
        }
        DayFiles.reader.join(5000);
        if (DayFiles.reader.isAlive()) throw new AssertionError("Late reader did not finish");
        waitForIdleSync();
        if (control("Sketch a bridge", false) || control("Careful measuring!", false)
                || !control("Choose my day", false) || control("That file didn’t open", false))
            throw new AssertionError("Late provider changed a cleared screen");
    }

    private void learningDay() throws Exception {
        Activity main = screen;
        ActivityMonitor today = addMonitor(TodayActivity.class.getName(), null, false);
        click("Today’s learning");
        screen = waitForMonitorWithTimeout(today, 5000);
        removeMonitor(today);
        if (screen == null) throw new AssertionError("Missing learning day");
        await("Choose my day");
        pickDay("cancel");
        await("Choose my day");
        lateDay();
        pickDay("missing");
        await("That file didn’t open");
        pickDay("bad");
        await("That file didn’t open");
        if (control("Private name", false)) throw new AssertionError("Revealed invalid file");
        pickDay("day");
        await("0 of 2 done");
        await("Show a fair test");
        await("Careful measuring!");
        checkDayAccess(false);
        accessible("Sketch a bridge", true);
        await("1 of 2 done");
        checkDayAccess(true);
        click("Try folding");
        await("All done!");
        click("Clear ticks");
        await("0 of 2 done");
        checkDayAccess(false);
        Activity cover = startActivitySync(new Intent(getTargetContext(), Cover.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
        waitForIdleSync();
        if (control("Sketch a bridge", false) || control("Careful measuring!", false))
            throw new AssertionError("Day retained while covered");
        runOnMainSync(cover::finish);
        waitForIdleSync();
        await("Choose my day");
        if (sample == null) {
            pickDay("day");
            await("0 of 2 done");
        } else {
            openLocalFile();
        }
        accessible("Clear and close", true);
        screen = main;
        waitForIdleSync();
        await("Today’s learning");
    }

    @Override public void onStart() {
        Bundle result = new Bundle();
        int code = Activity.RESULT_CANCELED;
        try {
            launch();
            await("Internet paused");
            accessible("Open classroom", false);
            learningDay();
            if (sample != null) result.putString("files_picker", "passed");
            await("Internet paused");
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
