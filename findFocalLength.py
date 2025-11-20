# 카메라 내부 파라미터 찾기 (체커보드 기반 카메라 캘리브레이션)

import numpy as np
import cv2
import glob
import matplotlib.pyplot as plt
import pickle
import os

def calibrate_camera_from_chessboard(image_dir='frames_10x', pattern='*.jpg',
                                     board_size=(10,7), square_size=25.0, visualize=True):
    """
    체커보드 이미지를 이용해 카메라 내부 파라미터(K, D)를 계산하는 함수

    Parameters
    ----------
    image_dir : str
        캘리브레이션 이미지 폴더 경로
    pattern : str
        이미지 파일명 패턴 (예: 'GO*.jpg')
    board_size : tuple
        (cols, rows) 내부 교차점 개수
    square_size : float
        체커보드 한 칸의 실제 크기 (mm 단위로 설정 가능)
    visualize : bool
        True일 경우, 코너 검출 결과를 시각화

    Returns
    -------
    ret : float
        RMS reprojection error
    K : np.ndarray
        3x3 카메라 행렬
    D : np.ndarray
        왜곡 계수 (k1, k2, p1, p2, k3)
    rvecs, tvecs : list
        각 이미지의 회전/이동 벡터
    """

    # 3D 체커보드 포인트 정의
    objp = np.zeros((board_size[0]*board_size[1],3), np.float32)
    objp[:,:2] = np.mgrid[0:board_size[0], 0:board_size[1]].T.reshape(-1,2)
    objp *= square_size  # 실제 단위 반영

    objpoints = []  # 3D 포인트
    imgpoints = []  # 2D 포인트

    # 이미지 리스트 읽기
    images = glob.glob(f'{image_dir}/{pattern}')
    print(f"[INFO] Found {len(images)} images")

    for idx, fname in enumerate(images):
        img = cv2.imread(fname)
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        ret, corners = cv2.findChessboardCorners(gray, board_size, None)

        if ret:
            objpoints.append(objp)
            corners2 = cv2.cornerSubPix(gray, corners, (11,11), (-1,-1),
                                        (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 0.001))
            imgpoints.append(corners2)

            if visualize:
                vis = img.copy()
                cv2.drawChessboardCorners(vis, board_size, corners2, ret)
                cv2.imshow('Corners', vis)
                cv2.waitKey(200)

    cv2.destroyAllWindows()

    # 내부 파라미터 계산
    if len(objpoints) < 5:
        raise ValueError(f"체커보드가 검출된 이미지가 너무 적습니다: {len(objpoints)}장")

    ret, K, D, rvecs, tvecs = cv2.calibrateCamera(
        objpoints, imgpoints, gray.shape[::-1], None, None
    )

    print("\n[RESULT] Camera Calibration Completed")
    print(f"RMS Reprojection Error: {ret}")
    print(f"Camera Matrix (K):\n{K}")
    print(f"Distortion Coefficients (D):\n{D.ravel()}")

    # 리프로젝션 에러 계산
    total_error = 0
    for i in range(len(objpoints)):
        imgpoints2, _ = cv2.projectPoints(objpoints[i], rvecs[i], tvecs[i], K, D)
        error = cv2.norm(imgpoints[i], imgpoints2, cv2.NORM_L2)/len(imgpoints2)
        total_error += error
    mean_error = total_error/len(objpoints)
    print(f"Mean reprojection error: {mean_error:.4f}")

    return ret, K, D, rvecs, tvecs

calibrate_camera_from_chessboard()