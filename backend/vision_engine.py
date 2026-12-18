import time
try:
    import cv2
    import mediapipe as mp
except ImportError:
    cv2 = None
    mp = None

class GestureController:
    def __init__(self):
        self.enabled = False
        self.cap = None
        self.hands = None
        self.mp_hands = None
        self.last_trigger_time = 0.0
        self.cooldown = 1.2

    def toggle(self, state: bool):
        if state and self.cap is None:
            if cv2 is None or mp is None:
                self.enabled = False
                raise RuntimeError("Install opencv-python and mediapipe to enable hand tracking.")
            if self.hands is None:
                self.mp_hands = mp.solutions.hands
                self.hands = self.mp_hands.Hands(static_image_mode=False, max_num_hands=1, model_complexity=0, min_detection_confidence=0.65, min_tracking_confidence=0.6)
            self.cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
            self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
            self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 360)
            if not self.cap.isOpened():
                self.cap.release()
                self.cap = None
                self.hands.close()
                self.hands = None
                self.enabled = False
                raise RuntimeError("Could not open the selected camera.")
            self.enabled = True
        elif not state:
            self.enabled = False
            if self.cap is not None:
                self.cap.release()
                self.cap = None
            if self.hands is not None:
                self.hands.close()
                self.hands = None

    def process_frame(self) -> dict:
        if not self.enabled or self.cap is None:
            return {"active": False, "gesture": None}

        ret, frame = self.cap.read()
        if not ret:
            return {"active": True, "gesture": None}

        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = self.hands.process(rgb)
        detected_gesture = None

        if results.multi_hand_landmarks:
            lm = results.multi_hand_landmarks[0].landmark
            fingers_up = [
                lm[8].y < lm[6].y,   # السبابة
                lm[12].y < lm[10].y, # الوسطى
                lm[16].y < lm[14].y, # البنصر
                lm[20].y < lm[18].y  # الخنصر
            ]
            thumb_up = lm[4].y < lm[3].y and not any(fingers_up)

            now = time.time()
            if now - self.last_trigger_time > self.cooldown:
                if all(fingers_up):
                    detected_gesture = "OPEN_PALM_PAUSE"
                elif not any(fingers_up) and not thumb_up:
                    detected_gesture = "CLOSED_FIST_STOP"
                elif thumb_up:
                    detected_gesture = "THUMB_UP_CONFIRM"
                elif fingers_up[0] and not any(fingers_up[1:]):
                    detected_gesture = "POINTING_NAVIGATE"
                elif fingers_up[0] and fingers_up[1] and not any(fingers_up[2:]):
                    detected_gesture = "TWO_FINGERS_SWITCH"

                if detected_gesture:
                    self.last_trigger_time = now

        return {"active": True, "gesture": detected_gesture}
