package my.watch;
import java.io.ByteArrayOutputStream;
import java.util.*;
import java.util.zip.CRC32;

// Java port of picture.py
class FaceBuilder {
  static int u16(byte[] b, int p) { return (b[p] & 255) | (b[p + 1] & 255) << 8; }
  static int u32(byte[] b, int p) { return u16(b, p) | u16(b, p + 2) << 16; }
  static void put32(byte[] b, int p, int v) { for (int i = 0; i < 4; i++) b[p + i] = (byte) (v >>> 8 * i); }

  static class Lzo {
    byte[] s, o = new byte[8192];
    int ip, n;
    int next() { return s[ip++] & 255; }
    int length(int t, int base) {
      if (t != 0) return t;
      int k = 0;
      while (s[ip] == 0) { k += 255; ip++; }
      return k + base + next();
    }
    void add(byte b) { if (n == o.length) o = Arrays.copyOf(o, n * 2); o[n++] = b; }
    void lit(int c) { while (c-- > 0) add(s[ip++]); }
    void match(int d, int c) {
      if (d <= 0 || d > n) throw new IllegalArgumentException("Bad face data");
      while (c-- > 0) add(o[n - d]);
    }
    byte[] unpack(byte[] src) {
      s = src;
      int state = 0;
      if ((s[0] & 255) > 17) { int t = next() - 17; lit(t); state = Math.min(t, 4); }
      while (true) {
        int t = next(), nx;
        if (t < 16) {
          if (state == 0) { lit(length(t, 15) + 3); state = 4; continue; }
          if (state < 4) match((t >> 2) + (next() << 2) + 1, 2);
          else match((t >> 2) + (next() << 2) + 2049, 3);
          nx = t & 3;
        } else if (t >= 64) {
          match(((t >> 2) & 7) + (next() << 3) + 1, (t >> 5) + 1);
          nx = t & 3;
        } else if (t >= 32) {
          int c = length(t & 31, 31) + 2, a = next(), b = next();
          match((a >> 2) + (b << 6) + 1, c);
          nx = a & 3;
        } else {
          int h = (t & 8) << 11, c = length(t & 7, 7) + 2, a = next(), b = next();
          int d = h + (a >> 2) + (b << 6);
          if (d == 0) return Arrays.copyOf(o, n);
          match(d + 16384, c);
          nx = a & 3;
        }
        lit(nx);
        state = nx;
      }
    }
  }

  static byte[] lzo(byte[] data) {
    byte[] o = new byte[data.length * 2 + 16];
    Map<Integer, Integer> seen = new HashMap<>();
    int n = 0, i = 0, start = 0, last = -1;
    while (true) {
      Integer j = null;
      boolean end = i + 3 > data.length;
      if (!end) {
        int key = (data[i] & 255) | (data[i + 1] & 255) << 8 | (data[i + 2] & 255) << 16;
        j = seen.put(key, i);
        if (j == null || i - j > 16384) { i++; continue; }
      }
      int c = (end ? data.length : i) - start;
      if (c > 0) {
        if (n == 0 && c <= 238) o[n++] = (byte) (17 + c);
        else if (c <= 3) o[last] |= c;
        else if (c <= 18) o[n++] = (byte) (c - 3);
        else {
          o[n++] = 0;
          int m = c - 18;
          while (m > 255) { o[n++] = 0; m -= 255; }
          o[n++] = (byte) m;
        }
        System.arraycopy(data, start, o, n, c);
        n += c;
      }
      if (end) break;
      int len = 3;
      while (i + len < data.length && data[j + len] == data[i + len]) len++;
      if (len - 2 <= 31) o[n++] = (byte) (32 | (len - 2));
      else {
        o[n++] = 32;
        int m = len - 33;
        while (m > 255) { o[n++] = 0; m -= 255; }
        o[n++] = (byte) m;
      }
      last = n;
      int d = (i - j - 1) << 2;
      o[n++] = (byte) d;
      o[n++] = (byte) (d >> 8);
      i += len;
      start = i;
    }
    o[n++] = 0x11; o[n++] = 0; o[n++] = 0;
    return Arrays.copyOf(o, n);
  }

  static byte[] unpack(byte[] f) {
    int count = u16(f, 0x2e), p = f.length - 4;
    for (int i = 0; i < count; i++) p -= u16(f, 0x30 + 2 * i) & 0x7fff;
    ByteArrayOutputStream raw = new ByteArrayOutputStream();
    for (int i = 0; i < count; i++) {
      int len = u16(f, 0x30 + 2 * i) & 0x7fff;
      byte[] part = new Lzo().unpack(Arrays.copyOfRange(f, p, p + len));
      raw.write(part, 0, part.length);
      p += len;
    }
    return raw.toByteArray();
  }

  // px: 240*280 ARGB pixels
  static byte[] picture(int[] px) {
    int[] v = new int[px.length];
    for (int i = 0; i < v.length; i++) v[i] = (px[i] >> 8 & 0xf800) | (px[i] >> 5 & 0x7e0) | (px[i] >> 3 & 31);
    byte[] table = new byte[280 * 4];
    ByteArrayOutputStream rows = new ByteArrayOutputStream();
    for (int y = 0; y < 280; y++) {
      int at = rows.size(), i = y * 240, e = i + 240;
      while (i < e) {
        int c = 1;
        while (i + c < e && c < 127 && v[i + c] == v[i]) c++;
        if (c > 2) { rows.write(0x80 | c); pixel(rows, v[i]); }
        else {
          int j = i;
          while (j < e && j - i < 127 && !(j + 2 < e && v[j] == v[j + 1] && v[j + 1] == v[j + 2])) j++;
          c = j - i;
          rows.write(c);
          for (int k = i; k < j; k++) pixel(rows, v[k]);
        }
        i += c;
      }
      put32(table, y * 4, 280 * 4 + at | (rows.size() - at) << 21);
    }
    byte[] r = rows.toByteArray(), out = Arrays.copyOf(table, table.length + r.length);
    System.arraycopy(r, 0, out, table.length, r.length);
    return out;
  }
  static void pixel(ByteArrayOutputStream o, int v) { o.write(255); o.write(v >> 8); o.write(v); }

  static byte[] build(byte[] face, int[] px) {
    byte[] raw = unpack(face);
    int base = u32(raw, 0x59), rec = base + 0x70, off = u32(raw, rec + 11);
    if (u16(raw, rec + 5) != 240 || u16(raw, rec + 7) != 280 || base + off + u32(raw, rec + 15) != raw.length - 4)
      throw new IllegalArgumentException("This base face has another layout");
    byte[] pic = picture(px), r = Arrays.copyOf(raw, base + off + pic.length + 4);
    System.arraycopy(pic, 0, r, base + off, pic.length);
    System.arraycopy(raw, raw.length - 4, r, r.length - 4, 4);
    put32(r, rec + 15, pic.length);
    put32(r, 0x5d, off + pic.length);
    int count = (r.length + 4095) / 4096;
    byte[] table = new byte[count * 2];
    ByteArrayOutputStream body = new ByteArrayOutputStream();
    for (int i = 0; i < count; i++) {
      byte[] c = lzo(Arrays.copyOfRange(r, i * 4096, Math.min(r.length, (i + 1) * 4096)));
      table[2 * i] = (byte) c.length;
      table[2 * i + 1] = (byte) (c.length >> 8 | 0x80);
      body.write(c, 0, c.length);
    }
    int head = 0x30 + table.length, total = head + body.size();
    byte[] out = Arrays.copyOf(face, total + 4);
    put32(out, 0x1a, r.length);
    put32(out, 0x22, body.size());
    out[0x2e] = (byte) count;
    out[0x2f] = (byte) (count >> 8);
    System.arraycopy(table, 0, out, 0x30, table.length);
    System.arraycopy(body.toByteArray(), 0, out, head, body.size());
    put32(out, 0x12, total + 4 - 26);
    CRC32 crc = new CRC32();
    crc.update(out, 0, total);
    put32(out, total, (int) crc.getValue());
    return out;
  }
}
