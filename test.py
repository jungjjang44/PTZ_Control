# Sony VISCA-over-IP 기반 카메라 조작 코드
# 원하는 전역 좌표가 주어지면 이에 맞는 Pan,Tilt 각도를 계산함

import time
import math
import cv2
import datetime
from visca_over_ip import Camera

CAMERA_IP = "192.168.88.100"
PORT = 52381
DEG_PER_STEP = 0.0195

# 초점 거리 (https://pro.sony/en_ET/products/ptz-network-cameras/srg-x40uh)
MIN_FOCAL_MM = 4.4 # 1배 줌?
MAX_FOCAL_MM = 88.0 # 20배 줌일 가능성?

TARGET_ZOOM=1.0

def get_pan_tilt_deg(x: float, y: float, z: float):
    """
    카메라 좌표계 (X: 전방, Y: 왼쪽, Z: 위) 기준 (x,y,z)를 바라보는
    pan, tilt 각도(deg) 계산
    """
    pan_rad = math.atan2(y, x)
    horiz   = math.hypot(x, y)
    tilt_rad = math.atan2(z, horiz)

    pan_deg  = math.degrees(pan_rad)
    tilt_deg = math.degrees(tilt_rad)
    print(f"pan={pan_deg:.2f} deg, tilt={tilt_deg:.2f} deg")

    # 이 각도는 수행 못하겠는데요?
    if pan_deg>=175 or pan_deg<=-175 or tilt_deg>=85 or tilt_deg<=-30:
        print("수행 가능 각도 범위를 벗어남!!!")
        pan_deg=0
        tilt_deg=0
    return pan_deg, tilt_deg

def main():
    cam = Camera(CAMERA_IP, port=PORT)
    cam.set_power(True)

    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("/dev/video0 check")
        cam.close_connection()
        return

    # 타임라인 제어용
    t0 = time.time()
    home_sent = False
    move_sent = False
    updated_pan_tilt = False

    # 절대 위치로 옮길 타겟 좌표 (예: 1,1,1)
    target_xyz = (-0.5, -1.0, 0.5)

    zoom_level = 0.0
    cam.zoom_to(zoom_level)
    print("Frame & (q: quit)")

    while True:
        ret, frame = cap.read()
        if not ret:
            print("Camera is not open.")
            break

        # 1. 영상 계속 출력
        cv2.imshow("PTZ Camera", frame)
        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            break

        now = time.time()
        elapsed = now - t0

        # 2. 프로그램 시작 후 1초 지난 시점에 Home 명령 한 번만 전송
        if (not home_sent) and elapsed > 1.0:
            cam.pantilt_home()
            home_sent = True

        # 3. Home 명령 보낸 뒤 3초 정도 지나면 절대각도 명령 한 번 전송
        if home_sent and (not move_sent) and elapsed > 4.0:
            x, y, z = target_xyz
            pan_deg, tilt_deg = get_pan_tilt_deg(x, y, z)
            pan_pos  = int(pan_deg  / DEG_PER_STEP)
            tilt_pos = int(tilt_deg / DEG_PER_STEP)

            cam.pantilt(
                pan_speed=12,
                tilt_speed=12,
                pan_position=pan_pos,
                tilt_position=tilt_pos,
                relative=False
            )
            move_sent = True
        
        # 방향키로 pan,tilt 조작
        if key == 81:
            pan_deg -= 1.0
            updated_pan_tilt = True
        elif key == 83:
            pan_deg += 1.0
            updated_pan_tilt = True    
        elif key == 82:
            tilt_deg += 1.0
            updated_pan_tilt = True    
        elif key == 84:
            tilt_deg -= 1.0
            updated_pan_tilt = True    
                    

        if move_sent and updated_pan_tilt:
            print(f"current pan deg:{pan_deg}")
            print(f"current tilt deg:{tilt_deg}")
            
            pan_pos  = int(pan_deg  / DEG_PER_STEP)
            tilt_pos = int(tilt_deg / DEG_PER_STEP)
            cam.pantilt(
                pan_speed=12,
                tilt_speed=12,
                pan_position=pan_pos,
                tilt_position=tilt_pos,
                relative=False
            )
            updated_pan_tilt=False

        # 키로 조작
        if key == ord('c'):
            ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            if TARGET_ZOOM==1.0:
                filename = f"frames_1x/capture_{ts}.jpg"
            elif TARGET_ZOOM==20.0:
                filename = f"frames_10x/capture_{ts}.jpg"
            elif TARGET_ZOOM==30.0:
                filename = f"frames_30x/capture_{ts}.jpg"
            cv2.imwrite(filename, frame)
            print("Capture!")        

        if key == ord('+') or key == ord('='):
            zoom_level = min(2.0, zoom_level + 0.05)
            print(f"zoom Lv: {zoom_level}")
            # print(f"Focal Length: {zoom_level}")
            cam.zoom_to(zoom_level)
        elif key == ord('-') or key == ord('_'):
            zoom_level = max(0.0, zoom_level - 0.05)
            print(f"zoom Lv: {zoom_level}")
            # print(f"Focal Length: {zoom_level}")
            cam.zoom_to(zoom_level)                    

    cap.release()
    cv2.destroyAllWindows()
    cam.close_connection()
    print("quit")

if __name__ == "__main__":
    main()
