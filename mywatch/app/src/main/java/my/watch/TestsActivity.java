package my.watch;
import android.app.Activity;
import android.os.Bundle;
import android.widget.*;

public class TestsActivity extends Activity {
  public void onCreate(Bundle b) {
    MainActivity.theme(this);
    super.onCreate(b);
    LinearLayout l = new LinearLayout(this);
    l.setOrientation(LinearLayout.VERTICAL);
    l.setPadding(40, 40, 40, 40);
    TextView info = new TextView(this);
    info.setText("Start the app first, then try a test. Results appear on the watch and in Debug.");
    info.setPadding(0, 0, 0, 30);
    l.addView(info);
    MainActivity.button(this, l, "Send picture to watch", () -> startActivity(new android.content.Intent(this, FaceActivity.class)));
    MainActivity.button(this, l, "Send test notification", () -> { if (WatchService.live != null) WatchService.live.notifyWatch("Phone test", "Hello from noisePulse"); });
    MainActivity.button(this, l, "Audio test", () -> { if (WatchService.live != null) WatchService.live.audioTest(); });
    MainActivity.button(this, l, "Clear debug log", () -> { getSharedPreferences("apps", 0).edit().putString("log", "").apply(); MainActivity.show("Log cleared"); });
    MainActivity.button(this, l, "Send watch face file", () ->
        startActivityForResult(new android.content.Intent(android.content.Intent.ACTION_OPEN_DOCUMENT)
            .addCategory(android.content.Intent.CATEGORY_OPENABLE).setType("*/*"), 1));
    setContentView(l);
  }

  // the face id is the first number in the file name, as in face-1554.bin
  protected void onActivityResult(int request, int result, android.content.Intent i) {
    super.onActivityResult(request, result, i);
    if (result != RESULT_OK || i == null || WatchService.live == null) return;
    try {
      android.database.Cursor c = getContentResolver().query(i.getData(), null, null, null, null);
      c.moveToFirst();
      String name = c.getString(c.getColumnIndex(android.provider.OpenableColumns.DISPLAY_NAME));
      c.close();
      java.util.regex.Matcher id = java.util.regex.Pattern.compile("[0-9]{1,8}").matcher(name);
      if (!id.find()) { MainActivity.show("File name needs the face number"); return; }
      java.io.InputStream in = getContentResolver().openInputStream(i.getData());
      java.io.ByteArrayOutputStream o = new java.io.ByteArrayOutputStream();
      byte[] buf = new byte[8192];
      for (int n; o.size() < 2000000 && (n = in.read(buf)) > 0; ) o.write(buf, 0, n);
      in.close();
      WatchService.live.sendFace(o.toByteArray(), Integer.parseInt(id.group()));
    } catch (Exception e) { MainActivity.show("Could not read the file"); }
  }
}
