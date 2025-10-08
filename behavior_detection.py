#!/usr/bin/env python3
"""
Pedestrian Abnormal Behavior Detection System
Uses MediaPipe Pose for multi-person tracking and behavior analysis
"""

import cv2
import mediapipe as mp
import numpy as np
import math
from collections import deque, defaultdict
import time


class PedestrianTracker:
    """Tracks individual pedestrian with position history"""

    def __init__(self, person_id, max_history=30):
        self.person_id = person_id
        self.position_history = deque(maxlen=max_history)  # Store last 30 frames (~1.5s at 20fps)
        self.timestamps = deque(maxlen=max_history)
        self.last_seen = time.time()
        self.abnormal_behavior = None
        self.abnormal_start_time = None
        self.loitering_start = None
        self.erratic_angle_threshold = 60  # Default angle threshold for erratic detection

    def update_position(self, center_x, center_y, timestamp):
        """Update position history"""
        self.position_history.append((center_x, center_y))
        self.timestamps.append(timestamp)
        self.last_seen = time.time()

    def get_displacement(self, time_window=1.0):
        """Calculate displacement over time window (seconds)"""
        if len(self.position_history) < 2:
            return 0

        # Find positions within time window
        current_time = self.timestamps[-1]
        start_idx = 0
        for i, ts in enumerate(self.timestamps):
            if current_time - ts <= time_window:
                start_idx = i
                break

        if start_idx >= len(self.position_history) - 1:
            return 0

        start_pos = self.position_history[start_idx]
        end_pos = self.position_history[-1]

        displacement = math.sqrt(
            (end_pos[0] - start_pos[0])**2 +
            (end_pos[1] - start_pos[1])**2
        )
        return displacement

    def get_speed(self):
        """Calculate current speed (pixels per second)"""
        if len(self.position_history) < 2 or len(self.timestamps) < 2:
            return 0

        # Calculate speed over last few frames
        recent_frames = min(5, len(self.position_history) - 1)
        total_distance = 0

        for i in range(len(self.position_history) - recent_frames, len(self.position_history)):
            if i < 1:
                continue
            prev_pos = self.position_history[i-1]
            curr_pos = self.position_history[i]
            distance = math.sqrt(
                (curr_pos[0] - prev_pos[0])**2 +
                (curr_pos[1] - prev_pos[1])**2
            )
            total_distance += distance

        time_diff = self.timestamps[-1] - self.timestamps[-recent_frames]
        if time_diff > 0:
            speed = total_distance / time_diff
        else:
            speed = 0

        return speed

    def detect_erratic_movement(self, window_size=30):
        """Detect sudden direction changes - improved sensitivity"""
        if len(self.position_history) < 8:
            return False

        # Use instance variable for threshold (configurable via GUI)
        angle_threshold = self.erratic_angle_threshold

        # Calculate direction vectors
        direction_changes = 0
        turn_angles = []

        # Look at recent history - extended window
        start_idx = max(0, len(self.position_history) - window_size)

        for i in range(start_idx + 2, len(self.position_history)):
            # Calculate angle of movement
            p1 = self.position_history[i-2]
            p2 = self.position_history[i-1]
            p3 = self.position_history[i]

            # Vector from p1 to p2
            v1 = (p2[0] - p1[0], p2[1] - p1[1])
            # Vector from p2 to p3
            v2 = (p3[0] - p2[0], p3[1] - p2[1])

            # Calculate magnitudes
            mag1 = math.sqrt(v1[0]**2 + v1[1]**2)
            mag2 = math.sqrt(v2[0]**2 + v2[1]**2)

            # Skip if movement is too small (reduced threshold)
            if mag1 < 3 or mag2 < 3:
                continue

            # Calculate angle between vectors
            angle1 = math.atan2(v1[1], v1[0])
            angle2 = math.atan2(v2[1], v2[0])

            angle_diff = abs(math.degrees(angle2 - angle1))
            # Normalize to 0-180
            if angle_diff > 180:
                angle_diff = 360 - angle_diff

            # Count significant turns
            if angle_diff > angle_threshold:
                direction_changes += 1
                turn_angles.append(angle_diff)

        # More lenient: 2+ sharp turns
        if direction_changes >= 2:
            # Check if at least one turn is significant (>45 degrees)
            significant_turns = sum(1 for angle in turn_angles if angle > 45)
            return significant_turns >= 2

        return False


class BehaviorDetector:
    """Main behavior detection system"""

    def __init__(self):
        # Initialize MediaPipe Pose
        self.mp_pose = mp.solutions.pose
        self.mp_drawing = mp.solutions.drawing_utils
        self.pose = self.mp_pose.Pose(
            static_image_mode=False,
            model_complexity=1,
            enable_segmentation=False,
            min_detection_confidence=0.5,
            min_tracking_confidence=0.5
        )

        # Tracking
        self.trackers = {}  # Dictionary of person_id: PedestrianTracker
        self.next_person_id = 0
        self.max_tracker_age = 2.0  # Remove tracker if not seen for 2 seconds

        # Behavior thresholds
        self.loitering_displacement_threshold = 30  # pixels over time window
        self.loitering_time_threshold = 5.0  # seconds
        self.running_speed_threshold = 150  # pixels per second
        self.running_consecutive_frames = 3

        # Detection state
        self.consecutive_running = defaultdict(int)
        self.frame_count = 0
        self.start_time = time.time()

    def get_pose_center(self, landmarks):
        """Calculate center point of person (hip center)"""
        left_hip = landmarks[self.mp_pose.PoseLandmark.LEFT_HIP]
        right_hip = landmarks[self.mp_pose.PoseLandmark.RIGHT_HIP]

        center_x = (left_hip.x + right_hip.x) / 2
        center_y = (left_hip.y + right_hip.y) / 2

        return center_x, center_y

    def get_bounding_box(self, landmarks, frame_width, frame_height):
        """Calculate bounding box around person"""
        x_coords = [lm.x for lm in landmarks]
        y_coords = [lm.y for lm in landmarks]

        min_x = max(0, int(min(x_coords) * frame_width) - 20)
        max_x = min(frame_width, int(max(x_coords) * frame_width) + 20)
        min_y = max(0, int(min(y_coords) * frame_height) - 20)
        max_y = min(frame_height, int(max(y_coords) * frame_height) + 20)

        return (min_x, min_y, max_x, max_y)

    def match_or_create_tracker(self, center_x, center_y, frame_width, frame_height):
        """Match detected person to existing tracker or create new one"""
        # Convert normalized coordinates to pixel coordinates
        center_x_px = center_x * frame_width
        center_y_px = center_y * frame_height

        # Try to match with existing tracker
        min_distance = float('inf')
        matched_id = None

        for person_id, tracker in self.trackers.items():
            if len(tracker.position_history) > 0:
                last_pos = tracker.position_history[-1]
                distance = math.sqrt(
                    (last_pos[0] - center_x_px)**2 +
                    (last_pos[1] - center_y_px)**2
                )

                # Match if within 100 pixels
                if distance < 100 and distance < min_distance:
                    min_distance = distance
                    matched_id = person_id

        # Create new tracker if no match
        if matched_id is None:
            matched_id = self.next_person_id
            self.trackers[matched_id] = PedestrianTracker(matched_id)
            self.next_person_id += 1

        return matched_id

    def cleanup_old_trackers(self):
        """Remove trackers that haven't been updated recently"""
        current_time = time.time()
        to_remove = []

        for person_id, tracker in self.trackers.items():
            if current_time - tracker.last_seen > self.max_tracker_age:
                to_remove.append(person_id)

        for person_id in to_remove:
            del self.trackers[person_id]
            if person_id in self.consecutive_running:
                del self.consecutive_running[person_id]

    def detect_behaviors(self, tracker):
        """Detect abnormal behaviors for a tracker"""
        behaviors = []
        current_time = time.time()

        # 3. Erratic movement detection (check FIRST - has priority)
        is_erratic = tracker.detect_erratic_movement()
        if is_erratic:
            behaviors.append("Erratic Movement")

        # 1. Loitering detection (skip if erratic - can't loiter while moving erratically)
        if not is_erratic and len(tracker.position_history) >= 10:
            displacement = tracker.get_displacement(time_window=self.loitering_time_threshold)

            if displacement < self.loitering_displacement_threshold:
                if tracker.loitering_start is None:
                    tracker.loitering_start = current_time
                elif current_time - tracker.loitering_start >= self.loitering_time_threshold:
                    behaviors.append("Loitering")
            else:
                tracker.loitering_start = None

        # 2. Running detection (skip if erratic or loitering)
        if not is_erratic and "Loitering" not in behaviors:
            speed = tracker.get_speed()
            if speed > self.running_speed_threshold:
                self.consecutive_running[tracker.person_id] += 1
                if self.consecutive_running[tracker.person_id] >= self.running_consecutive_frames:
                    behaviors.append("Running")
            else:
                self.consecutive_running[tracker.person_id] = 0

        return behaviors

    def process_frame(self, frame):
        """Process frame and detect abnormal behaviors"""
        self.frame_count += 1
        current_timestamp = time.time() - self.start_time

        height, width = frame.shape[:2]

        # Convert to RGB for MediaPipe
        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        frame_rgb.flags.writeable = False

        results = self.pose.process(frame_rgb)

        frame_rgb.flags.writeable = True

        detected_behaviors = []

        if results.pose_landmarks:
            # For now, MediaPipe Pose detects single person
            # In production, you'd use a person detector + pose for multi-person
            landmarks = results.pose_landmarks.landmark

            # Get person center
            center_x, center_y = self.get_pose_center(landmarks)

            # Match or create tracker
            person_id = self.match_or_create_tracker(center_x, center_y, width, height)
            tracker = self.trackers[person_id]

            # Update position
            center_x_px = center_x * width
            center_y_px = center_y * height
            tracker.update_position(center_x_px, center_y_px, current_timestamp)

            # Detect behaviors
            behaviors = self.detect_behaviors(tracker)

            # Get bounding box
            bbox = self.get_bounding_box(landmarks, width, height)

            # Draw bounding box
            if behaviors:
                # Red for abnormal
                color = (0, 0, 255)
                behavior_text = ", ".join(behaviors)
                detected_behaviors.append({
                    'person_id': person_id,
                    'behaviors': behaviors,
                    'bbox': bbox
                })
            else:
                # Green for normal
                color = (0, 255, 0)
                behavior_text = "Normal"

            # Draw box and labels
            cv2.rectangle(frame, (bbox[0], bbox[1]), (bbox[2], bbox[3]), color, 2)

            # Person ID
            cv2.putText(frame, f"ID: {person_id}", (bbox[0], bbox[1] - 10),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)

            # Behavior status
            cv2.putText(frame, behavior_text, (bbox[0], bbox[3] + 20),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)

            # Draw pose landmarks
            self.mp_drawing.draw_landmarks(
                frame, results.pose_landmarks, self.mp_pose.POSE_CONNECTIONS,
                landmark_drawing_spec=self.mp_drawing.DrawingSpec(color=color, thickness=2, circle_radius=2),
                connection_drawing_spec=self.mp_drawing.DrawingSpec(color=color, thickness=2)
            )

            # Debug info - enhanced
            speed = tracker.get_speed()
            displacement = tracker.get_displacement(self.loitering_time_threshold)
            displacement_short = tracker.get_displacement(1.0)

            cv2.putText(frame, f"Speed: {speed:.1f} px/s (Threshold: {self.running_speed_threshold})", (10, 30),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
            cv2.putText(frame, f"Displacement (5s): {displacement:.1f} px", (10, 50),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
            cv2.putText(frame, f"Displacement (1s): {displacement_short:.1f} px", (10, 70),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
            cv2.putText(frame, f"Position history: {len(tracker.position_history)} frames", (10, 90),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)

        # Cleanup old trackers
        self.cleanup_old_trackers()

        return frame, detected_behaviors

    def __del__(self):
        """Cleanup"""
        if hasattr(self, 'pose'):
            self.pose.close()


def main():
    """Test the behavior detector"""
    detector = BehaviorDetector()
    cap = cv2.VideoCapture(0)

    print("Starting Pedestrian Behavior Detection...")
    print("Press 'q' to quit")

    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break

        processed_frame, behaviors = detector.process_frame(frame)

        # Display detected behaviors
        if behaviors:
            for behavior in behaviors:
                print(f"Person {behavior['person_id']}: {', '.join(behavior['behaviors'])}")

        cv2.imshow('Pedestrian Behavior Detection', processed_frame)

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
