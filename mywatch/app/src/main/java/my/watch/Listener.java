package my.watch;
import android.app.*;
import android.service.notification.*;

public class Listener extends NotificationListenerService {
  static class Target { String name, app; Notification.Action action; }
  static Target latest;
  static final java.util.LinkedHashMap<String, Target> chats = new java.util.LinkedHashMap<>();
  String seen = "";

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
      if (WatchService.live != null) WatchService.live.notifyWatch(latest.name, text.toString());
      return;
    }
  }
}
