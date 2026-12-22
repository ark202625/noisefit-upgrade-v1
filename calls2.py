J = 'mywatch/app/src/main/java/my/watch/'
M = 'mywatch/app/src/main/AndroidManifest.xml'

def patch(f, old, new):
    s = open(f).read()
    if new in s: return
    assert old in s, 'Not found in %s: %s' % (f, old)
    open(f, 'w').write(s.replace(old, new, 1))

# ---- phone-keypad typing: numbers by default, 000 switches to letters and back
open(J + 'MultiTap.java', 'w').write(r'''package my.watch;

class MultiTap {
  static final String[] KEYS = {" ", ".,?!'@/_$1", "abc2", "def3", "ghi4", "jkl5", "mno6", "pqrs7", "tuv8", "wxyz9"};
  boolean letters;
  private char last;
  private int taps, zeros;
  private long when;
  private String beforeZeros = "";

  String press(char k, long now, String text) {
    boolean quick = now - when < 1500;
    when = now;
    if (k == '0') {
      if (zeros == 0 || !quick) { zeros = 0; beforeZeros = text; }
      if (++zeros == 3) { zeros = 0; letters = !letters; last = 0; return beforeZeros; }
    } else zeros = 0;
    if (k == '*') { last = 0; return text.isEmpty() ? text : text.substring(0, text.length() - 1); }
    if (k == '#') { last = 0; return text + " "; }
    if (k < '0' || k > '9') return text;
    if (!letters) return text + k;
    String group = KEYS[k - '0'];
    if (k != '0' && k == last && quick && !text.isEmpty()) {
      taps = (taps + 1) % group.length();
      return text.substring(0, text.length() - 1) + group.charAt(taps);
    }
    last = k; taps = 0;
    return text + group.charAt(0);
  }
}
''')

# ---- a call that stays inside the app, so the watch's keys and audio come to us
open(J + 'Phone.java', 'w').write(r'''package my.watch;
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
''')
patch(M, '<uses-permission android:name="android.permission.INTERNET"/>', '''<uses-permission android:name="android.permission.INTERNET"/>
  <uses-permission android:name="android.permission.MANAGE_OWN_CALLS"/>''')
patch(M, '    <service android:name=".Calls"', '''    <service android:name=".Phone" android:exported="true" android:permission="android.permission.BIND_TELECOM_CONNECTION_SERVICE">
      <intent-filter><action android:name="android.telecom.ConnectionService"/></intent-filter>
    </service>
    <service android:name=".Calls"''')

# ---- 0000 opens the typing call; 0000 plus digits still types them at once
C = J + 'Calls.java'
patch(C, '!n.startsWith("0000") || n.length() == 4) {', '!n.startsWith("0000")) {')
patch(C, '    w.h.post(() -> w.keypad(n.substring(4)));', '''    if (n.length() == 4) w.h.postDelayed(() -> Phone.start(w), 1000);
    else w.h.post(() -> w.keypad(n.substring(4)));''')

W = J + 'WatchService.java'
patch(W, '  void ring() {', '''  final MultiTap tap9 = new MultiTap();
  void key(char k) {
    boolean was = tap9.letters;
    typer.draft = tap9.press(k, SystemClock.uptimeMillis(), typer.draft);
    Apps.log(this, "keypad key " + k);
    if (was != tap9.letters) MainActivity.show(tap9.letters ? "Keypad: letters" : "Keypad: numbers");
    redraw = true; pump();
  }

  void ring() {''')
patch(W, '    live = null;\n', '    live = null;\n    Phone.end();\n')

patch(J + 'SettingsActivity.java', '    title("Messages");', '''    MainActivity.button(this, l, "End keypad call", Phone::end);

    title("Messages");''')
print('Done')
