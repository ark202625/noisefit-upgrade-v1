package my.watch;
import android.app.Activity;
import android.content.Intent;
import android.graphics.*;
import android.os.Bundle;
import java.io.*;

// pick base face, pick picture, save the new face
public class FaceActivity extends Activity {
  static byte[] base, result;

  public void onCreate(Bundle b) {
    super.onCreate(b);
    if (b != null) return;
    if (WatchService.live == null) { MainActivity.show("Start the app first"); finish(); }
    else if (saved().exists()) pick(2, "image/*");
    else { MainActivity.show("First time only: pick face-140.bin"); pick(1, "*/*"); }
  }

  File saved() { return new File(getFilesDir(), "base.bin"); }

  void pick(int step, String type) {
    startActivityForResult(new Intent(Intent.ACTION_OPEN_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType(type), step);
  }

  protected void onActivityResult(int step, int code, Intent data) {
    if (code != RESULT_OK || data == null) { finish(); return; }
    try {
      if (step == 1) {
        base = read(data);
        FaceBuilder.build(base, new int[240 * 280]); // fails here if it is the wrong file
        try (OutputStream o = new FileOutputStream(saved())) { o.write(base); }
        MainActivity.show("2. Pick a picture");
        pick(2, "image/*");
      } else if (step == 2) {
        byte[] raw = read(data);
        Bitmap in = BitmapFactory.decodeByteArray(raw, 0, raw.length);
        Bitmap out = Bitmap.createBitmap(240, 280, Bitmap.Config.ARGB_8888);
        float s = Math.max(240f / in.getWidth(), 280f / in.getHeight());
        float w = in.getWidth() * s, h = in.getHeight() * s;
        Canvas c = new Canvas(out);
        c.drawColor(Color.BLACK);
        c.drawBitmap(in, null, new RectF((240 - w) / 2, (280 - h) / 2, (240 + w) / 2, (280 + h) / 2), new Paint(Paint.FILTER_BITMAP_FLAG));
        int[] px = new int[240 * 280];
        out.getPixels(px, 0, 240, 0, 0, 240, 280);
        try (InputStream f = new FileInputStream(saved())) { base = all(f); }
        result = FaceBuilder.build(base, px);
        if (WatchService.live != null) WatchService.live.sendFace(result, 140);
        else MainActivity.show("Start the app first");
        finish();
      }
    } catch (Exception e) {
      MainActivity.show("Failed: " + e.getMessage());
      finish();
    }
  }

  byte[] read(Intent data) throws IOException {
    try (InputStream in = getContentResolver().openInputStream(data.getData())) { return all(in); }
  }

  static byte[] all(InputStream in) throws IOException {
    ByteArrayOutputStream o = new ByteArrayOutputStream();
    byte[] buf = new byte[8192];
    for (int n; (n = in.read(buf)) > 0; ) o.write(buf, 0, n);
    return o.toByteArray();
  }
}
