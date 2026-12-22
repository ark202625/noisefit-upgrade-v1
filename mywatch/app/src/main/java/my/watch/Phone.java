package my.watch;
import android.content.ComponentName;
import android.content.Context;
import android.net.Uri;
import android.os.Bundle;
import android.telecom.*;

public class Phone extends ConnectionService {
  static Connection call;

  static void start(Context c) {
    if (call != null) return;
    try {
      TelecomManager tm = c.getSystemService(TelecomManager.class);
      PhoneAccountHandle id = new PhoneAccountHandle(new ComponentName(c, Phone.class), "keys");
      tm.registerPhoneAccount(PhoneAccount.builder(id, "noisePulse keypad").setCapabilities(PhoneAccount.CAPABILITY_SELF_MANAGED).build());
      Bundle b = new Bundle();
      b.putParcelable(TelecomManager.EXTRA_PHONE_ACCOUNT_HANDLE, id);
      tm.placeCall(Uri.fromParts("tel", "0000", null), b);
    } catch (Exception e) { Apps.log(c, "keypad call failed: " + e); }
  }

  static void end() {
    Connection x = call;
    if (x == null) return;
    call = null;
    x.setDisconnected(new DisconnectCause(DisconnectCause.LOCAL));
    x.destroy();
  }

  public Connection onCreateOutgoingConnection(PhoneAccountHandle id, ConnectionRequest request) {
    Connection x = new Connection() {
      public void onPlayDtmfTone(char key) {
        WatchService w = WatchService.live;
        if (w != null) w.h.post(() -> w.key(key));
      }
      public void onCallAudioStateChanged(CallAudioState s) {
        Apps.log(Phone.this, "keypad call audio route " + s.getRoute() + " of " + s.getSupportedRouteMask());
        if ((s.getSupportedRouteMask() & CallAudioState.ROUTE_BLUETOOTH) != 0 && s.getRoute() != CallAudioState.ROUTE_BLUETOOTH)
          setAudioRoute(CallAudioState.ROUTE_BLUETOOTH);
      }
      public void onDisconnect() { Phone.end(); }
      public void onAbort() { Phone.end(); }
    };
    x.setConnectionProperties(Connection.PROPERTY_SELF_MANAGED);
    x.setAudioModeIsVoip(true);
    x.setAddress(request.getAddress(), TelecomManager.PRESENTATION_ALLOWED);
    x.setDialing();
    x.setActive();
    call = x;
    Apps.log(this, "keypad call open");
    return x;
  }

  public void onCreateOutgoingConnectionFailed(PhoneAccountHandle id, ConnectionRequest request) {
    Apps.log(this, "keypad call refused by the phone");
  }
}
