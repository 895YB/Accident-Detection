import os
import smtplib
from email.message import EmailMessage
import datetime


def send_accident_alert(
    image_bytes,
    video_name: str = "Unknown",
    avg_confidence: float = 0.0,
    timestamp_str: str = None,
    extra_info: dict = None,
):
    """
    Send an SMTP email alert with the captured accident frame attached.

    Parameters
    ----------
    image_bytes     : JPEG bytes of the annotated frame
    video_name      : Camera / source name
    avg_confidence  : (unused for contact-based detection; kept for API compat)
    timestamp_str   : Human-readable timestamp string
    extra_info      : Optional dict with extra detection context
                      {pair, streak, iou, tracker, source_label, threshold,
                       source_type, location}
    """
    if timestamp_str is None:
        timestamp_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    if extra_info is None:
        extra_info = {}

    sender    = os.environ.get("SMTP_USER", "")
    password  = os.environ.get("SMTP_PASS", "")
    recipient ="karthikkesamreddy@gmail.com"

    pair_id      = extra_info.get("pair",         "N/A")
    streak       = extra_info.get("streak",       "N/A")
    iou_val      = extra_info.get("iou",          "N/A")
    tracker      = extra_info.get("tracker",      "YOLOv8 + DeepSORT")
    source_label = extra_info.get("source_label", "Unknown")
    threshold    = extra_info.get("threshold",    20)
    source_type  = extra_info.get("source_type",  "live")
    location     = extra_info.get("location",     "Unknown")

    iou_str = f"{float(iou_val):.2f}" if isinstance(iou_val, (int, float)) else str(iou_val)

    # Determine location description based on source type
    map_link = ""
    if source_type == "live":
        location_display = location if location != "Unknown" else "Tokyo (Live CCTV)"
    else:
        location_display = f"Test Video — {video_name}"
        if "videos.mp4" in video_name.lower() or source_type == "fast_video":
            map_link = "\nMap Link      : https://www.google.com/maps/search/?api=1&query=Hyderabad+Traffic+Intersection"

    print(f"\n[ALERT SYSTEM] Accident at '{video_name}' | Pair={pair_id} | "
          f"Source={source_label} | Threshold={threshold} frames | "
          f"Tracker={tracker}. Dispatching alert...")

    if not sender or not password:
        print("[ERROR] SMTP credentials missing. Cannot send real alert.")
        return

    try:
        msg = EmailMessage()
        msg["Subject"] = "🚨 Accident Detected"
        msg["From"]    = f"Accident Detection System <{sender}>"
        msg["To"]      = recipient

        body = f"""
🚨 ACCIDENT DETECTION ALERT 🚨

A confirmed accident has been detected using the YOLO + DeepSORT pipeline.

-----------------------------------------
📍 EVENT DETAILS
-----------------------------------------
Source         : {source_label} — {video_name}
Location       : {location_display}{map_link}
Timestamp      : {timestamp_str}
Tracker        : {tracker}

-----------------------------------------
🚗 COLLISION ANALYSIS
-----------------------------------------
Involved IDs   : {pair_id}
Contact Streak : {streak} consecutive frames (threshold: {threshold})
Bounding Box IoU: {iou_str} (threshold: 0.4)

-----------------------------------------
⚙️  DYNAMIC THRESHOLD APPLIED
-----------------------------------------
Input Type     : {source_label}
Threshold Used : ≥ {threshold} consecutive frames
Reasoning      : {"Moderate — balanced for real-time feed" if source_type == "live"
                  else "Low — fast accident in this specific video" if source_type == "fast_video"
                  else "Strict — high confidence for recorded footage"}

-----------------------------------------
✅ FINAL VALIDATION CRITERIA MET
-----------------------------------------
  1. Multiple vehicles (2+) tracked with unique DeepSORT IDs.
  2. Sustained physical contact detected (IoU > 0.4 or near-zero distance).
  3. Contact persistence verified for ≥ {threshold} consecutive frames.
  4. Post-collision motion validation: vehicles significantly slowed or stopped.

This integrated approach filters out lane changes and passing maneuvers 
by verifying both physical interaction and temporal persistence.

-----------------------------------------
🕒 AUTOMATED NOTIFICATION
-----------------------------------------
Please review the attached annotated frame. Trajectory trails and speeds 
are visible on the vehicles for forensic analysis.

-- Automated Traffic Monitoring System --
        """
        msg.set_content(body)

        # Attach frame image
        safe_ts = timestamp_str.replace(":", "-").replace(" ", "_")
        msg.add_attachment(
            image_bytes,
            maintype="image",
            subtype="jpeg",
            filename=f"accident_{safe_ts}.jpg",
        )

        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as smtp:
            smtp.login(sender, password)
            smtp.send_message(msg)

        print(f"[SUCCESS] Alert email dispatched to {recipient}.")

    except Exception as e:
        print(f"[ERROR] Failed to dispatch email: {e}")
