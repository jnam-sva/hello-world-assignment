// Plant Sensor — reads soil moisture, decides the plant's state, and sends it to the laptop (Python)
// Hello World final project. No LEDs, no sound: the plant's voice is made on the laptop.
//
// The state logic is taken unchanged from my Physical Computing project
// (pcomp/Plant Care/plant_mood_arduino/plant_emotion.ino). If a threshold changes there, change it here too.
// No extra library is needed.
//
// Wiring
//   Sensor VCC → 5V,  Sensor GND → GND,  Sensor AOUT → A0
//
// States
//   0 Dry           moisture below 49%, back to Good at 55%
//   1 Good          between Dry and Soggy
//   2 Just watered  moisture rose 8% or more within 3 s; lasts 10 s
//   3 Soggy         83% or more, held for 10 s (not right after watering)
//   4 Reading       8 s at startup, and 3 s after watering before Just watered
//
// Lines sent to the laptop (9600 baud)
//   "C,state,moisture"  when the state changes → Python asks the model for a line
//   "S,state,moisture"  every 0.25 s          → current state and moisture
// Quit the Arduino IDE (Serial Monitor) before running the Python program.

const int SENSOR_PIN = A0;

// ★ Calibration  set DEBUG to true, check the raw values in the Serial Monitor, and enter them here
const int DRY_VALUE = 600;   // raw sensor value at the dry end
const int WET_VALUE = 350;   // raw sensor value at the wet end

// ★ Thresholds between states (%)
const int DRY_MAX = 52;      // Dry starts below 49 (52 - MARGIN), returns to Good at 55 (52 + MARGIN)
const int WET_MIN = 80;      // Soggy line is 83 (80 + MARGIN), returns to Good below 77 (80 - MARGIN)
const int MARGIN  = 3;       // buffer so the state doesn't flicker near a threshold

// ★ Soggy only when the soil STAYS wet (fresh water always reads high at first)
// Timeline after watering  Reading 3 s → Just watered 10 s → Good 30 s → Soggy (if still wet)
const unsigned long WATER_SETTLE_MS = 30000;  // ★ after Just watered ENDS, wait 30 s before Soggy can appear
const unsigned long SOGGY_HOLD_MS   = 10000;  // ★ must stay above the Soggy line for 10 s

// ★ Detecting the moment of watering
const int WATER_JUMP = 8;                   // rise of this much (%) within 3 s = "just watered"

// ★ Timing
const unsigned long PROCESSING_MS   = 8000;    // ★ Reading at startup (8 s)
const unsigned long WATER_READ_MS   = 3000;    // ★ Reading after watering, before Just watered (3 s)
const unsigned long CELEBRATE_MS    = 10000;   // Just watered lasts 10 s

const bool DEBUG = false;    // true = print human-readable raw values (must be false when running Python)

enum { DRY = 0, GOOD = 1, WATERED = 2, SOGGY = 3, PROCESSING = 4 };

int baseState = GOOD;        // soil state (Dry / Good / Soggy)
int state = PROCESSING;      // state sent to the laptop
int moisture = 50;
float smoothRaw = -1;
unsigned long bootTime = 0;
unsigned long processingEnd = 0;   // when the current Reading state ends
bool wateredNext = false;          // true = show Just watered after Reading
unsigned long settleUntil = 0;     // no Soggy before this time (set when watered)
unsigned long highSince = 0;       // when moisture went above the Soggy line (0 = not above)
unsigned long lastRead = 0;
unsigned long lastStatus = 0;
unsigned long celebrateStart = 0;

// Moisture history for the last 3 seconds (one sample every 0.5 s, 6 slots)
int history[6];
int histIndex = 0;
unsigned long lastHist = 0;

const char* stateName() {
  if (state == DRY) return "DRY";
  if (state == GOOD) return "GOOD";
  if (state == WATERED) return "WATERED";
  if (state == SOGGY) return "SOGGY";
  return "PROCESSING";
}

// Read the sensor and average slowly (so the value doesn't jump around)
void readSensor() {
  int raw = analogRead(SENSOR_PIN);
  if (smoothRaw < 0) smoothRaw = raw;
  smoothRaw += (raw - smoothRaw) * 0.05;
  moisture = constrain(map((int)smoothRaw, DRY_VALUE, WET_VALUE, 0, 100), 0, 100);
}

// Soggy is confirmed only if the soil has stayed wet for a while,
// and not right after watering
bool soggyConfirmed() {
  unsigned long now = millis();
  if (moisture >= WET_MIN + MARGIN) {
    if (highSince == 0) highSince = now;
  } else {
    highSince = 0;
  }
  bool settled = (long)(now - settleUntil) >= 0;
  bool heldLongEnough = highSince != 0 && now - highSince >= SOGGY_HOLD_MS;
  return settled && heldLongEnough;
}

// Decide the soil state (with a buffer so it doesn't flicker near thresholds)
void updateBaseState() {
  bool soggy = soggyConfirmed();
  // Never become Soggy while the sensor is reading or the plant is celebrating
  if (state == PROCESSING || state == WATERED) soggy = false;
  if (baseState == DRY) {
    if (moisture >= DRY_MAX + MARGIN) baseState = GOOD;
  } else if (baseState == SOGGY) {
    if (moisture < WET_MIN - MARGIN) baseState = GOOD;
  } else {
    if (moisture < DRY_MAX - MARGIN) baseState = DRY;
    else if (soggy) baseState = SOGGY;
  }
}

void resetHistory() {
  for (int i = 0; i < 6; i++) history[i] = moisture;
}

// If moisture jumped up compared to 3 seconds ago, it was just watered
bool justWatered() {
  int oldest = history[histIndex];
  return moisture - oldest >= WATER_JUMP;
}

void sendLine(char type) {
  if (DEBUG) {
    Serial.print(type);
    Serial.print("  raw ");
    Serial.print((int)smoothRaw);
    Serial.print("  moisture ");
    Serial.print(moisture);
    Serial.print("  state ");
    Serial.println(stateName());
    return;
  }
  Serial.print(type);
  Serial.print(',');
  Serial.print(state);
  Serial.print(',');
  Serial.println(moisture);
}

void updateState() {
  int before = state;
  unsigned long now = millis();

  updateBaseState();

  if (state == PROCESSING) {
    // The sensor is reading. When it's done, show the result
    if ((long)(now - processingEnd) >= 0) {
      if (wateredNext) {
        state = WATERED;
        celebrateStart = now;
        wateredNext = false;
      } else {
        state = baseState;
      }
      resetHistory();   // don't mistake the settling for another watering
    }
  } else if (state == WATERED) {
    // After 10 s of celebrating, return to the soil state
    if (now - celebrateStart >= CELEBRATE_MS) {
      // Start the drain timer from HERE, so Good always shows for a while first
      settleUntil = now + WATER_SETTLE_MS;
      highSince = 0;
      if (baseState == SOGGY) baseState = GOOD;
      state = baseState;
    }
  } else if (justWatered()) {
    // Water detected → read for a few seconds first, then celebrate
    state = PROCESSING;
    processingEnd = now + WATER_READ_MS;
    wateredNext = true;
    // Block Soggy for the whole celebration (it is pushed further back when Just watered ends)
    settleUntil = now + WATER_READ_MS + CELEBRATE_MS + WATER_SETTLE_MS;
    highSince = 0;
    if (baseState == SOGGY) baseState = GOOD;
    resetHistory();     // don't react twice to the same watering
  } else {
    state = baseState;
  }

  if (state != before) {
    sendLine('C');      // tell the laptop the state changed
  }
}

void setup() {
  Serial.begin(9600);

  readSensor();
  resetHistory();
  updateBaseState();
  bootTime = millis();
  processingEnd = bootTime + PROCESSING_MS;
  state = PROCESSING;
}

void loop() {
  unsigned long now = millis();

  if (now - lastRead >= 100) {
    lastRead = now;
    readSensor();
    updateState();
  }

  // Record moisture every 0.5 s (for detecting watering)
  if (now - lastHist >= 500) {
    lastHist = now;
    history[histIndex] = moisture;
    histIndex = (histIndex + 1) % 6;
  }

  // Send the current state and moisture every 0.25 s
  if (now - lastStatus >= 250) {
    lastStatus = now;
    sendLine('S');
  }

  delay(10);
}
