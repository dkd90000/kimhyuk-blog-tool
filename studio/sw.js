/* 2단 강의 스튜디오 — 홈 화면 설치용 서비스 워커.
   캐시하지 않는다(항상 네트워크). 설치 가능 조건만 채우는 최소 구성. */
self.addEventListener('install', function(e){ try{ self.skipWaiting(); }catch(err){} });
self.addEventListener('activate', function(e){ try{ e.waitUntil(self.clients.claim()); }catch(err){} });
self.addEventListener('fetch', function(e){ /* 네트워크 그대로 처리 */ });
