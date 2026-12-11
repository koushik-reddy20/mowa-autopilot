package app.mowaauto;

import android.app.AlarmManager;
import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;

import org.json.JSONArray;
import org.json.JSONObject;

import java.text.SimpleDateFormat;
import java.util.Calendar;
import java.util.Date;
import java.util.Locale;

/** Once a day (inexact alarm, almost no battery): check the feed and notify if today's reel is waiting. */
public class Reminder extends BroadcastReceiver {
    static final String CH = "reels";

    static SharedPreferences prefs(Context c) {
        return c.getSharedPreferences("mowaauto", Context.MODE_PRIVATE);
    }

    static void schedule(Context c) {
        SharedPreferences p = prefs(c);
        String[] hm = p.getString("remind", "19:30").split(":");
        Calendar cal = Calendar.getInstance();
        cal.set(Calendar.HOUR_OF_DAY, Integer.parseInt(hm[0].trim()));
        cal.set(Calendar.MINUTE, Integer.parseInt(hm[1].trim()));
        cal.set(Calendar.SECOND, 0);
        if (cal.getTimeInMillis() <= System.currentTimeMillis()) cal.add(Calendar.DAY_OF_YEAR, 1);
        PendingIntent pi = PendingIntent.getBroadcast(c, 1, new Intent(c, Reminder.class).setAction("app.mowaauto.CHECK"),
                PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT);
        AlarmManager am = (AlarmManager) c.getSystemService(Context.ALARM_SERVICE);
        am.setInexactRepeating(AlarmManager.RTC_WAKEUP, cal.getTimeInMillis(), AlarmManager.INTERVAL_DAY, pi);
    }

    static String today() {
        return new SimpleDateFormat("yyyy-MM-dd", Locale.US).format(new Date());
    }

    @Override
    public void onReceive(Context c, Intent i) {
        schedule(c);
        if (Intent.ACTION_BOOT_COMPLETED.equals(i.getAction())) return;
        PendingResult pr = goAsync();
        new Thread(() -> {
            try {
                JSONObject feed = new JSONObject(MainActivity.httpGet(MainActivity.base(c) + "feed.json"));
                JSONArray reels = feed.getJSONArray("reels");
                if (reels.length() > 0) {
                    JSONObject r = reels.getJSONObject(0);
                    String date = r.optString("date");
                    if (date.equals(today()) && !prefs(c).getBoolean("posted_" + date, false)) {
                        JSONObject s = r.getJSONObject("song");
                        notify(c, "Today's reel is ready 🎬",
                                s.optString("title") + " · add the song from " + s.optString("trend_part", "the hook"));
                    }
                }
            } catch (Exception ignored) {
            } finally {
                pr.finish();
            }
        }).start();
    }

    static void notify(Context c, String title, String text) {
        NotificationManager nm = (NotificationManager) c.getSystemService(Context.NOTIFICATION_SERVICE);
        nm.createNotificationChannel(new NotificationChannel(CH, "Daily reel", NotificationManager.IMPORTANCE_DEFAULT));
        PendingIntent open = PendingIntent.getActivity(c, 2, new Intent(c, MainActivity.class),
                PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT);
        Notification n = new Notification.Builder(c, CH)
                .setSmallIcon(android.R.drawable.ic_media_play)
                .setContentTitle(title).setContentText(text)
                .setContentIntent(open).setAutoCancel(true).build();
        nm.notify(1, n);
    }
}
