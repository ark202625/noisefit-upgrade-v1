package my.watch;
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
