#!/usr/bin/env bash
set -e

# Apply patch to pitchwiz/plotter.py to add logging, error handling,
# and individual‐semitone ticks between C1–C5.
patch -p0 << 'EOF'
*** Begin Patch
*** Update File: pitchwiz/plotter.py
@@
-import matplotlib.pyplot as plt
-import time
-import math
-from .note_utils import midi_to_note_name
+import matplotlib.pyplot as plt
+import time
+import math
+import logging
+from .note_utils import midi_to_note_name
@@ class PitchPlotter:
-        self.line, = self.ax.plot([], [], lw=2)
-        self.start_time = None
+        self.line, = self.ax.plot([], [], lw=2)
+        self.start_time = None
+        self.logger = logging.getLogger(__name__)
@@ def update(self, pitch, midi):
-        now = time.time()
-        if self.start_time is None:
-            self.start_time = now
-        t = now - self.start_time
-
-        self.xdata.append(t)
-        self.ydata.append(midi if midi is not None else float('nan'))
-
-        # Keep last 10 seconds
-        while self.xdata and (self.xdata[-1] - self.xdata[0] > 10):
-            self.xdata.pop(0)
-            self.ydata.pop(0)
-
-        # 2-octave sliding window (C1–C5)
-        if midi is not None:
-            half = 12.0
-            low_f = max(24.0, midi - half)
-            high_f = min(72.0, midi + half)
-            if low_f >= high_f:
-                low_f, high_f = 24.0, 72.0
-        else:
-            low_f, high_f = 24.0, 72.0
-
-        # Compute C-note ticks (every 12 semitones)
-        first_C = int(math.ceil(low_f / 12.0) * 12)
-        last_C  = int(math.floor(high_f / 12.0) * 12)
-        if first_C <= last_C:
-            c_ticks = list(range(first_C, last_C + 1, 12))
-        else:
-            c_ticks = [24, 36, 48, 60, 72]
-
-        self.ax.set_ylim(low_f, high_f)
-        self.ax.set_yticks(c_ticks)
-        self.ax.set_yticklabels([midi_to_note_name(n) for n in c_ticks])
-
-        self.line.set_data(self.xdata, self.ydata)
-        self.ax.set_xlim(self.xdata[0], self.xdata[-1] if self.xdata else 10)
-        plt.pause(0.01)
+        try:
+            now = time.time()
+            if self.start_time is None:
+                self.start_time = now
+            t = now - self.start_time
+
+            self.xdata.append(t)
+            self.ydata.append(midi if midi is not None else float('nan'))
+
+            # Keep last 10 seconds on X
+            while self.xdata and (self.xdata[-1] - self.xdata[0] > 10):
+                self.xdata.pop(0)
+                self.ydata.pop(0)
+
+            # 2-octave sliding window around current midi (C1–C5 clamp)
+            if midi is not None:
+                half = 12.0
+                low_f = max(24.0, midi - half)
+                high_f = min(72.0, midi + half)
+                if low_f >= high_f:
+                    low_f, high_f = 24.0, 72.0
+            else:
+                low_f, high_f = 24.0, 72.0
+
+            # Individual semitone ticks
+            lower_i = int(math.ceil(low_f))
+            upper_i = int(math.floor(high_f))
+            if lower_i > upper_i:
+                lower_i, upper_i = 24, 72
+            ticks = list(range(lower_i, upper_i + 1))
+            labels = [midi_to_note_name(n) for n in ticks]
+
+            self.ax.set_ylim(low_f, high_f)
+            self.ax.set_yticks(ticks)
+            self.ax.set_yticklabels(labels)
+
+            self.line.set_data(self.xdata, self.ydata)
+            self.ax.set_xlim(
+                self.xdata[0],
+                self.xdata[-1] if self.xdata else 10
+            )
+            plt.pause(0.01)
+        except Exception:
+            self.logger.exception("Error updating pitch plot")
*** End Patch
EOF

echo "✅ patch applied to pitchwiz/plotter.py"
