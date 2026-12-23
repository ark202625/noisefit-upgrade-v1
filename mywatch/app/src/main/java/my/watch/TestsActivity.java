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
    MainActivity.button(this, l, "Make picture face", () -> startActivity(new android.content.Intent(this, FaceActivity.class)));
    MainActivity.button(this, l, "Send test notification", () -> { if (WatchService.live != null) WatchService.live.notifyWatch("Phone test", "Hello from noisePulse"); });
    MainActivity.button(this, l, "Audio test", () -> { if (WatchService.live != null) WatchService.live.audioTest(); });
    MainActivity.button(this, l, "Clear debug log", () -> { getSharedPreferences("apps", 0).edit().putString("log", "").apply(); MainActivity.show("Log cleared"); });
    setContentView(l);
  }
}
