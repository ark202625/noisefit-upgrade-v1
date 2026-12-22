import os
J = 'mywatch/app/src/main/java/my/watch/'
M = 'mywatch/app/src/main/AndroidManifest.xml'

def patch(f, old, new):
    s = open(f).read()
    if new in s: return
    assert old in s, 'Not found in %s: %s' % (f, old)
    open(f, 'w').write(s.replace(old, new, 1))

# ---- numbers dialled on the watch become typed text
open(J + 'Calls.java', 'w').write(r'''package my.watch;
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
''')
patch(M, '    <service android:name=".Listener"', '''    <service android:name=".Calls" android:exported="true" android:permission="android.permission.BIND_CALL_REDIRECTION_SERVICE">
      <intent-filter><action android:name="android.telecom.CallRedirectionService"/></intent-filter>
    </service>
    <service android:name=".Listener"''')

W = J + 'WatchService.java'
patch(W, '  // one transfer at a time;', '''  void keypad(String digits) {
    typer.draft += digits;
    Apps.log(this, "keypad " + digits);
    redraw = true; pump();
  }

  void ring() {
    android.media.Ringtone r = android.media.RingtoneManager.getRingtone(this,
        android.media.RingtoneManager.getDefaultUri(android.media.RingtoneManager.TYPE_RINGTONE));
    if (r == null) return;
    r.play();
    h.postDelayed(r::stop, 5000);
  }

  // one transfer at a time;''')

# ---- the watch's Find phone button rings the phone again
patch(W, '        if (Arrays.equals(d, hex("010008c0017200")))', '''        if (Arrays.equals(d, hex("010008a00162020801"))) ring();
        if (Arrays.equals(d, hex("010008c0017200")))''')

# ---- voice: fall back to any Bluetooth call device that is not named like the phone
patch(W, '    if (watch == null) { if (force)', '''    if (watch == null) for (android.media.AudioDeviceInfo d : ds)
      if (d.getType() == android.media.AudioDeviceInfo.TYPE_BLUETOOTH_SCO && !String.valueOf(d.getProductName()).equalsIgnoreCase(Build.MODEL)) watch = d;
    if (watch != null) Apps.log(this, "voice to " + watch.getProductName());
    if (watch == null) { if (force)''')

# ---- settings
S = J + 'SettingsActivity.java'
patch(S, '    title("Messages");', '''    title("Watch keypad");
    toggle("Dial 0000 + number to type it", "set", "keypad", true, false);
    MainActivity.button(this, l, "Allow keypad input", () -> {
      if (android.os.Build.VERSION.SDK_INT < 29) { MainActivity.show("Needs Android 10 or newer"); return; }
      startActivityForResult(getSystemService(android.app.role.RoleManager.class)
          .createRequestRoleIntent(android.app.role.RoleManager.ROLE_CALL_REDIRECTION), 3);
    });

    title("Messages");''')
print('Done')
