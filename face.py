# Adds "Send watch face file" to Tests. Protocol taken from a NoiseFit Bluetooth capture.
J = 'mywatch/app/src/main/java/my/watch/'

def patch(f, old, new):
    s = open(f).read()
    if new in s: return
    assert old in s, 'Not found in %s: %s' % (f, old)
    open(f, 'w').write(s.replace(old, new, 1))

open(J + 'Face.java', 'w').write(r'''package my.watch;
import java.io.ByteArrayOutputStream;
import java.util.zip.CRC32;

// A face file goes out in blocks of up to 22 frames on 16186f04
class Face {
  static final int FIRST = 171, REST = 175, BLOCK = FIRST + 21 * REST;
  final byte[] data; final int id;
  int block, waiting; // waiting: 0 for OK on the offer, 1 ready, 2 block stored, 3 installed

  Face(byte[] data, int id) { this.data = data; this.id = id; }

  // last 4 bytes are the CRC32 of everything before them
  static boolean valid(byte[] d) {
    if (d.length < 30) return false;
    CRC32 c = new CRC32(); c.update(d, 0, d.length - 4);
    long v = 0;
    for (int i = 1; i <= 4; i++) v = v << 8 | (d[d.length - i] & 255);
    return v == c.getValue();
  }

  static void varint(ByteArrayOutputStream o, int v) {
    while (v > 127) { o.write(v & 127 | 128); v >>>= 7; }
    o.write(v);
  }

  static byte[] wrap(int tag, byte[] body) {
    ByteArrayOutputStream o = new ByteArrayOutputStream();
    o.write(tag); o.write(body.length); o.write(body, 0, body.length);
    return o.toByteArray();
  }

  // announces the face id and its size in KB
  byte[] offer() {
    ByteArrayOutputStream o = new ByteArrayOutputStream();
    byte[] name = wrap(0x0a, String.valueOf(id).getBytes());
    o.write(name, 0, name.length);
    o.write(0x10); varint(o, data.length / 1000);
    o.write(0x18); varint(o, data.length / 1000);
    o.write(0x20); o.write(1);
    byte[] body = wrap(0x3a, wrap(0x22, o.toByteArray()));
    ByteArrayOutputStream m = new ByteArrayOutputStream();
    m.write(1); m.write(0); m.write(8); m.write(0x53); m.write(body, 0, body.length);
    return m.toByteArray();
  }

  int blocks() { return (data.length + BLOCK - 1) / BLOCK; }
  int size() { return Math.min(BLOCK, data.length - block * BLOCK); }
  int frames() { return 1 + (Math.max(0, size() - FIRST) + REST - 1) / REST; }
  byte[] hello() { return new byte[] {0, 0, 0, 0, (byte) frames(), 0}; }

  byte[] frame(int i) { // i counts from 0
    int from = block * BLOCK + (i == 0 ? 0 : FIRST + (i - 1) * REST);
    int head = i == 0 ? 6 : 2;
    int n = Math.min(i == 0 ? FIRST : REST, data.length - from);
    byte[] f = new byte[head + n];
    f[0] = (byte) (i + 1);
    if (i == 0) {
      f[2] = (byte) blocks(); f[3] = (byte) (blocks() >> 8);
      f[4] = (byte) (block + 1); f[5] = (byte) ((block + 1) >> 8);
    }
    System.arraycopy(data, from, f, head, n);
    return f;
  }
}
''')

S = J + 'WatchService.java'
patch(S, '  BluetoothGattCharacteristic f01, f02;\n', '''  BluetoothGattCharacteristic f01, f02, f04;
  Face face;
  final Runnable faceTimeout = () -> faceEnd("Face upload stopped: no reply at step " + (face == null ? "" : face.waiting + ", block " + (face.block + 1)));
''')
patch(S, '            if (u.startsWith("16186f02")) f02 = c;\n', '''            if (u.startsWith("16186f02")) f02 = c;
            if (u.startsWith("16186f04")) f04 = c;
''')
patch(S, '        write(f01, hex("000001000000"));\n', '''        write(f01, hex("000001000000"));
        if (face != null && d.length > 3 && d[2] == 8 && d[3] == 0x53 && face.waiting == 0) {
          if (Arrays.equals(d, hex("010008533a042a020800"))) faceBlock();
          else faceEnd("Watch refused the face");
        }
        if (face != null && d.length > 3 && d[2] == 8 && d[3] == 0x54) faceEnd("Watch face installed");
''')
patch(S, '    } else if (u.startsWith("16186f02") && stage == 1) {', '''    } else if (u.startsWith("16186f04") && face != null) {
      if (face.waiting == 1 && Arrays.equals(d, hex("000001010000"))) {
        face.waiting = 2;
        for (int i = 0; i < face.frames(); i++) write(f04, face.frame(i));
        faceWait();
      } else if (face.waiting == 2 && Arrays.equals(d, hex("000001000000"))) {
        face.block++;
        if (face.block < face.blocks()) faceBlock();
        else { face.waiting = 3; faceWait(); }
      }
    } else if (u.startsWith("16186f02") && stage == 1) {''')
patch(S, '  void keypad(String digits) {', '''  void sendFace(byte[] data, int id) {
    if (!ready || f04 == null) { MainActivity.show("Watch not connected"); return; }
    if (face != null) { MainActivity.show("A face is already uploading"); return; }
    if (!Face.valid(data)) { MainActivity.show("Not a complete face file"); return; }
    face = new Face(data, id);
    messages.add(face.offer());
    faceWait();
    pump();
  }

  void faceWait() { h.removeCallbacks(faceTimeout); h.postDelayed(faceTimeout, 15000); }

  void faceBlock() {
    face.waiting = 1;
    if (face.block % 10 == 0) MainActivity.show("Face " + (100 * face.block / face.blocks()) + "%");
    write(f04, face.hello());
    faceWait();
  }

  void faceEnd(String why) {
    h.removeCallbacks(faceTimeout);
    face = null;
    MainActivity.show(why);
    Apps.log(this, why);
    pump();
  }

  void keypad(String digits) {''')
# hold screen updates while the blocks are moving
patch(S, '    if (!ready || stage != 0) return;\n', '    if (!ready || stage != 0 || (face != null && face.waiting > 0)) return;\n')
patch(S, '    gatt = null; ops.clear(); messages.clear();\n', '    gatt = null; ops.clear(); messages.clear(); face = null;\n')

T = J + 'TestsActivity.java'
patch(T, '    setContentView(l);\n  }\n', '''    MainActivity.button(this, l, "Send watch face file", () ->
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
''')
