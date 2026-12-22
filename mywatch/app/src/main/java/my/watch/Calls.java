package my.watch;
import android.net.Uri;
import android.telecom.CallRedirectionService;
import android.telecom.PhoneAccountHandle;

// a number starting with 0000 is not called: the digits after it are typed on the watch
public class Calls extends CallRedirectionService {
  public void onPlaceCall(Uri handle, PhoneAccountHandle account, boolean interactive) {
    String n = handle.getSchemeSpecificPart().replaceAll("[^0-9]", "");
    WatchService w = WatchService.live;
    if (w == null || !getSharedPreferences("set", 0).getBoolean("keypad", true) || !n.startsWith("0000") || n.length() == 4) {
      placeCallUnmodified();
      return;
    }
    cancelCall();
    w.h.post(() -> w.keypad(n.substring(4)));
  }
}
