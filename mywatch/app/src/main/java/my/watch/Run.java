package my.watch;
import android.content.*;
import java.util.Random;

// side-scrolling jumper on one line: . ground, o coin, ^ spike, E enemy, F flag
class Run {
  static String map, msg = "";
  static boolean flashed;
  static int level, pos, lives, coins;

  static SharedPreferences prefs(Context c) { return c.getSharedPreferences("run", 0); }

  static void build() {
    Random r = new Random(level * 7919L);
    StringBuilder b = new StringBuilder("...");
    while (b.length() < 30 + level * 5) {
      int k = r.nextInt(10);
      if (k < 3) b.append(k == 0 ? "^.." : "E..");  // hazards always have safe ground after them
      else b.append(k < 5 ? 'o' : '.');
    }
    map = b.append("..F").toString();
  }

  static void open(Context c) {
    SharedPreferences p = prefs(c);
    level = p.getInt("level", 1);
    pos = p.getInt("pos", 0);
    lives = p.getInt("lives", 3);
    coins = p.getInt("coins", 0);
    build();
    String taken = p.getString("map", map);
    if (taken.length() == map.length()) map = taken;
    msg = "";
  }

  static void take(int i) {
    if (map.charAt(i) == 'o') { coins++; map = map.substring(0, i) + "." + map.substring(i + 1); }
  }

  // next = step, previous = step back, play = jump two tiles
  static void press(Context c, int code) {
    boolean jump = code == 1 || code == 2;
    msg = "";
    int to = jump ? pos + 2 : code == 4 ? pos + 1 : pos - 1;
    to = Math.max(0, Math.min(map.length() - 1, to));
    if (jump) take(Math.min(pos + 1, map.length() - 1));
    char at = map.charAt(to);
    if (at == '^' || (at == 'E' && !jump)) {
      msg = "OUCH ";
      if (--lives == 0) { msg = "GAME OVER "; level = 1; coins = 0; lives = 3; pos = 0; build(); }
    } else {
      pos = to;
      if (at == 'E') { coins += 2; map = map.substring(0, to) + "." + map.substring(to + 1); msg = "STOMP "; }
      take(to);
      if (at == 'F') { level++; pos = 0; build(); msg = "CLEAR! "; }
    }
    prefs(c).edit().putInt("level", level).putInt("pos", pos).putInt("lives", lives).putInt("coins", coins).putString("map", map).apply();
  }

  static String line() {
    if (!msg.isEmpty()) { String m = msg.trim(); msg = ""; flashed = true; return m; }
    String s = "L" + level + " x" + lives + " $" + coins + " @" + map.substring(Math.min(pos + 1, map.length()));
    return s.substring(0, Math.min(26, s.length()));
  }
}
