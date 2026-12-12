# HOLO DECK · 손동작 제어 웹 데모

웹캠으로 손동작을 읽어 화면의 반투명 패널을 손으로 **잡고, 옮기고, 확대·회전**하는 단일 페이지 데모입니다.
설치 없이 Chrome에서 주소만 열면 동작합니다.

**데모 주소:** https://dkd90000.github.io/kimhyuk-blog-tool/holo/

## 쓰는 법

1. Chrome에서 위 주소를 연다 (주소창이 자물쇠 = https 인지 확인).
2. `카메라 켜고 시작` → 브라우저가 물으면 **허용**.
3. 손바닥을 카메라 **50–70cm** 앞에 두고 손끝이 화면에 보이게 한다.

| 동작 | 결과 |
| --- | --- |
| 엄지 + 검지 **핀치** | 패널 잡기 · 그대로 움직이면 따라옴 |
| **두 손** 핀치 | 벌리면 확대, 돌리면 회전 |
| **검지**로 가리키기 | 해당 패널 강조(0.5초 머물면 맨 앞으로) |
| **주먹** 쥐기 / 핀치 풀기 | 그 자리에 놓기 |

마우스로도 패널을 끌 수 있고, `패널 초기화`(또는 `R` 키)로 처음 배치로 돌아갑니다.

## 동작 방식

- **MediaPipe HandLandmarker**(`@mediapipe/tasks-vision` 0.10.14, GPU delegate / 실패 시 CPU)로 손 21개 관절을 추적합니다.
  엔진(wasm)과 모델 파일은 CDN이 아니라 이 저장소에 직접 넣어 두어(`vendor/`) 외부 CDN이 막혀도 열립니다.
- 손끝 좌표를 `object-fit: cover` + 좌우반전 영상 좌표계에 맞춰 화면 좌표로 변환하고, **One Euro 필터**로 떨림을 줄입니다.
- 핀치 판정은 엄지끝–검지끝 거리를 손바닥 크기로 나눈 비율(0.52 진입 / 0.74 해제, 히스테리시스)로 합니다.
- 카메라 영상은 브라우저 안에서만 처리되며 어디로도 전송되지 않습니다.

## 파일

```
holo/index.html             화면·패널·안내문
assets/app.css              디자인(짙은 남색 + 시안 발광, 유리 카드)
assets/app.js               카메라 · 추적 · 제스처 · 렌더링
vendor/vision/              MediaPipe tasks-vision 번들과 wasm (self-hosted)
vendor/models/hand_landmarker.task   손 관절 모델 (약 7.8MB)
```

첫 실행 때 엔진·모델(약 17MB)을 내려받아 캐시하므로, 두 번째부터는 바로 시작합니다.

## 참고 오픈소스

- https://github.com/zubair-trabzada/holo-gestures
- https://github.com/heeelol/jester
