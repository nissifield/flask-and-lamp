package org.flaskandlamp.parent;

import android.app.Activity;
import android.app.AlertDialog;
import android.app.KeyguardManager;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.hardware.biometrics.BiometricManager;
import android.hardware.biometrics.BiometricPrompt;
import android.os.Build;
import android.os.CancellationSignal;
import android.os.SystemClock;
import android.security.keystore.KeyGenParameterSpec;
import android.security.keystore.KeyProperties;
import android.text.InputType;
import android.util.Base64;
import android.view.View;
import android.view.WindowManager;
import android.view.inputmethod.EditorInfo;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;

import java.io.IOException;
import java.security.KeyStore;
import java.security.MessageDigest;
import java.util.Arrays;
import java.util.concurrent.Executor;
import java.util.function.Consumer;
import javax.crypto.KeyGenerator;
import javax.crypto.SecretKey;

/** Only paired parent screens can configure a different local unlock method. */
final class PlannerUnlock {
    static final int CONFIRM_PHONE = 5;
    private static final String PHONE = "phone", PIN = "pin", BIO = "bio";
    private static final String ALIAS = "lamp-parent-pin-v1";
    private static final String CANCELLED = "Unlock cancelled.";
    private final Activity activity;
    private final Executor worker;
    private final Consumer<String> home;
    private final KeyguardManager lock;
    // Connection.forget clears these settings together with the pairing.
    private final SharedPreferences prefs;
    private CancellationSignal signal;
    private AlertDialog dialog;
    private Runnable legacy, deferred;
    private boolean resumed;
    private long validUntil;
    private volatile int generation;

    PlannerUnlock(Activity activity, Executor worker, Consumer<String> home) {
        this.activity = activity;
        this.worker = worker;
        this.home = home;
        lock = activity.getSystemService(KeyguardManager.class);
        prefs = activity.getSharedPreferences("private", Context.MODE_PRIVATE);
    }

    boolean alternative() { return !PHONE.equals(prefs.getString("unlock", PHONE)); }

    void open(boolean forcePhone, Runnable success) {
        if (!lock.isDeviceSecure()) {
            finish("First set a screen lock in Android settings.");
            return;
        }
        String method = forcePhone ? PHONE : prefs.getString("unlock", PHONE);
        if (PIN.equals(method)) {
            int delay = remaining();
            if (delay != 0) finish(waitMessage(delay));
            else pinDialog(false, success);
        } else {
            boolean biometric = BIO.equals(method) && supportsBiometrics();
            authenticate(biometric, () -> {
                if (prefs.getInt("pinFailures", 0) != 0)
                    prefs.edit().remove("pinFailures").remove("pinLast").apply();
                success.run();
            });
        }
    }

    void settings() {
        // A planner PIN or a biometric must never authorize changing the recovery policy.
        open(true, () -> {
            validUntil = SystemClock.elapsedRealtime() + 60000L;
            boolean bio = supportsBiometrics();
            String pin = PIN.equals(prefs.getString("unlock", PHONE)) ? "Change or reset app PIN" : "Set app PIN";
            String phone = "Phone PIN, pattern or password";
            String[] options = bio ? new String[]{phone, pin, "Strong biometrics"} : new String[]{phone, pin};
            AlertDialog choices = new AlertDialog.Builder(activity)
                .setTitle("Unlock planner with")
                .setItems(options, (d, which) -> {
                    if (SystemClock.elapsedRealtime() >= validUntil) {
                        finish("Unlock options expired. Confirm your phone lock again.");
                    } else if (which == 1) {
                        pinDialog(true, null);
                    } else {
                        String method = which == 2 ? BIO : PHONE;
                        prefs.edit().putString("unlock", method).remove("pinSalt").remove("pinProof").apply();
                        finish(which == 2 ? "Use biometrics or your phone lock to open the planner."
                            : "Use your phone lock to open the planner.");
                    }
                }).setNegativeButton("Cancel", (d,w) -> finish("Unlock options unchanged.")).create();
            show(choices);
        });
    }

    private boolean supportsBiometrics() {
        if (Build.VERSION.SDK_INT < 30) return false;
        try {
            return activity.getSystemService(BiometricManager.class).canAuthenticate(
                BiometricManager.Authenticators.BIOMETRIC_STRONG) == BiometricManager.BIOMETRIC_SUCCESS;
        } catch (RuntimeException unavailable) { return false; }
    }

    @SuppressWarnings("deprecation")
    private void authenticate(boolean biometric, Runnable success) {
        int attempt = ++generation;
        String prompt = biometric ? "Use your biometrics or phone lock" : "Confirm your phone lock";
        try {
            if (Build.VERSION.SDK_INT < 30) {
                Intent confirm = lock.createConfirmDeviceCredentialIntent("Flask and Lamp", prompt);
                if (confirm == null) { finish("Check your phone screen lock."); return; }
                legacy = success;
                activity.startActivityForResult(confirm, CONFIRM_PHONE);
                return;
            }
            int allowed = BiometricManager.Authenticators.DEVICE_CREDENTIAL;
            if (biometric) allowed |= BiometricManager.Authenticators.BIOMETRIC_STRONG;
            signal = new CancellationSignal();
            new BiometricPrompt.Builder(activity).setTitle("Flask and Lamp").setSubtitle(prompt)
                .setAllowedAuthenticators(allowed).build().authenticate(signal, activity.getMainExecutor(),
                    new BiometricPrompt.AuthenticationCallback() {
                        @Override public void onAuthenticationSucceeded(BiometricPrompt.AuthenticationResult result) {
                            if (generation != attempt) return;
                            signal = null;
                            if (!biometric && result.getAuthenticationType() != BiometricPrompt.AUTHENTICATION_RESULT_TYPE_DEVICE_CREDENTIAL) {
                                finish("Confirm with your phone PIN, pattern or password.");
                                return;
                            }
                            confirmed(success);
                        }
                        @Override public void onAuthenticationError(int code, CharSequence message) {
                            if (generation == attempt) finish(CANCELLED);
                        }
                    });
        } catch (RuntimeException unavailable) {
            finish("Phone authentication unavailable. Check your screen lock and try again.");
        }
    }

    void phoneResult(boolean ok) {
        Runnable success = legacy;
        legacy = null;
        if (success == null) return;
        if (ok) confirmed(success);
        else finish(CANCELLED);
    }

    private void confirmed(Runnable success) {
        if (resumed) {
            if (!lock.isDeviceSecure() || lock.isDeviceLocked()) finish("Planner locked.");
            else success.run();
        } else {
            // System credential results can arrive immediately before onResume.
            deferred = success;
            validUntil = SystemClock.elapsedRealtime() + 5000L;
        }
    }

    void resume() {
        resumed = true;
        Runnable success = deferred;
        deferred = null;
        if (success == null) return;
        if (SystemClock.elapsedRealtime() < validUntil) confirmed(success);
        else finish("Planner locked.");
    }

    void pause() { resumed = false; }

    void stop() {
        if (dialog != null) finish("Planner locked.");
    }

    void cancel() {
        generation++;
        legacy = deferred = null;
        validUntil = 0;
        if (signal != null) signal.cancel();
        signal = null;
        if (dialog != null) dialog.dismiss();
        dialog = null;
    }

    private void finish(String message) {
        cancel();
        if (!activity.isFinishing() && !activity.isDestroyed()) home.accept(message);
    }

    private void show(AlertDialog next) {
        dialog = next;
        dialog.getWindow().addFlags(WindowManager.LayoutParams.FLAG_SECURE);
        dialog.setOnCancelListener(d -> finish(CANCELLED));
        dialog.show();
    }

    private EditText field(LinearLayout panel, String title) {
        TextView label = new TextView(activity);
        label.setText(title);
        panel.addView(label);
        EditText text = new EditText(activity);
        text.setId(View.generateViewId());
        label.setLabelFor(text.getId());
        text.setSingleLine(true);
        text.setInputType(InputType.TYPE_CLASS_NUMBER | InputType.TYPE_NUMBER_VARIATION_PASSWORD);
        text.setImeOptions(EditorInfo.IME_FLAG_NO_PERSONALIZED_LEARNING | EditorInfo.IME_FLAG_NO_EXTRACT_UI);
        text.setImportantForAutofill(View.IMPORTANT_FOR_AUTOFILL_NO_EXCLUDE_DESCENDANTS);
        text.setSaveEnabled(false);
        text.setFilterTouchesWhenObscured(true);
        panel.addView(text);
        return text;
    }

    private static char[] read(EditText text) {
        int n = text.length();
        char[] value = new char[n <= 12 ? n : 0];
        text.getText().getChars(0, value.length, value, 0);
        text.getText().clear();
        return value;
    }

    private void pinDialog(boolean setup, Runnable success) {
        LinearLayout panel = new LinearLayout(activity);
        panel.setOrientation(LinearLayout.VERTICAL);
        int pad = Math.round(22 * activity.getResources().getDisplayMetrics().density);
        panel.setPadding(pad, pad, pad, 0);
        ScrollView scroll = new ScrollView(activity);
        scroll.addView(panel);
        EditText entry = field(panel, setup ? "New app PIN · 6 to 12 digits" : "App PIN");
        EditText repeat = setup ? field(panel, "Confirm app PIN") : null;
        TextView status = new TextView(activity);
        status.setText(setup ? "Use a different PIN from your phone lock. Your phone lock can reset it."
            : "Forgot your PIN? Use your phone lock, then choose Unlock options.");
        status.setAccessibilityLiveRegion(View.ACCESSIBILITY_LIVE_REGION_POLITE);
        panel.addView(status);
        AlertDialog prompt = new AlertDialog.Builder(activity)
            .setTitle(setup ? "Set app PIN" : "Unlock planner")
            .setView(scroll).setPositiveButton(setup ? "Save PIN" : "Unlock", null)
            .setNegativeButton("Cancel", (d,w) -> finish(CANCELLED)).create();
        prompt.setOnDismissListener(d -> {
            entry.getText().clear();
            if (repeat != null) repeat.getText().clear();
        });
        show(prompt);
        entry.requestFocus();
        View submit = prompt.getButton(AlertDialog.BUTTON_POSITIVE);
        submit.setFilterTouchesWhenObscured(true);
        submit.setOnClickListener(v -> {
            char[] pin = read(entry);
            char[] again = setup ? read(repeat) : null;
            boolean valid = ParentPin.valid(pin) && (!setup || Arrays.equals(pin, again));
            if (again != null) Arrays.fill(again, '\0');
            if (!valid) {
                Arrays.fill(pin, '\0');
                status.setText(setup ? "Enter the same 6 to 12 digits twice." : "Enter 6 to 12 digits.");
                entry.requestFocus();
                return;
            }
            submit.setEnabled(false);
            entry.setEnabled(false);
            if (repeat != null) repeat.setEnabled(false);
            status.setText(setup ? "Saving…" : "Checking…");
            int attempt = ++generation;
            worker.execute(() -> {
                try {
                    String error = handlePin(setup, pin, attempt);
                    activity.runOnUiThread(() -> {
                        if (generation != attempt) return;
                        if (error != null) { finish(error); return; }
                        if (setup) { finish("App PIN saved. Your phone lock can reset it."); return; }
                        cancel();
                        confirmed(success);
                    });
                } catch (Exception failure) {
                    activity.runOnUiThread(() -> {
                        if (generation == attempt) finish("App PIN unavailable. Use your phone lock and reset the app PIN.");
                    });
                } finally { Arrays.fill(pin, '\0'); }
            });
        });
    }

    private int remaining() {
        return ParentPin.waitSeconds(prefs.getInt("pinFailures", 0), prefs.getLong("pinLast", 0),
            SystemClock.elapsedRealtime());
    }

    private String waitMessage(int seconds) {
        if (seconds < 0) return "Too many tries. Use your phone lock to continue.";
        if (seconds > 0) return "Try again in " + seconds + " seconds, or use your phone lock.";
        return "Incorrect app PIN. Try again or use your phone lock.";
    }

    private SecretKey pinKey(boolean setup) throws Exception {
        KeyStore store = KeyStore.getInstance("AndroidKeyStore");
        store.load(null);
        if (!setup || store.containsAlias(ALIAS)) return (SecretKey) store.getKey(ALIAS, null);
        KeyGenerator generator = KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_HMAC_SHA256, "AndroidKeyStore");
        generator.init(new KeyGenParameterSpec.Builder(ALIAS, KeyProperties.PURPOSE_SIGN)
            .setKeySize(256).setUnlockedDeviceRequired(true).build());
        return generator.generateKey();
    }

    private String handlePin(boolean setup, char[] pin, int attempt) throws Exception {
        synchronized (PlannerUnlock.class) {
            if (generation != attempt) return CANCELLED;
            if (!setup) {
                int delay = remaining();
                if (delay != 0) return waitMessage(delay);
                // Reserve a try before deriving the verifier, even if the app is closed mid-check.
                if (!prefs.edit().putInt("pinFailures", prefs.getInt("pinFailures", 0) + 1)
                        .putLong("pinLast", SystemClock.elapsedRealtime()).commit()) throw new IOException();
            }
            String pairing = prefs.getString("iv", "");
            byte[] salt = setup ? ParentPin.salt() : Base64.decode(prefs.getString("pinSalt", ""), Base64.NO_WRAP);
            byte[] proof = ParentPin.proof(pin, salt, pairing, pinKey(setup));
            if (generation != attempt || !pairing.equals(prefs.getString("iv", ""))) return CANCELLED;
            SharedPreferences.Editor edit = prefs.edit().remove("pinFailures").remove("pinLast");
            if (setup) {
                if (SystemClock.elapsedRealtime() >= validUntil) return "Unlock options expired. Confirm again.";
                edit.putString("pinSalt", Base64.encodeToString(salt, Base64.NO_WRAP))
                    .putString("pinProof", Base64.encodeToString(proof, Base64.NO_WRAP)).putString("unlock", PIN);
            } else {
                byte[] expected = Base64.decode(prefs.getString("pinProof", ""), Base64.NO_WRAP);
                if (!MessageDigest.isEqual(expected, proof)) return waitMessage(remaining());
            }
            if (!edit.commit()) throw new IOException();
            return null;
        }
    }
}
