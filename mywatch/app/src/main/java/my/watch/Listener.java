package my.watch;
import android.app.*;
import android.service.notification.*;

public class Listener extends NotificationListenerService {
  static class Target { String name, app, id; Notification.Action action; }
  static Target latest;
  static final java.util.LinkedHashMap<String, Target> chats = new java.util.LinkedHashMap<>();
  String seen = "";

  // saved lines look like: wa, mom, 919876543210  or  ig, rahul, rahul_99
  static void load(android.content.Context c) {
    chats.values().removeIf(x -> x.action == null);
    for (String line : c.getSharedPreferences("contacts", 0).getString("list", "").split("\\n")) {
      String[] p = line.split(",");
      if (p.length != 3) continue;
      boolean ig = p[0].trim().equalsIgnoreCase("ig");
      Target t = new Target();
      t.app = ig ? "com.instagram.android" : "com.whatsapp";
      t.name = p[1].trim();
      t.id = ig ? p[2].trim() : p[2].replaceAll("[^0-9]", "");
      chats.putIfAbsent(ig ? t.name + " (IG)" : t.name, t);
    }
  }

  public void onNotificationPosted(StatusBarNotification n) {
    String p = n.getPackageName();
    if (!p.equals("com.whatsapp") && !p.equals("com.instagram.android")) return;
    Notification x = n.getNotification();
    if ((x.flags & Notification.FLAG_GROUP_SUMMARY) != 0 || x.actions == null) return;
    for (Notification.Action a : x.actions) {
      if (a.getRemoteInputs() == null) continue;
      CharSequence from = x.extras.getCharSequence(Notification.EXTRA_TITLE);
      CharSequence text = x.extras.getCharSequence(Notification.EXTRA_TEXT);
      String id = n.getKey() + from + text;
      if (from == null || text == null || id.equals(seen)) return;
      seen = id;
      latest = new Target();
      latest.name = from.toString();
      latest.action = a;
      latest.app = p;
      String key = p.equals("com.instagram.android") ? latest.name + " (IG)" : latest.name;
      chats.remove(key);
      chats.put(key, latest);
      if (WatchService.live != null && getSharedPreferences("set", 0).getBoolean(p.equals("com.whatsapp") ? "wa" : "ig", true)) WatchService.live.notifyWatch(latest.name, text.toString());
      return;
    }
  }
}
