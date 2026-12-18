import json
import sys
import urllib.request

BASE = "http://localhost:5000"


def checkin(session_id, student_no, lat, lng, accuracy=10.0, is_mock=False):
    payload = {
        "session_id": session_id,
        "student_no": student_no,
        "latitude": lat,
        "longitude": lng,
        "accuracy": accuracy,
        "is_mock": is_mock,
    }
    req = urllib.request.Request(
        BASE + "/api/attendance/checkin",
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req) as resp:
            print(resp.status, resp.read().decode())
    except urllib.error.HTTPError as e:
        print(e.code, e.read().decode())


if __name__ == "__main__":
    sid = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    # 1) içeride
    checkin(sid, "23120205010", 40.9899, 29.0244)
    # 2) dışarıda
    checkin(sid, "23120205011", 40.9999, 29.0244)
    # 3) sahte konum (içeride olsa bile reddedilmeli)
    checkin(sid, "23120205012", 40.9899, 29.0244, is_mock=True)