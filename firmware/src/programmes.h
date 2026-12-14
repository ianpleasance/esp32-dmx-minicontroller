#pragma once
// Stored programmes: JSON files on LittleFS, compiled into a time-sorted op list and
// played by progTick() (call it from loop()). Also contains the weekly scheduler.
//
// Needs from main.cpp (declared before including this file):
//   dmxData[][], MAX_UNIVERSES, DMX_SLOTS, validUniverse(), setChannel()
#include <LittleFS.h>
#include <vector>
#include <algorithm>
#include <time.h>

#define PROG_MAX_BYTES  16384    // max size of one programme file
#define PROG_MAX_OPS    600
#define SCHED_MAX       24

// ---------------------------------------------------------------- compiled programme
struct ChVal { uint16_t ch; uint8_t v; };
enum OpKind : uint8_t { OP_SET, OP_FADE, OP_BLACKOUT };
struct Op {
  uint32_t t;            // start time, ms from programme start
  OpKind kind;
  int8_t u;              // universe, -1 = all (blackout only)
  uint32_t dur;          // fade duration ms
  std::vector<ChVal> cv;
};
struct Prog {
  String name;
  bool loop = false;
  bool blackoutEnd = true;       // onEnd: "blackout" (default) or "hold"
  uint32_t duration = 0;         // ms, at least as long as the last op finishes
  std::vector<Op> ops;
};
struct Fade { uint8_t u; uint16_t ch; uint8_t from, to; uint32_t t0, dur; };

static Prog cur;
static bool progRunning = false;
static uint32_t progStart = 0;
static size_t progNext = 0;
static std::vector<Fade> fades;

static bool validProgName(const String& n) {
  if (n.length() < 1 || n.length() > 32) return false;
  for (size_t i = 0; i < n.length(); i++) {
    char c = n[i];
    if (!(isalnum((unsigned char)c) || c == '_' || c == '-')) return false;
  }
  return !(n == "status" || n == "stop");
}
static String progPath(const String& n) { return "/p_" + n + ".json"; }

// ---------------------------------------------------------------- compile JSON -> Prog
static bool parseChMap(JsonObjectConst o, Op& op, String& err) {
  for (JsonPairConst kv : o) {
    int ch = String(kv.key().c_str()).toInt();
    int v = kv.value().as<int>();
    if (ch < 1 || ch > DMX_SLOTS) { err = "channel out of range 1-512"; return false; }
    if (!kv.value().is<int>() || v < 0 || v > 255) { err = "value must be integer 0-255"; return false; }
    op.cv.push_back({(uint16_t)ch, (uint8_t)v});
  }
  return true;
}

static bool compileProgramme(JsonDocument& doc, Prog& p, String& err) {
  if (!doc.is<JsonObject>()) { err = "programme must be a JSON object"; return false; }
  p.loop = doc["loop"] | false;
  const char* onEnd = doc["onEnd"] | "blackout";
  if (!strcmp(onEnd, "hold")) p.blackoutEnd = false;
  else if (!strcmp(onEnd, "blackout")) p.blackoutEnd = true;
  else { err = "onEnd must be \"hold\" or \"blackout\""; return false; }
  if (!doc["steps"].is<JsonArray>()) { err = "steps array required"; return false; }

  uint32_t last = 0;
  for (JsonObjectConst s : doc["steps"].as<JsonArrayConst>()) {
    if (p.ops.size() >= PROG_MAX_OPS) { err = "too many steps"; return false; }
    if (!s["t"].is<uint32_t>()) { err = "every step needs integer t (ms)"; return false; }
    Op op; op.t = s["t"]; op.dur = 0; op.u = 0;
    const char* d = s["do"] | "";
    if (!strcmp(d, "set")) op.kind = OP_SET;
    else if (!strcmp(d, "fade")) op.kind = OP_FADE;
    else if (!strcmp(d, "blackout")) op.kind = OP_BLACKOUT;
    else { err = "step 'do' must be set, fade or blackout"; return false; }

    if (op.kind == OP_BLACKOUT) {
      if (s["u"].is<const char*>() && !strcmp(s["u"].as<const char*>(), "all")) op.u = -1;
      else if (s["u"].is<int>() && validUniverse(s["u"].as<int>())) op.u = s["u"];
      else if (s["u"].isNull()) op.u = -1;
      else { err = "blackout u must be a universe number or \"all\""; return false; }
    } else {
      if (!s["u"].is<int>() || !validUniverse(s["u"].as<int>())) { err = "step needs valid universe u"; return false; }
      op.u = s["u"];
      if (s["ch"].is<JsonObjectConst>()) {
        if (!parseChMap(s["ch"].as<JsonObjectConst>(), op, err)) return false;
      } else if (s["data"].is<JsonArrayConst>()) {
        int c = s["start"] | 1;
        for (JsonVariantConst v : s["data"].as<JsonArrayConst>()) {
          if (c < 1 || c > DMX_SLOTS || !v.is<int>() || v.as<int>() < 0 || v.as<int>() > 255) { err = "bad data array"; return false; }
          op.cv.push_back({(uint16_t)c++, (uint8_t)v.as<int>()});
        }
      } else { err = "set/fade needs \"ch\" object or \"start\"+\"data\""; return false; }
      if (op.cv.empty()) { err = "step has no channels"; return false; }
      if (op.kind == OP_FADE) {
        if (!s["ms"].is<uint32_t>()) { err = "fade needs integer ms"; return false; }
        op.dur = s["ms"];
      }
    }
    last = max(last, op.t + op.dur);
    p.ops.push_back(std::move(op));
  }
  std::stable_sort(p.ops.begin(), p.ops.end(), [](const Op& a, const Op& b) { return a.t < b.t; });
  uint32_t dur = doc["duration"] | 0;
  p.duration = max(dur, last);
  if (p.loop && p.duration < 100) { err = "looping programme needs duration >= 100 ms"; return false; }
  return true;
}

// ---------------------------------------------------------------- runner
static void dropFades(int u, int ch /* -1 = whole universe, -2 = all */) {
  fades.erase(std::remove_if(fades.begin(), fades.end(), [&](const Fade& f) {
    return ch == -2 || (f.u == u && (ch == -1 || f.ch == ch));
  }), fades.end());
}

static void execOp(const Op& op, uint32_t nominalStart) {
  switch (op.kind) {
    case OP_SET:
      for (auto& c : op.cv) { dropFades(op.u, c.ch); setChannel(op.u, c.ch, c.v); }
      break;
    case OP_FADE:
      for (auto& c : op.cv) {
        dropFades(op.u, c.ch);
        fades.push_back({(uint8_t)op.u, c.ch, dmxData[op.u][c.ch], c.v, nominalStart, op.dur});
      }
      break;
    case OP_BLACKOUT:
      if (op.u < 0) { dropFades(0, -2); for (int u = 0; u < MAX_UNIVERSES; u++) memset(&dmxData[u][1], 0, DMX_SLOTS); }
      else { dropFades(op.u, -1); memset(&dmxData[op.u][1], 0, DMX_SLOTS); }
      break;
  }
}

static void progBlackoutAll() {
  fades.clear();
  for (int u = 0; u < MAX_UNIVERSES; u++) memset(&dmxData[u][1], 0, DMX_SLOTS);
}

static void progStop(bool blackout) {
  if (!progRunning && !blackout) return;
  progRunning = false;
  fades.clear();
  if (blackout) progBlackoutAll();
}

static bool progLoadFile(const String& name, Prog& p, String& err) {
  File f = LittleFS.open(progPath(name), "r");
  if (!f) { err = "no such programme"; return false; }
  JsonDocument doc;
  DeserializationError e = deserializeJson(doc, f);
  f.close();
  if (e) { err = String("stored file invalid: ") + e.c_str(); return false; }
  if (!compileProgramme(doc, p, err)) return false;
  p.name = name;
  return true;
}

static bool progStartByName(const String& name, String& err) {
  if (!validProgName(name)) { err = "invalid programme name"; return false; }
  Prog p;
  if (!progLoadFile(name, p, err)) return false;
  fades.clear();
  cur = std::move(p);
  progNext = 0;
  progStart = millis();
  progRunning = true;
  Serial.printf("Programme '%s' started (%u ms%s)\n", name.c_str(), (unsigned)cur.duration, cur.loop ? ", loop" : "");
  return true;
}

static void progTick() {
  // fades are processed continuously, including while the end of the programme is awaited
  if (!progRunning) return;
  uint32_t now = millis();
  uint32_t el = now - progStart;
  while (progNext < cur.ops.size() && cur.ops[progNext].t <= el) {
    execOp(cur.ops[progNext], progStart + cur.ops[progNext].t);
    progNext++;
  }
  for (size_t i = 0; i < fades.size();) {
    Fade& f = fades[i];
    uint32_t fe = now - f.t0;
    if (fe >= f.dur) { setChannel(f.u, f.ch, f.to); fades.erase(fades.begin() + i); continue; }
    setChannel(f.u, f.ch, f.from + ((int)f.to - (int)f.from) * (int)fe / (int)f.dur);
    i++;
  }
  if (el >= cur.duration && progNext >= cur.ops.size() && fades.empty()) {
    if (cur.loop) { progStart += cur.duration; progNext = 0; }
    else {
      progRunning = false;
      if (cur.blackoutEnd) progBlackoutAll();
      Serial.printf("Programme '%s' finished\n", cur.name.c_str());
    }
  }
}

// ---------------------------------------------------------------- listing / seeding
static std::vector<String> progList() {
  std::vector<String> out;
  File root = LittleFS.open("/");
  for (File f = root.openNextFile(); f; f = root.openNextFile()) {
    String n = f.name();
    if (n.startsWith("/")) n = n.substring(1);
    if (n.startsWith("p_") && n.endsWith(".json")) out.push_back(n.substring(2, n.length() - 5));
  }
  std::sort(out.begin(), out.end());
  return out;
}

static bool writeFileAtomic(const String& path, const String& data) {
  String tmp = path + ".tmp";
  File f = LittleFS.open(tmp, "w");
  if (!f) return false;
  size_t w = f.print(data);
  f.close();
  if (w != data.length()) { LittleFS.remove(tmp); return false; }
  LittleFS.remove(path);
  return LittleFS.rename(tmp, path);
}

// ---------------------------------------------------------------- scheduler
struct SchedEntry {
  String id, action, programme;
  uint8_t hour, minute;
  uint8_t dayMask;        // bit0 = Sunday ... bit6 = Saturday
  bool enabled;
};
static std::vector<SchedEntry> sched;
static const char* DAY_NAMES[7] = {"sun", "mon", "tue", "wed", "thu", "fri", "sat"};
#define SCHED_FILE "/schedule.json"

static bool parseSchedule(JsonDocument& doc, std::vector<SchedEntry>& out, String& err) {
  if (!doc["entries"].is<JsonArray>()) { err = "entries array required"; return false; }
  for (JsonObjectConst e : doc["entries"].as<JsonArrayConst>()) {
    if (out.size() >= SCHED_MAX) { err = "too many entries"; return false; }
    SchedEntry s;
    s.id = e["id"] | "";
    s.action = e["action"] | "run";
    s.programme = e["programme"] | "";
    s.enabled = e["enabled"] | true;
    if (s.action != "run" && s.action != "stop" && s.action != "blackout") { err = "action must be run, stop or blackout"; return false; }
    if (s.action == "run" && !validProgName(s.programme)) { err = "run entries need a valid programme name"; return false; }
    const char* t = e["time"] | "";
    int h = -1, m = -1;
    if (strlen(t) != 5 || t[2] != ':' || sscanf(t, "%d:%d", &h, &m) != 2 || h < 0 || h > 23 || m < 0 || m > 59) { err = "time must be HH:MM (24h)"; return false; }
    s.hour = h; s.minute = m;
    s.dayMask = 0;
    if (e["days"].isNull()) s.dayMask = 0x7F;
    else if (e["days"].is<JsonArrayConst>()) {
      for (const char* d : e["days"].as<JsonArrayConst>()) {
        bool ok = false;
        for (int i = 0; i < 7; i++) if (d && !strcasecmp(d, DAY_NAMES[i])) { s.dayMask |= 1 << i; ok = true; }
        if (!ok) { err = "days must be sun,mon,tue,wed,thu,fri,sat"; return false; }
      }
    } else { err = "days must be an array"; return false; }
    if (s.dayMask == 0) { err = "days must not be empty"; return false; }
    out.push_back(s);
  }
  return true;
}

static void scheduleLoad() {
  sched.clear();
  File f = LittleFS.open(SCHED_FILE, "r");
  if (!f) return;
  JsonDocument doc;
  if (!deserializeJson(doc, f)) { String err; parseSchedule(doc, sched, err); }
  f.close();
}

static bool timeSynced(struct tm& ti) {
  return getLocalTime(&ti, 0);   // false until SNTP has set the clock
}

static void scheduleTick() {
  static uint32_t lastCheck = 0;
  static int32_t lastKey = -1;
  if (millis() - lastCheck < 1000) return;
  lastCheck = millis();
  struct tm ti;
  if (!timeSynced(ti)) return;
  int32_t key = (ti.tm_year * 366 + ti.tm_yday) * 1440 + ti.tm_hour * 60 + ti.tm_min;
  if (key == lastKey) return;
  lastKey = key;
  for (auto& s : sched) {
    if (!s.enabled || s.hour != ti.tm_hour || s.minute != ti.tm_min || !(s.dayMask & (1 << ti.tm_wday))) continue;
    Serial.printf("Schedule '%s': %s %s\n", s.id.c_str(), s.action.c_str(), s.programme.c_str());
    if (s.action == "run") { String err; if (!progStartByName(s.programme, err)) Serial.printf("  failed: %s\n", err.c_str()); }
    else progStop(true);   // "stop" and "blackout" both stop and black out
  }
}
