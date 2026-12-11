package app.mowaauto;

import android.Manifest;
import android.app.Activity;
import android.content.ActivityNotFoundException;
import android.content.ClipData;
import android.content.ClipboardManager;
import android.content.ContentResolver;
import android.content.ContentValues;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.net.Uri;
import android.os.Bundle;
import android.os.Environment;
import android.os.Handler;
import android.os.Looper;
import android.provider.MediaStore;
import android.text.InputType;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.widget.Button;
import android.widget.EditText;
import android.widget.FrameLayout;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;
import android.widget.Toast;
import android.widget.VideoView;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;

public class MainActivity extends Activity {
    static final int BG = Color.rgb(14, 14, 20), CARD = Color.rgb(28, 27, 38),
            ACCENT = Color.rgb(255, 176, 70), TEXT = Color.rgb(240, 236, 228), DIM = Color.rgb(150, 146, 160);

    private final Handler ui = new Handler(Looper.getMainLooper());
    private SharedPreferences prefs;
    private LinearLayout root, history;
    private TextView status, songView, hookView, captionView, whyView;
    private VideoView video;
    private Button postBtn;
    private JSONObject current;
    private JSONArray reels = new JSONArray();

    static String base(Context c) {
        String b = Reminder.prefs(c).getString("base", Config.RAW_BASE).trim();
        return b.endsWith("/") ? b : b + "/";
    }

    static String httpGet(String url) throws Exception {
        HttpURLConnection c = (HttpURLConnection) new URL(url + (url.contains("?") ? "&" : "?") + "t=" + System.currentTimeMillis()).openConnection();
        c.setConnectTimeout(15000);
        c.setReadTimeout(30000);
        c.setUseCaches(false);
        try (InputStream in = c.getInputStream()) {
            ByteArrayOutputStream bo = new ByteArrayOutputStream();
            byte[] buf = new byte[8192];
            int n;
            while ((n = in.read(buf)) > 0) bo.write(buf, 0, n);
            return bo.toString("UTF-8");
        }
    }

    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        prefs = Reminder.prefs(this);
        getWindow().setStatusBarColor(BG);
        buildUi();
        if (checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != 0)
            requestPermissions(new String[]{Manifest.permission.POST_NOTIFICATIONS}, 3);
        Reminder.schedule(this);
        refresh();
    }

    @Override
    protected void onNewIntent(Intent i) {
        super.onNewIntent(i);
        refresh();
    }

    // ------------------------------------------------------------------ UI
    private int dp(int v) {
        return Math.round(v * getResources().getDisplayMetrics().density);
    }

    private TextView text(String s, int sp, int color, boolean bold) {
        TextView t = new TextView(this);
        t.setText(s);
        t.setTextSize(sp);
        t.setTextColor(color);
        if (bold) t.setTypeface(Typeface.DEFAULT_BOLD);
        t.setPadding(0, dp(4), 0, dp(4));
        return t;
    }

    private GradientDrawable round(int color, int r) {
        GradientDrawable g = new GradientDrawable();
        g.setColor(color);
        g.setCornerRadius(dp(r));
        return g;
    }

    private Button button(String s, boolean primary, View.OnClickListener l) {
        Button btn = new Button(this);
        btn.setText(s);
        btn.setAllCaps(false);
        btn.setTextSize(16);
        btn.setTextColor(primary ? Color.BLACK : TEXT);
        btn.setTypeface(Typeface.DEFAULT_BOLD);
        btn.setBackground(round(primary ? ACCENT : Color.rgb(48, 46, 62), 14));
        btn.setOnClickListener(l);
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(-1, dp(52));
        lp.topMargin = dp(10);
        btn.setLayoutParams(lp);
        return btn;
    }

    private LinearLayout card() {
        LinearLayout c = new LinearLayout(this);
        c.setOrientation(LinearLayout.VERTICAL);
        c.setPadding(dp(16), dp(14), dp(16), dp(16));
        c.setBackground(round(CARD, 20));
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(-1, -2);
        lp.topMargin = dp(14);
        c.setLayoutParams(lp);
        return c;
    }

    private void buildUi() {
        ScrollView sv = new ScrollView(this);
        sv.setBackgroundColor(BG);
        root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setPadding(dp(18), dp(28), dp(18), dp(40));
        sv.addView(root);

        root.addView(text("Mowa Auto 🎶", 28, TEXT, true));
        status = text("Loading…", 14, DIM, false);
        root.addView(status);

        // today's reel
        LinearLayout c = card();
        FrameLayout vbox = new FrameLayout(this);
        vbox.setBackground(round(Color.BLACK, 16));
        vbox.setClipToOutline(true);
        int w = getResources().getDisplayMetrics().widthPixels - dp(68);
        vbox.setLayoutParams(new LinearLayout.LayoutParams(-1, (int) (w * 16f / 9f)));
        video = new VideoView(this);
        video.setLayoutParams(new FrameLayout.LayoutParams(-1, -1, Gravity.CENTER));
        video.setOnPreparedListener(mp -> mp.setLooping(true));
        vbox.addView(video);
        c.addView(vbox);

        songView = text("", 20, ACCENT, true);
        c.addView(songView);
        hookView = text("", 15, TEXT, false);
        c.addView(hookView);
        whyView = text("", 13, DIM, false);
        c.addView(whyView);

        postBtn = button("📲  Post to Instagram", true, v -> post());
        c.addView(postBtn);
        c.addView(button("🎵  Copy song name", false, v -> copySong()));
        c.addView(button("📋  Copy caption", false, v -> {
            if (current != null) copy("Caption", current.optString("caption"));
        }));
        c.addView(button("✅  Mark as posted", false, v -> markPosted(true)));
        c.addView(text("Caption", 13, DIM, true));
        captionView = text("", 14, TEXT, false);
        captionView.setTextIsSelectable(true);
        c.addView(captionView);
        root.addView(c);

        // history
        LinearLayout hc = card();
        hc.addView(text("Recent reels", 18, TEXT, true));
        history = new LinearLayout(this);
        history.setOrientation(LinearLayout.VERTICAL);
        hc.addView(history);
        root.addView(hc);

        // settings
        LinearLayout sc = card();
        sc.addView(text("Settings", 18, TEXT, true));
        sc.addView(text("Cloud feed address", 13, DIM, false));
        EditText baseIn = input(base(this), InputType.TYPE_TEXT_VARIATION_URI);
        sc.addView(baseIn);
        sc.addView(text("Daily reminder time (24h)", 13, DIM, false));
        EditText timeIn = input(prefs.getString("remind", "19:30"), InputType.TYPE_CLASS_DATETIME);
        sc.addView(timeIn);
        sc.addView(button("Save", false, v -> {
            String t = timeIn.getText().toString().trim();
            if (!t.matches("\\d{1,2}:\\d{2}")) {
                toast("Time must look like 19:30");
                return;
            }
            prefs.edit().putString("base", baseIn.getText().toString().trim()).putString("remind", t).apply();
            Reminder.schedule(this);
            toast("Saved");
            refresh();
        }));
        sc.addView(button("🔄  Refresh", false, v -> refresh()));
        root.addView(sc);

        setContentView(sv);
    }

    private EditText input(String value, int type) {
        EditText e = new EditText(this);
        e.setText(value);
        e.setInputType(type);
        e.setTextColor(TEXT);
        e.setTextSize(14);
        e.setSingleLine(true);
        e.setBackground(round(Color.rgb(40, 38, 52), 10));
        e.setPadding(dp(12), dp(10), dp(12), dp(10));
        return e;
    }

    // ------------------------------------------------------------------ data
    private void refresh() {
        status.setText("Checking the cloud…");
        new Thread(() -> {
            try {
                JSONObject feed = new JSONObject(httpGet(base(this) + "feed.json"));
                JSONArray r = feed.getJSONArray("reels");
                ui.post(() -> {
                    reels = r;
                    if (r.length() == 0) {
                        status.setText("No reels yet. The cloud makes one every morning.");
                        return;
                    }
                    show(r.optJSONObject(0));
                    fillHistory();
                });
            } catch (Exception e) {
                ui.post(() -> status.setText("Can't reach the cloud feed. Check Settings.\n" + e.getMessage()));
            }
        }).start();
    }

    private void show(JSONObject r) {
        current = r;
        String date = r.optString("date");
        boolean isToday = date.equals(Reminder.today());
        boolean posted = prefs.getBoolean("posted_" + date, false);
        status.setText((isToday ? "Today's reel" : "Reel for " + date) + (posted ? " · ✅ posted" : " · post at " + r.optString("post_time", "20:00")));
        JSONObject s = r.optJSONObject("song");
        if (s == null) s = new JSONObject();
        songView.setText("🎵 " + s.optString("title") + (s.optString("movie").isEmpty() ? "" : " · " + s.optString("movie"))
                + "\nAdd song from " + s.optString("trend_part", "the hook") + "  ·  search: " + s.optString("search", s.optString("title")));
        hookView.setText(r.optString("hook"));
        whyView.setText(r.optString("why"));
        captionView.setText(r.optString("caption"));
        postBtn.setText(posted ? "📲  Post again" : "📲  Post to Instagram");
        video.setVideoURI(Uri.parse(base(this) + r.optString("video")));
        video.start();
    }

    private void fillHistory() {
        history.removeAllViews();
        for (int i = 0; i < reels.length(); i++) {
            JSONObject r = reels.optJSONObject(i);
            if (r == null) continue;
            String date = r.optString("date");
            boolean posted = prefs.getBoolean("posted_" + date, false);
            JSONObject s = r.optJSONObject("song");
            TextView t = text((posted ? "✅ " : "⏳ ") + date + "  ·  " + (s == null ? "" : s.optString("title"))
                    + "  ·  " + r.optString("style"), 15, TEXT, false);
            t.setPadding(0, dp(10), 0, dp(10));
            t.setOnClickListener(v -> {
                show(r);
                ((ScrollView) root.getParent()).smoothScrollTo(0, 0);
            });
            history.addView(t);
        }
    }

    // ------------------------------------------------------------------ actions
    private void copy(String label, String s) {
        ClipboardManager cm = (ClipboardManager) getSystemService(CLIPBOARD_SERVICE);
        cm.setPrimaryClip(ClipData.newPlainText(label, s));
        toast(label + " copied");
    }

    private void copySong() {
        if (current == null) return;
        JSONObject s = current.optJSONObject("song");
        if (s != null) copy("Song", s.optString("search", s.optString("title")));
    }

    private void markPosted(boolean v) {
        if (current == null) return;
        prefs.edit().putBoolean("posted_" + current.optString("date"), v).apply();
        show(current);
        fillHistory();
    }

    private void toast(String s) {
        Toast.makeText(this, s, Toast.LENGTH_LONG).show();
    }

    /** Download the reel into Movies/MowaAuto, copy the caption, open Instagram's share screen. */
    private void post() {
        if (current == null) return;
        final JSONObject r = current;
        postBtn.setEnabled(false);
        postBtn.setText("Downloading reel…");
        new Thread(() -> {
            Uri uri = null;
            try {
                ContentResolver cr = getContentResolver();
                ContentValues cv = new ContentValues();
                cv.put(MediaStore.Video.Media.DISPLAY_NAME, "mowa_" + r.optString("date") + "_" + System.currentTimeMillis() % 10000 + ".mp4");
                cv.put(MediaStore.Video.Media.MIME_TYPE, "video/mp4");
                cv.put(MediaStore.Video.Media.RELATIVE_PATH, Environment.DIRECTORY_MOVIES + "/MowaAuto");
                cv.put(MediaStore.Video.Media.IS_PENDING, 1);
                uri = cr.insert(MediaStore.Video.Media.EXTERNAL_CONTENT_URI, cv);
                HttpURLConnection c = (HttpURLConnection) new URL(base(this) + r.optString("video")).openConnection();
                c.setConnectTimeout(15000);
                c.setReadTimeout(60000);
                try (InputStream in = c.getInputStream(); OutputStream out = cr.openOutputStream(uri)) {
                    byte[] buf = new byte[65536];
                    int n;
                    while ((n = in.read(buf)) > 0) out.write(buf, 0, n);
                }
                cv.clear();
                cv.put(MediaStore.Video.Media.IS_PENDING, 0);
                cr.update(uri, cv, null, null);
                final Uri done = uri;
                ui.post(() -> share(r, done));
            } catch (Exception e) {
                if (uri != null) getContentResolver().delete(uri, null, null);
                ui.post(() -> {
                    toast("Download failed: " + e.getMessage());
                    show(r);
                });
            } finally {
                ui.post(() -> postBtn.setEnabled(true));
            }
        }).start();
    }

    private void share(JSONObject r, Uri uri) {
        copy("Caption", r.optString("caption"));
        JSONObject s = r.optJSONObject("song");
        String song = s == null ? "" : s.optString("search", s.optString("title"));
        toast("Caption copied. In Instagram: Reel → Audio → search \"" + song + "\" → start at "
                + (s == null ? "" : s.optString("trend_part", "")));
        Intent send = new Intent(Intent.ACTION_SEND);
        send.setType("video/mp4");
        send.putExtra(Intent.EXTRA_STREAM, uri);
        send.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
        send.setPackage("com.instagram.android");
        try {
            startActivity(send);
        } catch (ActivityNotFoundException e) {
            send.setPackage(null);
            startActivity(Intent.createChooser(send, "Share reel"));
        }
        prefs.edit().putBoolean("posted_" + r.optString("date"), true).apply();
        show(r);
        fillHistory();
    }
}
