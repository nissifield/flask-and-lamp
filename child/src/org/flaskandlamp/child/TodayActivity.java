package org.flaskandlamp.child;

import android.content.Intent;
import android.net.Uri;
import android.os.Bundle;
import android.os.CancellationSignal;
import android.view.View;
import android.widget.Button;
import android.widget.CheckBox;
import android.widget.LinearLayout;
import android.widget.TextView;

import java.io.IOException;
import java.io.InputStream;
import java.time.LocalDate;
import java.time.format.DateTimeFormatter;
import java.time.format.FormatStyle;

/** A parent-selected day stays here only while this page is open. */
public final class TodayActivity extends LampPage {
    private static final int PICK_DAY = 1;
    private LinearLayout content;
    private TextView status;
    private Button choose;
    private CancellationSignal reading;

    @Override protected void onCreate(Bundle saved) {
        super.onCreate(saved);
        LinearLayout page = makePage();
        page.setSaveFromParentEnabled(false);
        page.setImportantForAutofill(View.IMPORTANT_FOR_AUTOFILL_NO_EXCLUDE_DESCENDANTS);
        label(page, 28, true, 6).setText("Today’s learning");
        status = label(page, 18, false, 8);
        status.setAccessibilityLiveRegion(View.ACCESSIBILITY_LIVE_REGION_POLITE);
        choose = button(page, "Choose my day", GREEN, 14, this::pick);
        button(page, "Clear and close", MINT, 10, () -> {
            clear();
            finish();
        });
        content = new LinearLayout(this);
        content.setOrientation(LinearLayout.VERTICAL);
        page.addView(content, FULL, WRAP);
        clear();
    }

    private void clear() {
        if (reading != null) reading.cancel();
        reading = null;
        content.removeAllViews();
        status.setText("Choose a day file with your adult. Your ticks disappear when you leave this screen. Nothing is sent.");
        choose.setEnabled(true);
        choose.setVisibility(View.VISIBLE);
    }

    @Override protected void onPause() {
        clear();
        super.onPause();
    }

    private void pick() {
        Intent intent = new Intent(Intent.ACTION_OPEN_DOCUMENT)
            .addCategory(Intent.CATEGORY_OPENABLE)
            .setType("*/*")
            .putExtra(Intent.EXTRA_LOCAL_ONLY, true);
        try {
            startActivityForResult(intent, PICK_DAY);
        } catch (android.content.ActivityNotFoundException | SecurityException error) {
            status.setText("Couldn’t open Files. Ask your adult for help or use a paper copy.");
        }
    }

    @Override protected void onActivityResult(int request, int result, Intent data) {
        super.onActivityResult(request, result, data);
        if (request != PICK_DAY || result != RESULT_OK) return;
        Uri uri = data == null ? null : data.getData();
        if (uri == null || !"content".equals(uri.getScheme()) || data.getClipData() != null) {
            invalid();
            return;
        }
        choose.setEnabled(false);
        status.setText("Opening your day…");
        CancellationSignal signal = new CancellationSignal();
        reading = signal;
        new Thread(() -> {
            try (android.content.res.AssetFileDescriptor file =
                    getContentResolver().openAssetFileDescriptor(uri, "r", signal)) {
                if (file == null || file.getLength() > LearningDay.MAX_BYTES) throw new IOException();
                try (InputStream stream = file.createInputStream()) {
                    LearningDay day = LearningDay.read(stream);
                    runOnUiThread(() -> {
                        if (reading == signal) show(day);
                    });
                }
            } catch (RuntimeException | IOException error) {
                runOnUiThread(() -> {
                    if (reading == signal) invalid();
                });
            }
        }, "Read learning day").start();
    }

    private void invalid() {
        clear();
        status.setText("That file didn’t open. Ask your adult for a My Lamp day file and try again.");
    }

    private void show(LearningDay day) {
        reading = null;
        choose.setVisibility(View.GONE);
        String date = day.day.format(DateTimeFormatter.ofLocalizedDate(FormatStyle.FULL));
        status.setText(day.day.equals(LocalDate.now()) ? date : date + "\nThis is a different day. Check with your adult.");
        LinearLayout card = panel(content, MINT, 16, 16);
        TextView progress = label(card, 22, true, 0);
        progress.setAccessibilityLiveRegion(View.ACCESSIBILITY_LIVE_REGION_POLITE);
        label(card, 16, false, 4).setText("Tick each task as you go. Only you see these ticks. They clear when you leave.");
        if (!day.assessment.isEmpty()) {
            label(content, 21, true, 16).setText("Coming up");
            label(content, 18, false, 5).setText(day.assessment);
        }
        if (!day.feedback.isEmpty()) {
            label(content, 21, true, 16).setText("Feedback");
            label(content, 18, false, 5).setText(day.feedback);
        }
        label(content, 21, true, 18).setText("My tasks");
        LinearLayout list = new LinearLayout(this);
        list.setOrientation(LinearLayout.VERTICAL);
        content.addView(list, FULL, WRAP);
        for (LearningDay.Task task : day.tasks) {
            CheckBox box = new CheckBox(this);
            box.setText(task.title + " · " + task.minutes + " min");
            box.setContentDescription(box.getText() + ". Task " + (list.getChildCount() + 1) + " of " + day.tasks.size());
            box.setTextSize(18);
            box.setTextColor(INK);
            box.setMinHeight(dp(54));
            box.setPadding(dp(8), dp(10), dp(8), dp(10));
            box.setSingleLine(false);
            box.setSaveEnabled(false);
            // A tap or an accessibility click toggles before onClick. Clearing the
            // list programmatically should update the live region just once.
            box.setOnClickListener(view -> count(list, progress));
            list.addView(box, FULL, WRAP);
        }
        count(list, progress);
        button(content, "Clear ticks", MINT, 12, () -> {
            for (int i = 0; i < list.getChildCount(); i++) ((CheckBox)list.getChildAt(i)).setChecked(false);
            count(list, progress);
        });
        button(content, "Finish and clear", GREEN, 10, () -> {
            clear();
            finish();
        });
    }

    private static void count(LinearLayout list, TextView progress) {
        int done = 0;
        for (int i = 0; i < list.getChildCount(); i++) if (((CheckBox)list.getChildAt(i)).isChecked()) done++;
        int total = list.getChildCount();
        progress.setText(done == total ? "All done! Take a break." : done + " of " + total + " done");
    }
}
