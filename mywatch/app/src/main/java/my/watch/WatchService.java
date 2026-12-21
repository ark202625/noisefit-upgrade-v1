package my.watch;
import android.app.*;
import android.bluetooth.*;
import android.bluetooth.le.*;
import android.content.Intent;
import android.os.*;
import java.io.ByteArrayOutputStream;
import java.util.*;

public class WatchService extends Service {
  static WatchService live;
  static final String ADDR = "DA:62:06:34:11:CE";
  final Handler h = new Handler(Looper.getMainLooper());
  final ArrayDeque<Runnable> ops = new ArrayDeque<>();
  final ArrayDeque<byte[]> messages = new ArrayDeque<>();
  BluetoothAdapter bt; BluetoothLeScanner scanner; BluetoothGatt gatt;
  BluetoothGattCharacteristic f01, f02;
  Typer typer;
  boolean busy, ready, redraw;
  byte[] sending; int tries, stage; // 0 idle, 1 sent hello, 2 sent payload

  public IBinder onBind(Intent i) { return null; }

  public int onStartCommand(Intent i, int flags, int id) {
    Bundle result = i == null ? null : i.getBundleExtra("result");
    if (result != null) {
      String out = (result.getString("stdout", "") + " " + result.getString("stderr", "") + " " + result.getString("errmsg", "")).trim();
      if (live != null) live.notifyWatch("Termux", out.isEmpty() ? "Done" : out);
      return START_STICKY;
    }
    if (live != null) return START_STICKY;
    NotificationManager nm = getSystemService(NotificationManager.class);
    nm.createNotificationChannel(new NotificationChannel("w", "Watch", NotificationManager.IMPORTANCE_LOW));
    startForeground(1, new Notification.Builder(this, "w").setSmallIcon(android.R.drawable.stat_sys_data_bluetooth).setContentTitle("Watch link running").build());
    live = this;
    try { typer = new Typer(new Scanner(getAssets().open("words.txt")).nextLine().split(" ")); }
    catch (Exception e) { throw new RuntimeException(e); }
    bt = getSystemService(BluetoothManager.class).getAdapter();
    scan();
    return START_STICKY;
  }

  public void onDestroy() {
    live = null;
    h.removeCallbacksAndMessages(null);
    if (scanner != null && bt.isEnabled()) scanner.stopScan(found);
    if (gatt != null) gatt.close();
  }

  void scan() {
    for (BluetoothDevice d : getSystemService(BluetoothManager.class).getConnectedDevices(BluetoothProfile.GATT))
      if (d.getAddress().equals(ADDR)) { connect(d); return; }
    scanner = bt.getBluetoothLeScanner();
    if (scanner == null) { MainActivity.show("Turn Bluetooth on"); h.postDelayed(this::scan, 3000); return; }
    MainActivity.show("Looking for the watch...");
    scanner.startScan(Collections.singletonList(new ScanFilter.Builder().setDeviceAddress(ADDR).build()),
        new ScanSettings.Builder().setScanMode(ScanSettings.SCAN_MODE_LOW_LATENCY).build(), found);
  }

  final ScanCallback found = new ScanCallback() {
    public void onScanResult(int type, ScanResult r) {
      if (gatt != null) return;
      scanner.stopScan(this);
      connect(r.getDevice());
    }
  };

  void connect(BluetoothDevice d) {
    MainActivity.show("Connecting...");
    gatt = d.connectGatt(this, false, callback, BluetoothDevice.TRANSPORT_LE);
  }

  void reconnect() {
    h.removeCallbacksAndMessages(null);
    if (gatt != null) gatt.close();
    gatt = null; ops.clear(); messages.clear();
    busy = ready = redraw = false; sending = null; stage = 0;
    h.postDelayed(this::scan, 2000);
  }

  static String uuid(String s) { return s + "-0000-1000-8000-00805f9b34fb"; }

  final BluetoothGattCallback callback = new BluetoothGattCallback() {
    public void onConnectionStateChange(BluetoothGatt g, int status, int state) {
      h.post(() -> {
        if (g != gatt) return;
        if (state == BluetoothProfile.STATE_CONNECTED) {
          g.requestConnectionPriority(BluetoothGatt.CONNECTION_PRIORITY_HIGH);
          g.requestMtu(247);
        } else if (state == BluetoothProfile.STATE_DISCONNECTED) reconnect();
      });
    }
    public void onMtuChanged(BluetoothGatt g, int mtu, int status) { g.discoverServices(); }
    public void onServicesDiscovered(BluetoothGatt g, int status) {
      h.post(() -> {
        for (BluetoothGattService s : g.getServices())
          for (BluetoothGattCharacteristic c : s.getCharacteristics()) {
            String u = c.getUuid().toString();
            if (u.startsWith("16186f01")) f01 = c;
            if (u.startsWith("16186f02")) f02 = c;
            if (u.startsWith("16186f0") || u.equals(uuid("0000aa03"))) subscribe(c);
          }
        h.postDelayed(() -> { ready = true; messages.add(hex("0100084432052a03880101")); pump(); }, 2000);
      });
    }
    public void onDescriptorWrite(BluetoothGatt g, BluetoothGattDescriptor d, int s) { h.post(WatchService.this::next); }
    public void onCharacteristicWrite(BluetoothGatt g, BluetoothGattCharacteristic c, int s) { h.post(WatchService.this::next); }
    public void onCharacteristicChanged(BluetoothGatt g, BluetoothGattCharacteristic c) {
      byte[] v = c.getValue().clone();
      String u = c.getUuid().toString();
      h.post(() -> received(u, v));
    }
  };

  void op(Runnable r) { ops.add(r); if (!busy) next(); }
  void next() { Runnable r = ops.poll(); busy = r != null; if (busy) r.run(); }

  void subscribe(BluetoothGattCharacteristic c) {
    op(() -> {
      gatt.setCharacteristicNotification(c, true);
      BluetoothGattDescriptor d = c.getDescriptor(UUID.fromString(uuid("00002902")));
      if (d == null) { next(); return; }
      d.setValue(BluetoothGattDescriptor.ENABLE_NOTIFICATION_VALUE);
      gatt.writeDescriptor(d);
    });
  }

  void write(BluetoothGattCharacteristic c, byte[] v) {
    op(() -> {
      c.setWriteType(BluetoothGattCharacteristic.WRITE_TYPE_NO_RESPONSE);
      c.setValue(v);
      if (!gatt.writeCharacteristic(c)) next();
    });
  }

  static byte[] hex(String s) {
    byte[] b = new byte[s.length() / 2];
    for (int i = 0; i < b.length; i++) b[i] = (byte) Integer.parseInt(s.substring(2 * i, 2 * i + 2), 16);
    return b;
  }

  void received(String u, byte[] d) {
    if (u.startsWith("16186f01")) {
      if (Arrays.equals(d, hex("000000000100"))) write(f01, hex("000001010000"));
      else if (d.length > 1 && d[0] == 1 && d[1] == 0) {
        write(f01, hex("000001000000"));
        if (Arrays.equals(d, hex("010008c0017200"))) { redraw = true; pump(); }
        if (d.length == 9 && Arrays.equals(Arrays.copyOf(d, 8), hex("010008c101720210"))) {
          if ((typer.draft + typer.after).isEmpty() && typer.chosen == null) target = Listener.latest;
          String sent = typer.press(d[8]);
          if (typer.chosen != null) target = typer.chosen;
          if (sent != null) typer.chosen = null;
          if (sent != null) { MainActivity.show("Sent: " + sent); route(sent); }
          redraw = true; pump();
        }
      }
    } else if (u.startsWith("16186f02") && stage == 1) {
      if (Arrays.equals(d, hex("000001010000"))) {
        h.removeCallbacks(timeout);
        stage = 2; write(f02, sending); h.postDelayed(timeout, 5000);
      }
    } else if (u.startsWith("16186f02") && stage == 2) finish();
  }

  // one transfer at a time; only the newest screen text is sent, so fast presses don't pile up
  void pump() {
    if (!ready || stage != 0) return;
    sending = messages.poll();
    if (sending == null) {
      if (!redraw) return;
      redraw = false; sending = screen(typer.line());
    }
    tries = 0; hello();
  }
  void hello() { stage = 1; write(f02, hex("000000000100")); h.postDelayed(timeout, 3000); }
  final Runnable timeout = () -> { if (stage == 1 && ++tries < 8) hello(); else finish(); };
  void finish() {
    h.removeCallbacks(timeout); stage = 0;
    if (tries < 8) MainActivity.show("Connected. Open MUSIC on the watch.");
    pump();
  }

  Listener.Target target;
  String pending;
  int job;

  // "?question" asks the AI, "!command" runs in Termux after "y", anything else replies to a message
  void route(String t) {
    String home = "/data/data/com.termux/files/home/";
    String cmd = pending;
    pending = null;
    if (t.startsWith("@")) {
      String[] part = t.substring(1).split(" ", 2);
      java.util.List<String> hits = new java.util.ArrayList<>();
      for (String name : Listener.chats.keySet())
        if (name.toLowerCase().startsWith(part[0].toLowerCase())) hits.add(0, name);
      if (part.length < 2 || hits.size() != 1) {
        notifyWatch(hits.isEmpty() ? "No such chat" : "Chats", String.join(", ", hits));
        return;
      }
      target = Listener.chats.get(hits.get(0));
      t = part[1].trim();
    }
    if (cmd != null && t.equals("y")) termux("-c", cmd);
    else if (t.startsWith("?")) ask(t.substring(1).trim());
    else if (t.startsWith("!")) {
      pending = t.substring(1).trim();
      notifyWatch("Run it? send y", pending);
    } else if (target == null) notifyWatch("Not sent", "No message to reply to yet");
    else try {
      Bundle b = new Bundle();
      for (RemoteInput r : target.action.getRemoteInputs()) b.putCharSequence(r.getResultKey(), t);
      Intent fill = new Intent();
      RemoteInput.addResultsToIntent(target.action.getRemoteInputs(), fill, b);
      target.action.actionIntent.send(this, 0, fill);
      notifyWatch("Replied to " + target.name, t);
    } catch (Exception e) { notifyWatch("Not sent", "Reply expired"); }
  }

  void ask(String q) {
    String key = getSharedPreferences("ai", MODE_PRIVATE).getString("key", "");
    if (key.isEmpty()) { notifyWatch("AI", "Save your key in the app first"); return; }
    new Thread(() -> {
      String out;
      try {
        java.net.HttpURLConnection c = (java.net.HttpURLConnection) new java.net.URL(
            "https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash-lite:generateContent").openConnection();
        c.setConnectTimeout(15000);
        c.setReadTimeout(30000);
        c.setRequestProperty("x-goog-api-key", key);
        c.setRequestProperty("Content-Type", "application/json");
        c.setDoOutput(true);
        String body = new org.json.JSONObject().put("contents", new org.json.JSONArray().put(new org.json.JSONObject()
            .put("parts", new org.json.JSONArray().put(new org.json.JSONObject().put("text", "Answer in under 100 characters: " + q))))).toString();
        c.getOutputStream().write(body.getBytes("UTF-8"));
        if (c.getResponseCode() != 200) out = "Error " + c.getResponseCode();
        else {
          java.util.Scanner s = new java.util.Scanner(c.getInputStream(), "UTF-8").useDelimiter("\\A");
          out = new org.json.JSONObject(s.next()).getJSONArray("candidates").getJSONObject(0)
              .getJSONObject("content").getJSONArray("parts").getJSONObject(0).getString("text").trim();
        }
      } catch (Exception e) { out = "No answer. Check internet."; }
      String answer = out;
      h.post(() -> { if (live != null) live.notifyWatch("AI", answer); });
    }).start();
  }

  void termux(String... args) {
    try {
      PendingIntent back = PendingIntent.getService(this, ++job, new Intent(this, WatchService.class).setData(android.net.Uri.parse("job:" + System.nanoTime())),
          PendingIntent.FLAG_ONE_SHOT | PendingIntent.FLAG_MUTABLE);
      Intent i = new Intent("com.termux.RUN_COMMAND").setClassName("com.termux", "com.termux.app.RunCommandService");
      i.putExtra("com.termux.RUN_COMMAND_PATH", "/data/data/com.termux/files/usr/bin/bash");
      i.putExtra("com.termux.RUN_COMMAND_ARGUMENTS", args);
      i.putExtra("com.termux.RUN_COMMAND_BACKGROUND", true);
      i.putExtra("com.termux.RUN_COMMAND_PENDING_INTENT", back);
      startForegroundService(i);
    } catch (Exception e) { notifyWatch("Termux failed", String.valueOf(e.getMessage())); }
  }

  static String cut(String s, int max) {
    while (s.getBytes().length > max) s = s.substring(0, s.length() - 1);
    return s;
  }

  void notifyWatch(String from, String text) {
    from = cut(from, 24);
    text = cut(text, 120);
    byte[] inner = join(field(1, "whats app"), field(2, "com.whatsapp"), field(3, from), field(4, text), field(5, "t"));
    messages.add(join(hex("010008"), varint(179), field(13, field(2, inner))));
    pump();
  }
  byte[] screen(String title) {
    byte[] inner = join(hex("0802"), field(2, title), hex("2808300f380040005001"));
    return join(hex("010008"), varint(195), field(14, field(1, inner)));
  }
  static byte[] varint(int n) {
    ByteArrayOutputStream o = new ByteArrayOutputStream();
    while (n > 127) { o.write((n & 127) | 128); n >>= 7; }
    o.write(n);
    return o.toByteArray();
  }
  static byte[] join(byte[]... parts) {
    ByteArrayOutputStream o = new ByteArrayOutputStream();
    for (byte[] p : parts) o.write(p, 0, p.length);
    return o.toByteArray();
  }
  static byte[] field(int n, byte[] d) { return join(varint(n << 3 | 2), varint(d.length), d); }
  static byte[] field(int n, String s) { return field(n, s.getBytes()); }
}
