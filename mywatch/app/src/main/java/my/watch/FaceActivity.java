package my.watch;
import android.app.Activity;
import android.app.AlertDialog;
import android.content.Intent;
import android.graphics.*;
import android.os.Bundle;
import java.io.*;

// pick a clock style and a picture, then send
public class FaceActivity extends Activity {
  static int id = 140;

  public void onCreate(Bundle b) {
    MainActivity.theme(this);
    super.onCreate(b);
    if (b != null) return;
    if (WatchService.live == null) { MainActivity.show("Start the app first"); finish(); return; }
    new AlertDialog.Builder(this).setTitle("Clock style")
        .setItems(new String[]{"Time at bottom", "Time at top"}, (d, which) -> {
          id = which == 0 ? 140 : 1554;
          startActivityForResult(new Intent(Intent.ACTION_OPEN_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType("image/*"), 1);
        })
        .setOnCancelListener(d -> finish()).show();
  }

  protected void onActivityResult(int request, int code, Intent data) {
    if (code != RESULT_OK || data == null) { finish(); return; }
    try {
      Bitmap in = ImageDecoder.decodeBitmap(ImageDecoder.createSource(getContentResolver(), data.getData()), (d, info, src) -> {
        d.setAllocator(ImageDecoder.ALLOCATOR_SOFTWARE);
        int big = Math.max(info.getSize().getWidth(), info.getSize().getHeight());
        d.setTargetSampleSize(Math.max(1, big / 1200));
      });
      Bitmap out = Bitmap.createBitmap(240, 280, Bitmap.Config.ARGB_8888);
      float s = Math.max(240f / in.getWidth(), 280f / in.getHeight());
      float w = in.getWidth() * s, h = in.getHeight() * s;
      Canvas c = new Canvas(out);
      c.drawColor(Color.BLACK);
      c.drawBitmap(in, null, new RectF((240 - w) / 2, (280 - h) / 2, (240 + w) / 2, (280 + h) / 2), new Paint(Paint.FILTER_BITMAP_FLAG));
      int[] px = new int[240 * 280];
      out.getPixels(px, 0, 240, 0, 0, 240, 280);
      ByteArrayOutputStream base = new ByteArrayOutputStream();
      try (InputStream a = getAssets().open("face-" + id + ".bin")) {
        byte[] buf = new byte[8192];
        for (int n; (n = a.read(buf)) > 0; ) base.write(buf, 0, n);
      }
      byte[] face = FaceBuilder.build(base.toByteArray(), px);
      if (WatchService.live != null) WatchService.live.sendFace(face, id);
      else MainActivity.show("Start the app first");
    } catch (Exception e) { MainActivity.show("Failed: " + e.getMessage()); }
    finish();
  }
}
