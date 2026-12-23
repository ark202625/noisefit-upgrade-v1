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
    if (b == null) { MainActivity.show("1. Pick the base face (face-140.bin)"); pick(1, "*/*"); }
  }

  void pick(int step, String type) {
    startActivityForResult(new Intent(Intent.ACTION_OPEN_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType(type), step);
  }

  protected void onActivityResult(int step, int code, Intent data) {
    if (code != RESULT_OK || data == null) { finish(); return; }
    try {
      if (step == 1) {
        base = read(data);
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
        result = FaceBuilder.build(base, px);
        startActivityForResult(new Intent(Intent.ACTION_CREATE_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE)
            .setType("application/octet-stream").putExtra(Intent.EXTRA_TITLE, "face-140-picture.bin"), 3);
      } else {
        try (OutputStream o = getContentResolver().openOutputStream(data.getData())) { o.write(result); }
        MainActivity.show("Saved, " + result.length / 1000 + " KB");
        finish();
      }
    } catch (Exception e) {
      MainActivity.show("Failed: " + e.getMessage());
      finish();
    }
  }

  byte[] read(Intent data) throws IOException {
    try (InputStream in = getContentResolver().openInputStream(data.getData())) {
      ByteArrayOutputStream o = new ByteArrayOutputStream();
      byte[] buf = new byte[8192];
      for (int n; (n = in.read(buf)) > 0; ) o.write(buf, 0, n);
      return o.toByteArray();
    }
  }
}
