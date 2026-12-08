#Volume and Brightness Control Using Hand Gesture
import cv2
import numpy as np
import mediapipe as mp
from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
from comtypes import CLSCTX_ALL
from math import hypot
import screen_brightness_control as sbc

#Initialize MediaPipe Hands
mp_hands = mp.solutions.hands
hands = mp_hands.Hands(min_detection_confidence=0.7, min_tracking_confidence=0.7)
mp_draw = mp.solutions.drawing_utils

#OpenCV Video Capture
cap = cv2.VideoCapture(0)

#Get Audio Device
try:
    devices = AudioUtilities.GetSpeakers()
    interface = devices.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
    volume = interface.QueryInterface(IAudioEndpointVolume)
except Exception as e:
    print("Error accessing audio device:", e)
    exit()

while True:
    success, img = cap.read()
    if not success:
        print("Ignoring empty camera frame.")
        continue

    img = cv2.flip(img, 1)
    img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    results = hands.process(img_rgb)

    if results.multi_hand_landmarks and results.multi_handedness:
        for i, hand_landmarks in enumerate(results.multi_hand_landmarks):
            hand_label = results.multi_handedness[i].classification[0].label
            mp_draw.draw_landmarks(img, hand_landmarks, mp_hands.HAND_CONNECTIONS)

            # Get coordinates of thumb tip and index finger tip
            thumb_tip = hand_landmarks.landmark[mp_hands.HandLandmark.THUMB_TIP]
            index_tip = hand_landmarks.landmark[mp_hands.HandLandmark.INDEX_FINGER_TIP]

            # Convert normalized coordinates to pixel values
            h, w, c = img.shape
            thumb_x, thumb_y = int(thumb_tip.x * w), int(thumb_tip.y * h)
            index_x, index_y = int(index_tip.x * w), int(index_tip.y * h)

            # Draw circles on thumb tip and index finger tip
            cv2.circle(img, (thumb_x, thumb_y), 10, (255, 0, 0), cv2.FILLED)
            cv2.circle(img, (index_x, index_y), 10, (255, 0, 0), cv2.FILLED)

            # Calculate distance between thumb tip and index finger tip
            length = hypot(index_x - thumb_x, index_y - thumb_y)

            # Volume Control for Right Hand
            if hand_label == "Right":
                # Map the length to volume range
                vol_range = volume.GetVolumeRange()
                min_vol = vol_range[0]
                max_vol = vol_range[1]
                vol = np.interp(length, [30, 200], [min_vol, max_vol])
                volume.SetMasterVolumeLevel(vol, None)

                # Draw volume bar
                vol_bar = np.interp(length, [30, 200], [400, 150])
                cv2.rectangle(img, (50, 150), (85, 400), (0, 255, 0), 3)
                cv2.rectangle(img, (50, int(vol_bar)), (85, 400), (0, 255, 0), cv2.FILLED)
                cv2.putText(img, f'Vol: {int(np.interp(length,[30,200],[0,100]))} %', (40,450), cv2.FONT_HERSHEY_COMPLEX,
                            1,(0,255,0),3)

            # Brightness Control for Left Hand
            elif hand_label == "Left":
                # Map the length to brightness range 
                bright = np.interp(length, [30, 200], [0, 100])
                try:
                    sbc.set_brightness(int(bright))
                except Exception as e:
                    print(f"Error adjusting brightness: {e}")

                # Draw brightness bar
                bright_bar = np.interp(length, [30, 200], [400, 150])
                cv2.rectangle(img, (50, 150), (85, 400), (255, 0, 0), 3)
                cv2.rectangle(img, (50, int(bright_bar)), (85, 400), (255, 0, 0), cv2.FILLED)
                cv2.putText(img, f'Bright: {int(np.interp(length, [30, 200], [0, 100]))} %', (40, 450),
                cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 3)

    cv2.imshow("Volume and Brightness Control", img)
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()