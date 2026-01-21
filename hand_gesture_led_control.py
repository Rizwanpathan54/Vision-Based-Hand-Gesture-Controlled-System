import os
os.environ["GPIOZERO_PIN_FACTORY"] = "lgpio"  # ✅ Ensure GPIO works on Raspberry Pi 5

from gpiozero import LED
import mediapipe as mp
import cv2
import time

# ---------------- GPIO Setup ---------------- #
# 5 LED pins: GPIO17, GPIO27, GPIO22, GPIO23, GPIO24
led_pins = [17, 27, 22, 23, 24]
leds = [LED(pin) for pin in led_pins]
print("✅ Using GPIO pin factory:", os.environ["GPIOZERO_PIN_FACTORY"])

def all_off():
    """Turn off all LEDs."""
    for led in leds:
        led.off()

# ---------------- MediaPipe Setup ---------------- #
mp_hands = mp.solutions.hands
mp_draw = mp.solutions.drawing_utils
hands = mp_hands.Hands(min_detection_confidence=0.5, min_tracking_confidence=0.5)
tip_ids = [4, 8, 12, 16, 20]

# ---------------- Camera Setup ---------------- #
camera = None
for i in range(5):
    cap = cv2.VideoCapture(i)
    if cap.isOpened():
        print(f"✅ Using camera index: {i}")
        camera = cap
        break
if camera is None:
    raise RuntimeError("❌ No working camera found!")

# ---------------- Main Loop ---------------- #
try:
    prev_time = 0
    while True:
        success, image = camera.read()
        if not success:
            print("❌ Failed to capture frame.")
            break

        # Convert to RGB for MediaPipe
        image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        results = hands.process(image_rgb)

        # Convert back to BGR for display
        image = cv2.cvtColor(image_rgb, cv2.COLOR_RGB2BGR)

        if results.multi_hand_landmarks:
            for hand_landmark in results.multi_hand_landmarks:
                mp_draw.draw_landmarks(image, hand_landmark, mp_hands.HAND_CONNECTIONS)
                lm_list = []
                for id, lm in enumerate(hand_landmark.landmark):
                    h, w, _ = image.shape
                    lm_list.append((int(lm.x * w), int(lm.y * h)))

                fingers = []
                if len(lm_list) != 0:
                    # Thumb (compare x)
                    if lm_list[tip_ids[0]][0] > lm_list[tip_ids[0] - 1][0]:
                        fingers.append(1)
                    else:
                        fingers.append(0)
                    # Other fingers (compare y)
                    for id in range(1, 5):
                        if lm_list[tip_ids[id]][1] < lm_list[tip_ids[id] - 2][1]:
                            fingers.append(1)
                        else:
                            fingers.append(0)

                total_fingers = fingers.count(1)

                # Display total finger count
                cv2.rectangle(image, (20, 300), (270, 425), (0, 255, 0), cv2.FILLED)
                cv2.putText(image, str(total_fingers), (45, 375),
                            cv2.FONT_HERSHEY_SIMPLEX, 2, (255, 0, 0), 5)

                # ---------------- LED Control ---------------- #
                all_off()
                if total_fingers > 0:
                    if total_fingers >= 5:
                        # ✋ All LEDs ON when all fingers up
                        for led in leds:
                            led.on()
                    else:
                        # Turn ON one LED per finger
                        leds_on = min(total_fingers, len(leds))
                        for i in range(leds_on):
                            leds[i].on()

        # FPS Counter
        curr_time = time.time()
        fps = 1 / (curr_time - prev_time) if curr_time != prev_time else 0
        prev_time = curr_time
        cv2.putText(image, f"FPS: {int(fps)}", (10, 50),
                    cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 255), 2)

        cv2.imshow("Gesture Control", image)

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

except KeyboardInterrupt:
    print("\n🛑 Exiting gracefully...")

finally:
    all_off()
    camera.release()
    cv2.destroyAllWindows()
    print("✅ Camera released, LEDs off, program closed.")