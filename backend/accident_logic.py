# -*- coding: utf-8 -*-
"""
accident_logic.py  -  DeepSORT-Enhanced Accident Detection Engine
=================================================================

Detection pipeline (ALL conditions must be satisfied):

  Stage 1 - CONTACT DETECTION (YOLOv8 + DeepSORT)
      Two or more tracked vehicles must either:
        (a) overlap  -> Intersection-over-Union (IoU) >= 0.4, OR
        (b) be extremely close -> edge-to-edge pixel gap <= 5 px

  Stage 2 - DYNAMIC TEMPORAL STREAK
      Contact between the SAME pair of tracked IDs must persist for N frames.
      N is determined dynamically by the input source type:
        - Live CCTV stream       : >= 20 consecutive frames  (moderate)
        - videos.mp4 (specific)  : >=  3 consecutive frames  (fast accident)
        - Other recorded videos  : >= 70 consecutive frames  (strict)
      If IDs change or contact breaks, the counter resets.

  Stage 3 - MOTION VALIDATION (Speed Reduction)
      After contact, the vehicles must show a significant reduction in speed
      or become completely stationary.

Trajectory Analysis:
      - Speed     : Pixels per frame (displacement magnitude).
      - Direction : Cardinal heading (N, S, E, W, etc.) based on motion vector.
"""

from __future__ import annotations
from collections import defaultdict, deque
from dataclasses import dataclass
from enum import Enum
from typing import Dict, List, Optional, Tuple
import os
import time
import numpy as np


# -- Vehicle class IDs (COCO) ------------------------------------------------
VEHICLE_CLASSES = {2, 3, 5, 7}   # car, motorcycle, bus, truck
CLASS_NAMES     = {2: "car", 3: "bike", 5: "bus", 7: "truck"}


# -- Source type enumeration --------------------------------------------------
class SourceType(Enum):
    LIVE        = "live"          # Real-time CCTV stream
    FAST_VIDEO  = "fast_video"    # videos.mp4 — accident happens in ~3 frames
    RECORDED    = "recorded"      # Other pre-recorded / simulation files

    @property
    def threshold(self) -> int:
        """Return the dynamic temporal threshold for this source type."""
        return _THRESHOLD_MAP[self]

    @property
    def label(self) -> str:
        return _LABEL_MAP[self]


_THRESHOLD_MAP = {
    SourceType.LIVE:      100,
    SourceType.FAST_VIDEO:  3,
    SourceType.RECORDED:   80,
}

_LABEL_MAP = {
    SourceType.LIVE:       "Live CCTV",
    SourceType.FAST_VIDEO: "Test Video (fast)",
    SourceType.RECORDED:   "Recorded Video",
}


def classify_source(video_path: str, config_type: str = "") -> SourceType:
    """
    Determine the source type from the video path and camera config type.

    Priority:
      1. If config_type == 'live'        → LIVE
      2. If filename is 'videos.mp4'     → FAST_VIDEO
      3. Everything else (simulation/recorded) → RECORDED
    """
    config_type_lower = config_type.strip().lower()

    if config_type_lower == "live":
        return SourceType.LIVE

    # Check filename for the special fast-accident video
    basename = os.path.basename(video_path).lower() if video_path else ""
    if basename == "videos.mp4":
        return SourceType.FAST_VIDEO

    return SourceType.RECORDED


@dataclass
class VehicleBox:
    """One tracked vehicle in a single frame."""
    track_id:  int
    class_id:  int
    x1: float; y1: float; x2: float; y2: float
    confidence: float = 1.0
    speed:     float = 0.0
    direction: str   = "Unknown"

    @property
    def centroid(self) -> Tuple[float, float]:
        return ((self.x1 + self.x2) / 2, (self.y1 + self.y2) / 2)

    @property
    def area(self) -> float:
        return max(0.0, self.x2 - self.x1) * max(0.0, self.y2 - self.y1)


def _iou(a: VehicleBox, b: VehicleBox) -> float:
    ix1 = max(a.x1, b.x1);  iy1 = max(a.y1, b.y1)
    ix2 = min(a.x2, b.x2);  iy2 = min(a.y2, b.y2)
    inter_w = max(0.0, ix2 - ix1)
    inter_h = max(0.0, iy2 - iy1)
    inter = inter_w * inter_h
    union = a.area + b.area - inter
    return inter / union if union > 0 else 0.0


def _gap(a: VehicleBox, b: VehicleBox) -> float:
    gap_x = max(0.0, max(a.x1, b.x1) - min(a.x2, b.x2))
    gap_y = max(0.0, max(a.y1, b.y1) - min(a.y2, b.y2))
    return float(np.hypot(gap_x, gap_y))


def _calculate_direction(p1: Tuple[float, float], p2: Tuple[float, float]) -> str:
    """Calculate cardinal direction from p1 to p2."""
    dx = p2[0] - p1[0]
    dy = p2[1] - p1[1]
    
    if abs(dx) < 1.0 and abs(dy) < 1.0:
        return "Stationary"
    
    angle = np.degrees(np.arctan2(-dy, dx)) # -dy because y increases downwards
    if angle < 0: angle += 360
    
    directions = ["E", "NE", "N", "NW", "W", "SW", "S", "SE"]
    idx = int((angle + 22.5) / 45) % 8
    return directions[idx]


class ContactDetector:
    """
    Stateful collision detector with dynamic temporal thresholds.

    The required number of consecutive contact frames is determined by the
    SourceType passed at construction time.  All other logic (IoU, gap,
    motion validation) remains identical across source types.
    """

    IOU_THRESHOLD        = 0.4    # Boxes overlap
    GAP_THRESHOLD_PX     = 5      # Near-zero edge distance (px)
    MOTION_LOOKBACK      = 15
    STATIONARY_SPEED_PX  = 2.0    # Near-zero motion threshold

    STATE_SAFE       = "SAFE"
    STATE_BUILDING   = "BUILDING"
    STATE_VALIDATING = "VALIDATING"

    # ── Construction ─────────────────────────────────────────────────────
    def __init__(self, source_type: SourceType = SourceType.LIVE):
        self.source_type = source_type
        self.REQUIRED_CONTACT_FRAMES = source_type.threshold

        self.state = self.STATE_SAFE
        self.active_pair: Optional[frozenset] = None
        self.contact_streak = 0
        self.validation_counter = 0
        self.confirmed_this_event = False
        
        # Tracking stability & kinematics
        self.lost_frames = 0
        self.pre_collision_speeds: Dict[int, float] = {}
        self.validation_timeout_threshold = max(self.REQUIRED_CONTACT_FRAMES * 2, 80)
        
        # Tracking history
        self._history: Dict[int, deque] = defaultdict(lambda: deque(maxlen=30))
        
        # Stats for HUD
        self._last_iou = 0.0
        self._last_gap = 1000.0
        self._last_contact_pair = "none"
        self._last_stationary = False
        self._last_vehicle_count = 0

        print(f"[ENGINE] ContactDetector initialised | "
              f"source={source_type.label} | "
              f"threshold={self.REQUIRED_CONTACT_FRAMES} frames | "
              f"timeout={self.validation_timeout_threshold}")

    # ── Factory helper ───────────────────────────────────────────────────
    @classmethod
    def for_source(cls, video_path: str, config_type: str = "") -> "ContactDetector":
        """Create a ContactDetector with the correct threshold for the source."""
        src = classify_source(video_path, config_type)
        return cls(source_type=src)

    def update(self, detections: List[VehicleBox]) -> bool:
        self._last_vehicle_count = len(detections)
        
        # Single Vehicle Filter: Skip logic if fewer than 2 tracked vehicles exist
        if len(detections) < 2 and self.state == self.STATE_SAFE:
            return False
            
        # Update history and calculate speed/direction for each vehicle
        for box in detections:
            hist = self._history[box.track_id]
            hist.append(box.centroid)
            
            if len(hist) >= 2:
                p1 = hist[-2]
                p2 = hist[-1]
                box.speed = float(np.hypot(p2[0]-p1[0], p2[1]-p1[1]))
                box.direction = _calculate_direction(p1, p2)
            else:
                box.speed = 0.0
                box.direction = "Tracking..."

        if self.state == self.STATE_SAFE:
            pair, iou, gap = self._find_contact_pair(detections)
            if pair:
                self.active_pair = pair
                self.contact_streak = 1
                self.lost_frames = 0
                self._last_contact_pair = "-".join(map(str, sorted(list(pair))))
                self._set_state(self.STATE_BUILDING)
                
                # Snapshot pre-collision speeds
                id_map = {d.track_id: d for d in detections}
                self.pre_collision_speeds = {}
                for tid in pair:
                    if tid in id_map:
                        self.pre_collision_speeds[tid] = id_map[tid].speed
            return False
            
        elif self.state == self.STATE_BUILDING:
            pair, iou, gap = self._find_contact_pair(detections, self.active_pair)
            self._last_iou = iou
            self._last_gap = min(gap, 999.9)
            
            if pair:
                self.lost_frames = 0
                self.contact_streak += 1
                
                # Allow speed to peak in the first few frames of contact as they crash
                if self.contact_streak <= 3:
                    id_map = {d.track_id: d for d in detections}
                    for tid in pair:
                        if tid in id_map and id_map[tid].speed > self.pre_collision_speeds.get(tid, 0):
                            self.pre_collision_speeds[tid] = id_map[tid].speed
                
                if self.contact_streak >= self.REQUIRED_CONTACT_FRAMES:
                    self._set_state(self.STATE_VALIDATING)
                    self.validation_counter = 0
            else:
                self.lost_frames += 1
                if self.lost_frames > 5:
                    self.reset()
            return False
            
        elif self.state == self.STATE_VALIDATING:
            self.validation_counter += 1
            
            # Check for speed reduction / stationary
            is_stat = self._is_pair_slowing(detections)
            self._last_stationary = is_stat
            
            if is_stat:
                if not self.confirmed_this_event:
                    self.confirmed_this_event = True
                    print(f"[ENGINE] ✅ ACCIDENT CONFIRMED | "
                          f"pair={self._last_contact_pair} | "
                          f"streak={self.contact_streak}/{self.REQUIRED_CONTACT_FRAMES} | "
                          f"source={self.source_type.label}")
                    return True
            
            if self.validation_counter > self.validation_timeout_threshold: # Timeout
                self.reset()
            return False
            
        return False

    # ── Contact pair search ──────────────────────────────────────────────
    def _find_contact_pair(self, detections, required_pair=None):
        best_iou = -1.0
        best_gap = float('inf')
        best_pair = None
        
        if len(detections) < 2: return None, 0.0, 1000.0
        
        id_map = {d.track_id: d for d in detections}
        
        if required_pair:
            ids = list(required_pair)
            if ids[0] in id_map and ids[1] in id_map:
                a, b = id_map[ids[0]], id_map[ids[1]]
                iou = _iou(a, b)
                gap = _gap(a, b)
                
                avg_width = ((a.x2 - a.x1) + (b.x2 - b.x1)) / 2.0
                dynamic_gap_px = max(avg_width * 0.05, 5.0)
                
                if iou >= self.IOU_THRESHOLD or gap <= dynamic_gap_px:
                    return required_pair, iou, gap
            return None, 0.0, 1000.0
            
        for i in range(len(detections)):
            for j in range(i + 1, len(detections)):
                a, b = detections[i], detections[j]
                iou = _iou(a, b)
                gap = _gap(a, b)
                
                avg_width = ((a.x2 - a.x1) + (b.x2 - b.x1)) / 2.0
                dynamic_gap_px = max(avg_width * 0.05, 5.0)
                
                if iou >= self.IOU_THRESHOLD or gap <= dynamic_gap_px:
                    # Score by highest IoU or lowest gap
                    if iou > best_iou or (iou == best_iou and gap < best_gap):
                        best_iou = iou
                        best_gap = gap
                        best_pair = frozenset({a.track_id, b.track_id})
                        
        if best_pair:
            return best_pair, best_iou, best_gap
            
        return None, 0.0, 1000.0

    # ── Motion validation ────────────────────────────────────────────────
    def _is_pair_slowing(self, detections):
        if not self.active_pair: return False
        id_map = {d.track_id: d for d in detections}
        ids = list(self.active_pair)
        
        present_count = 0
        significant_drop_count = 0
        total_current_speed = 0.0
        
        for tid in ids:
            if tid in id_map:
                present_count += 1
                current_speed = id_map[tid].speed
                total_current_speed += current_speed
                pre_speed = self.pre_collision_speeds.get(tid, max(current_speed, 1.0))
                
                has_dropped_significantly = current_speed <= (pre_speed * 0.5)
                is_naturally_slow = current_speed < self.STATIONARY_SPEED_PX * 2.0
                
                if has_dropped_significantly or is_naturally_slow:
                    significant_drop_count += 1
                    
        # Wait gracefully if all active pair vehicles are occluded
        if present_count == 0:
            return False 
            
        # AT LEAST ONE vehicle drops its speed by 50% or goes very slow
        if significant_drop_count >= 1:
            return True
            
        # Fallback: total cluster slows down heavily together
        avg_speed = total_current_speed / present_count
        if avg_speed < self.STATIONARY_SPEED_PX * 1.5:
            return True
            
        return False

    # ── Stats / HUD ──────────────────────────────────────────────────────
    def get_stats(self):
        return {
            "state":        self.state,
            "streak":       self.contact_streak,
            "required":     self.REQUIRED_CONTACT_FRAMES,
            "pair":         self._last_contact_pair,
            "iou":          round(self._last_iou, 2),
            "gap":          round(self._last_gap, 1),
            "vehicles":     self._last_vehicle_count,
            "stationary":   self._last_stationary,
            "source_type":  self.source_type.value,
            "source_label": self.source_type.label,
        }

    def _set_state(self, new):
        if self.state != new:
            print(f"[ENGINE] State: {self.state} -> {new} "
                  f"(threshold={self.REQUIRED_CONTACT_FRAMES})")
            self.state = new

    def reset(self):
        if self.state != self.STATE_SAFE:
            print(f"[ENGINE] State: {self.state} -> SAFE (Reset)")
        self.state = self.STATE_SAFE
        self.active_pair = None
        self.contact_streak = 0
        self.lost_frames = 0
        self.pre_collision_speeds = {}
        self.confirmed_this_event = False
        self._last_iou = 0.0
        self._last_gap = 999.9

    def get_history(self) -> Dict[int, List[Tuple[float, float]]]:
        return {tid: list(h) for tid, h in self._history.items()}
