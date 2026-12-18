package com.xplosivoctopus.s22diagnostics;

import android.app.Activity;
import android.os.Bundle;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;

/** Minimal platform UI; no startup check, storage, export, network or native code. */
public final class MainActivity extends Activity {
    private final IdentityCheck identity = new IdentityCheck();
    private boolean disposed;

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        LinearLayout layout = new LinearLayout(this);
        layout.setOrientation(LinearLayout.VERTICAL);
        int inset = (int)(24 * getResources().getDisplayMetrics().density);
        layout.setPadding(inset, inset * 2, inset, inset);
        TextView description = new TextView(this);
        description.setText("Experimental identity diagnostic\n\nNot device-validated. Checks only the child identity returned by an existing supported su interface. Does not acquire root or change manager authorization.\n\nIf needed, manually authorize or revoke this app in your existing KernelSU manager, then return and press Check again. Denied is not proof that the device lacks root.\n\nThe optional SELinux state read is unprivileged; Unknown means unavailable. No information is saved or sent.");
        layout.addView(description);
        Button button = new Button(this);
        button.setText("Check supported su identity");
        layout.addView(button);
        TextView result = new TextView(this);
        result.setText("Not checked\nSELinux: Not checked");
        result.setAccessibilityLiveRegion(TextView.ACCESSIBILITY_LIVE_REGION_POLITE);
        layout.addView(result);
        button.setOnClickListener(view -> {
            button.setEnabled(false);
            result.setText("Checking (up to 15 seconds)…");
            new Thread(() -> {
                IdentityCheck.Status status = identity.check();
                String selinux = SelinuxStatus.read();
                final String summary;
                switch (status) {
                    case ROOT: summary = "Root (child UID 0)"; break;
                    case NOT_ROOT: summary = "Not root (child UID is not 0)"; break;
                    case DENIED: summary = "Denied by supported su interface"; break;
                    default: summary = "Error (unavailable, malformed result, limit or timeout)";
                }
                runOnUiThread(() -> {
                    if (disposed || isFinishing() || isDestroyed()) return;
                    result.setText(summary + "\nSELinux: " + selinux);
                    button.setEnabled(true);
                });
            }, "identity-check").start();
        });
        ScrollView scroll = new ScrollView(this);
        scroll.addView(layout);
        setContentView(scroll);
    }

    @Override public void onDestroy() {
        disposed = true;
        super.onDestroy();
    }
}
